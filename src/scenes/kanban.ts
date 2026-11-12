// Product chapter diorama (KEV-416): cel-shaded index cards and sticky pads from the pile drop
// onto a little kanban board, then glide into tidy rows, with dry-erase markers in a tray.
// Click/tap knocks things loose; they spring back a moment later.
//
// Deliberately light for phones: about a dozen objects, two draw calls each (fill + ink), no
// physics engine (springs give the tidy end state for free), and no frames once it settles or
// while the panel is off screen.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  BLACK, BLUE, CORAL, INK, MUSTARD, TEAL, builder, indexCard, marker, stickyNote, toonRamp, type Kind,
} from './pile';

const OS = 1.3; // object scale on the board
const T = 0.018 / OS; // ink thickness, matched by eye to the hero pile
const GRAVITY = 22;

// Board layout (world units, board top at y = 0, +z toward the viewer).
const LANE_X = [-1.36, 0, 1.36];
const ROW_Z = [-0.88, -0.18, 0.52];
const HEADER_Z = -1.36;
const TRAY_Z = 1.22;
const TRAY_TOP = 0.04;

type Item = 'card' | 'note' | 'marker';
interface Obj {
  group: THREE.Group;
  restY: number;
  home: THREE.Vector3;
  homeQ: THREE.Quaternion;
  p: THREE.Vector3;
  v: THREE.Vector3;
  q: THREE.Quaternion;
  w: THREE.Vector3;
  /** Lying-loose orientation after a knock (flat, random turn). */
  looseQ: THREE.Quaternion;
  landed: boolean;
  /** Time before which a knocked object stays where it fell. */
  holdUntil: number;
  /** Drop start time (hidden until then). */
  startAt: number;
}

/** One kind of object merged into a single fill mesh (vertex colours) and a single ink mesh. */
function bake(kind: Kind, choose: Record<string, number>, fill: THREE.Material, ink: THREE.Material) {
  const fills: THREE.BufferGeometry[] = [];
  const shells: THREE.BufferGeometry[] = [];
  const c = new THREE.Color();
  for (const p of kind.parts) {
    const g = p.geo.clone().applyMatrix4(p.matrix);
    c.setHex(typeof p.color === 'number' ? p.color : choose[p.color]);
    const n = g.attributes.position.count;
    const col = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) col.set([c.r, c.g, c.b], i * 3);
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    fills.push(g);
    if (p.shell) shells.push(p.shell.clone().applyMatrix4(p.matrix));
  }
  const group = new THREE.Group();
  group.add(new THREE.Mesh(mergeGeometries(fills), fill));
  if (shells.length) group.add(new THREE.Mesh(mergeGeometries(shells), ink));
  fills.forEach((g) => g.dispose());
  shells.forEach((g) => g.dispose());
  return group;
}

function board(t: number): Kind {
  const b = builder(t);
  b.box(4.3, 0.12, 3.5, 0, -0.06, -0.02, 0x22406a); // the board
  // Three lanes, a shade lighter, each with a coloured header strip.
  [CORAL, MUSTARD, TEAL].forEach((col, i) => {
    b.box(1.2, 0.008, 2.5, LANE_X[i], 0.004, -0.36, 0x2d5384, false);
    b.box(1.1, 0.03, 0.2, LANE_X[i], 0.015, HEADER_Z, col);
  });
  // Marker tray along the front: a shallow trough.
  b.box(3.5, 0.04, 0.5, 0, TRAY_TOP / 2, TRAY_Z, 0x5c6f8c);
  b.box(3.5, 0.12, 0.05, 0, 0.06, TRAY_Z - 0.25, 0x6f84a3);
  b.box(3.5, 0.12, 0.05, 0, 0.06, TRAY_Z + 0.25, 0x6f84a3);
  b.box(0.05, 0.12, 0.5, -1.75, 0.06, TRAY_Z, 0x6f84a3);
  b.box(0.05, 0.12, 0.5, 1.75, 0.06, TRAY_Z, 0x6f84a3);
  return { name: 'board', ...b, variants: {} };
}

export interface Kanban {
  /** The chapter is (or isn't) the active one. Becoming active replays the drop. */
  setActive(on: boolean): void;
  dispose(): void;
}

export function startKanban(canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}): Kanban {
  const reducedMotion = opts.reducedMotion || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;

  const scene = new THREE.Scene();
  const ramp = toonRamp();
  const fill = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp, vertexColors: true });
  fill.toneMapped = false;
  const ink = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
  ink.toneMapped = false;
  const sun = new THREE.DirectionalLight(0xffffff, 2.6);
  sun.position.set(-4, 7, 6);
  scene.add(new THREE.AmbientLight(0xffffff, 1.25), sun);

  const boardGroup = bake(board(0.018), {}, fill, ink);
  scene.add(boardGroup);

  // What goes where: To do / Doing / Done, squared up in rows.
  const lanes: Item[][] = [['card', 'note', 'card'], ['note', 'card'], ['card', 'note', 'card']];
  const cardAccents = [CORAL, BLUE, TEAL, CORAL, BLUE];
  const noteColors = [0xffe066, 0xff8fb1, 0x8ee3c8];
  const markerCaps = [BLUE, CORAL, BLACK];
  const kinds = { card: indexCard(T), note: stickyNote(T), marker: marker(T) };
  // Lowest point of each object (local units), so it rests on the board, not in it.
  const bottom = { card: 0.05, note: 0.08, marker: 0.07 };

  const objs: Obj[] = [];
  const rand = (a: number, b: number) => a + Math.random() * (b - a);
  const flat = (yaw: number) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);
  function add(item: Item, x: number, z: number, color: number, baseY = 0) {
    const choose = item === 'card' ? { accent: color } : item === 'note' ? { note: color } : { cap: color };
    const group = bake(kinds[item], choose, fill, ink);
    group.scale.setScalar(OS);
    scene.add(group);
    const restY = baseY + bottom[item] * OS;
    objs.push({
      group, restY,
      home: new THREE.Vector3(x, restY, z), homeQ: flat(0),
      p: new THREE.Vector3(), v: new THREE.Vector3(), q: new THREE.Quaternion(), w: new THREE.Vector3(),
      looseQ: flat(0), landed: true, holdUntil: 0, startAt: 0,
    });
  }
  let nc = 0, nn = 0;
  lanes.forEach((lane, li) => lane.forEach((item, ri) => {
    // Index cards hug the lane; sticky pads sit at the lane's left edge, like a real board.
    const x = LANE_X[li] + (item === 'note' ? -0.25 : 0);
    add(item, x, ROW_Z[ri], item === 'card' ? cardAccents[nc++ % cardAccents.length] : noteColors[nn++ % noteColors.length]);
  }));
  // The marker's body is off-centre (tip at -x), so shift it to centre it in its slot.
  markerCaps.forEach((cap, i) => add('marker', (i - 1) * 1.08 + 0.05, TRAY_Z, cap, TRAY_TOP));

  // ---- camera: a three-quarter view from the front, fitted to the panel
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  const look = new THREE.Vector3(0, 0, 0.05);
  const dir = new THREE.Vector3(0, Math.sin(0.95), Math.cos(0.95));
  const corners = [-2.2, 2.2].flatMap((x) => [0, 0.25].flatMap((y) => [-1.8, 1.55].map((z) => new THREE.Vector3(x, y, z))));
  const ndc = new THREE.Vector3();
  function fit() {
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    // Smallest distance that keeps the whole board inside 92% of the panel.
    let lo = 2, hi = 40;
    for (let i = 0; i < 24; i++) {
      const d = (lo + hi) / 2;
      camera.position.copy(dir).multiplyScalar(d).add(look);
      camera.lookAt(look);
      camera.updateMatrixWorld();
      const out = corners.some((c) => { ndc.copy(c).project(camera); return Math.abs(ndc.x) > 0.92 || Math.abs(ndc.y) > 0.92; });
      if (out) lo = d; else hi = d;
    }
    camera.position.copy(dir).multiplyScalar(hi).add(look);
    camera.lookAt(look);
    request();
  }

  // ---- motion
  let clock = 0;
  let awake = false;
  function placeAll() {
    for (const o of objs) {
      o.group.position.copy(o.p);
      o.group.quaternion.copy(o.q);
      o.group.visible = clock >= o.startAt;
    }
  }
  function settleNow() {
    for (const o of objs) {
      o.p.copy(o.home); o.q.copy(o.homeQ); o.v.set(0, 0, 0); o.w.set(0, 0, 0);
      o.landed = true; o.holdUntil = 0; o.startAt = 0;
    }
    awake = false;
    placeAll();
  }
  function drop() {
    clock = 0;
    objs.forEach((o, i) => {
      o.startAt = i * 0.09 + rand(0, 0.05);
      o.p.set(o.home.x + rand(-0.5, 0.5), rand(3.2, 4.2), o.home.z + rand(-0.4, 0.2));
      o.v.set(0, -rand(0, 2), 0);
      o.q.setFromEuler(new THREE.Euler(rand(-1, 1), rand(-3, 3), rand(-1, 1)));
      o.w.set(rand(-6, 6), rand(-6, 6), rand(-6, 6));
      o.landed = false;
      o.holdUntil = 0;
    });
    awake = true;
    placeAll();
  }

  const tmpQ = new THREE.Quaternion();
  const axis = new THREE.Vector3();
  function step(dt: number) {
    clock += dt;
    let moving = false;
    for (const o of objs) {
      if (clock < o.startAt) { moving = true; continue; }
      const held = clock < o.holdUntil;
      if (!o.landed) {
        o.v.y -= GRAVITY * dt;
        o.p.addScaledVector(o.v, dt);
        // Tumble: integrate spin.
        const a = o.w.length();
        if (a > 1e-4) { tmpQ.setFromAxisAngle(axis.copy(o.w).divideScalar(a), a * dt); o.q.premultiply(tmpQ); }
        if (o.p.y <= o.restY && o.v.y < 0) {
          o.p.y = o.restY;
          if (o.v.y < -2.5) {
            o.v.y *= -0.28; // a small bounce
            o.v.x *= 0.6; o.v.z *= 0.6;
            o.w.multiplyScalar(0.35);
          } else {
            o.v.y = 0;
            o.landed = true;
          }
        }
        if (!o.landed) { moving = true; continue; }
      }
      // On the board: lie flat, then glide home on a slightly springy spring.
      o.w.set(0, 0, 0);
      o.p.y = o.restY;
      const target = held ? o.looseQ : o.homeQ;
      o.q.slerp(target, 1 - Math.exp(-dt * (held ? 14 : 10)));
      if (held) {
        o.v.multiplyScalar(Math.exp(-dt * 7)); // slides to a stop where it fell
      } else {
        const k = 70, c = 2 * Math.sqrt(k) * 0.72;
        o.v.x += ((o.home.x - o.p.x) * k - o.v.x * c) * dt;
        o.v.z += ((o.home.z - o.p.z) * k - o.v.z * c) * dt;
      }
      o.v.y = 0;
      o.p.addScaledVector(o.v, dt);
      const done = !held && o.p.distanceToSquared(o.home) < 1e-5 && o.v.lengthSq() < 1e-4 && o.q.angleTo(o.homeQ) < 0.003;
      if (done) { o.p.copy(o.home); o.q.copy(o.homeQ); o.v.set(0, 0, 0); }
      else moving = true;
    }
    awake = moving;
    placeAll();
  }

  // ---- poking: knock everything near the tap loose
  const ray = new THREE.Raycaster();
  const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.05);
  const hit = new THREE.Vector3();
  const v2 = new THREE.Vector2();
  function poke(e: MouseEvent) {
    const r = canvas.getBoundingClientRect();
    v2.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(v2, camera);
    if (!ray.ray.intersectPlane(plane, hit)) return;
    const reach = 1.3;
    let any = false;
    for (const o of objs) {
      const dx = o.p.x - hit.x, dz = o.p.z - hit.z;
      const d = Math.hypot(dx, dz);
      if (d > reach) continue;
      any = true;
      const f = 1 - d / reach;
      const n = Math.max(d, 0.001);
      o.v.set((dx / n) * (0.6 + 1.6 * f) + rand(-0.3, 0.3), 2.5 + 3 * f, (dz / n) * (0.6 + 1.6 * f) + rand(-0.3, 0.3));
      o.w.set(rand(-9, 9), rand(-9, 9), rand(-9, 9)).multiplyScalar(0.4 + f);
      o.looseQ = flat(rand(-1.2, 1.2));
      o.landed = false;
      o.p.y = Math.max(o.p.y, o.restY + 0.001);
      o.holdUntil = clock + rand(0.9, 1.3);
    }
    if (any) { awake = true; request(); }
  }
  canvas.addEventListener('click', poke);

  // ---- drawing: only while active, on screen, and something is moving
  let active = false;
  let onScreen = false;
  let raf = 0;
  let last = 0;
  const live = () => active && onScreen && !document.hidden;
  function frame(now: number) {
    raf = 0;
    const dt = Math.min(0.05, last ? (now - last) / 1000 : 1 / 60);
    last = now;
    if (awake) {
      // Fixed small substeps keep the springs stable on a slow phone frame.
      const n = Math.ceil(dt / (1 / 120));
      for (let i = 0; i < n; i++) step(dt / n);
    }
    renderer.render(scene, camera);
    if (awake && live()) raf = requestAnimationFrame(frame);
    else last = 0;
  }
  function request() {
    if (!raf && live()) raf = requestAnimationFrame(frame);
  }

  const io = new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; request(); });
  io.observe(canvas);
  const onVis = () => request();
  document.addEventListener('visibilitychange', onVis);
  const ro = new ResizeObserver(() => fit());
  ro.observe(canvas);

  settleNow();
  fit();
  if (import.meta.env.DEV) {
    // Dev only: advance the animation by hand (a hidden browser pane gets no animation frames).
    (window as unknown as { __kanban: unknown }).__kanban = {
      advance(sec: number) { for (let i = 0; i < sec * 120; i++) step(1 / 120); renderer.render(scene, camera); return awake; },
      drop() { drop(); },
      poke(x: number, y: number) { poke({ clientX: x, clientY: y } as MouseEvent); },
    };
  }
  canvas.classList.add('ready');

  return {
    setActive(on) {
      if (on === active) return;
      active = on;
      if (on) {
        if (reducedMotion) settleNow();
        else drop();
        last = 0;
        request();
      }
    },
    dispose() {
      cancelAnimationFrame(raf);
      io.disconnect();
      ro.disconnect();
      document.removeEventListener('visibilitychange', onVis);
      canvas.removeEventListener('click', poke);
      scene.traverse((m) => { if (m instanceof THREE.Mesh) m.geometry.dispose(); });
      fill.dispose(); ink.dispose(); ramp.dispose();
      renderer.dispose();
    },
  };
}
