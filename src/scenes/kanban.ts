// Product chapter diorama (KEV-416): chaos, then order. Cel-shaded index cards, sticky pads and
// markers from the pile rain onto a little kanban board from high and wide, tumbling, bouncing
// and piling on each other (Rapier physics). Once the heap comes to rest, the pieces lift out of
// it one by one, top first, and snap into tidy To do / Doing / Done rows, markers into the tray.
// Click/tap knocks pieces loose; they tumble, then snap back.
//
// Light for phones: 11 bodies, two draw calls per piece (fill + ink), and no frames once
// everything is home or while the panel is off screen.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  BLACK, BLUE, CORAL, INK, MUSTARD, TEAL, builder, initRapier, indexCard, marker, stickyNote, toonRamp, type Kind,
} from './pile';

const OS = 1.3; // object scale on the board
const T = 0.018 / OS; // ink thickness, matched by eye to the hero pile
const GRAVITY = 22;
const STEP = 1 / 60;

// Board layout (world units, board top at y = 0, +z toward the viewer).
const LANE_X = [-1.36, 0, 1.36];
const ROW_Z = [-0.88, -0.18, 0.52];
const HEADER_Z = -1.36;
const TRAY_Z = 1.22;
const TRAY_TOP = 0.04;
const BOARD = { halfW: 2.15, z0: -1.77, z1: 1.73 };

type Item = 'card' | 'note' | 'marker';
type Mode = 'wait' | 'free' | 'tidy' | 'home';
interface Obj {
  group: THREE.Group;
  body: RAPIER.RigidBody;
  home: THREE.Vector3;
  homeQ: THREE.Quaternion;
  mode: Mode;
  /** Drop time (hidden and disabled until then). */
  startAt: number;
  /** Tidy move: where it started, when, and how long it takes. */
  from: THREE.Vector3;
  fromQ: THREE.Quaternion;
  t0: number;
  dur: number;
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

const smooth = (u: number) => u * u * (3 - 2 * u);
/** Ease with a small overshoot: the piece snaps into its slot. */
const HOP = 0.5; // seconds in the air on the hop home
const LAND = 0.5; // seconds of springy bounce after landing in the slot
/** Height above the slot after landing: a bounce, then a smaller one. */
const landBounce = (s: number) => (s < 0.58 ? 0.2 * Math.sin((Math.PI * s) / 0.58) : 0.07 * Math.sin((Math.PI * (s - 0.58)) / 0.42));

export interface Kanban {
  /** The chapter is (or isn't) the active one. Becoming active replays the drop. */
  setActive(on: boolean): void;
  dispose(): void;
}

export async function startKanban(canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}): Promise<Kanban> {
  await initRapier();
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
  scene.add(bake(board(0.018), {}, fill, ink));

  // ---- physics: the board, the tray, and invisible walls round the edge so the chaos stays in frame
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  world.timestep = STEP;
  const ground = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  const solid = (hx: number, hy: number, hz: number, x: number, y: number, z: number) =>
    world.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setTranslation(x, y, z).setFriction(0.7).setRestitution(0.6), ground);
  const cz = (BOARD.z0 + BOARD.z1) / 2, hz = (BOARD.z1 - BOARD.z0) / 2;
  solid(BOARD.halfW + 1, 0.5, hz + 1, 0, -0.5, cz);
  solid(1.75, TRAY_TOP / 2, 0.25, 0, TRAY_TOP / 2, TRAY_Z);
  solid(1.75, 0.06, 0.025, 0, 0.06, TRAY_Z - 0.25);
  solid(1.75, 0.06, 0.025, 0, 0.06, TRAY_Z + 0.25);
  const H = 4;
  solid(0.2, H, hz + 0.4, -BOARD.halfW - 0.2, H, cz);
  solid(0.2, H, hz + 0.4, BOARD.halfW + 0.2, H, cz);
  solid(BOARD.halfW + 0.4, H, 0.2, 0, H, BOARD.z0 - 0.2);
  solid(BOARD.halfW + 0.4, H, 0.2, 0, H, BOARD.z1 + 0.2);

  // What goes where: To do / Doing / Done, squared up in rows.
  const lanes: Item[][] = [['card', 'note', 'card'], ['note', 'card'], ['card', 'note', 'card']];
  const cardAccents = [CORAL, BLUE, TEAL, CORAL, BLUE];
  const noteColors = [0xffe066, 0xff8fb1, 0x8ee3c8];
  const markerCaps = [BLUE, CORAL, BLACK];
  const kinds = { card: indexCard(T), note: stickyNote(T), marker: marker(T) };
  // Lowest point of each object (local units), so it rests on the board, not in it.
  const bottom = { card: 0.05, note: 0.08, marker: 0.07 };
  const xAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2));
  const zAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0));

  const objs: Obj[] = [];
  const rand = (a: number, b: number) => a + Math.random() * (b - a);
  function add(item: Item, x: number, z: number, color: number, baseY = 0) {
    const kind = kinds[item];
    const choose = item === 'card' ? { accent: color } : item === 'note' ? { note: color } : { cap: color };
    const group = bake(kind, choose, fill, ink);
    group.scale.setScalar(OS);
    scene.add(group);
    const home = new THREE.Vector3(x, baseY + bottom[item] * OS, z);
    const body = world.createRigidBody(
      RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(home.x, home.y, home.z).setAngularDamping(0.3).setCcdEnabled(true),
    );
    for (const c of kind.colliders) {
      const desc = c.kind === 'box'
        ? RAPIER.ColliderDesc.cuboid(c.half[0] * OS, c.half[1] * OS, c.half[2] * OS)
        : RAPIER.ColliderDesc.cylinder(c.halfH * OS, c.r * OS).setRotation(c.axis === 'x' ? xAxis : c.axis === 'z' ? zAxis : new THREE.Quaternion());
      world.createCollider(desc.setTranslation(c.pos[0] * OS, c.pos[1] * OS, c.pos[2] * OS).setFriction(0.6).setRestitution(0.6).setRestitutionCombineRule(RAPIER.CoefficientCombineRule.Max), body);
    }
    objs.push({
      group, body, home, homeQ: new THREE.Quaternion(), mode: 'home', startAt: 0,
      from: new THREE.Vector3(), fromQ: new THREE.Quaternion(), t0: 0, dur: 0,
    });
  }
  let nc = 0, nn = 0;
  lanes.forEach((lane, li) => lane.forEach((item, ri) => {
    // Index cards fill the lane; sticky pads sit toward the lane's left edge, like a real board.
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
  const KIN = RAPIER.RigidBodyType.KinematicPositionBased;
  const DYN = RAPIER.RigidBodyType.Dynamic;
  let clock = 0;
  /** 'drop' = the opening chaos, 'loose' = after a poke, 'tidy' = pieces heading home. */
  let phase: 'drop' | 'loose' | 'tidy' | 'done' = 'done';
  let phaseAt = 0;
  let calm = 0;

  function show() {
    for (const o of objs) {
      const t = o.body.translation();
      const r = o.body.rotation();
      o.group.position.set(t.x, t.y, t.z);
      o.group.quaternion.set(r.x, r.y, r.z, r.w);
      o.group.visible = o.mode !== 'wait';
    }
  }
  function goFree(o: Obj) {
    o.body.setEnabled(true);
    o.body.setBodyType(DYN, true);
    o.mode = 'free';
  }
  function settleNow() {
    for (const o of objs) {
      o.body.setEnabled(true); // Rapier can't change a disabled body's type
      o.body.setBodyType(KIN, false);
      o.body.setTranslation(o.home, false);
      o.body.setRotation(o.homeQ, false);
      o.mode = 'home';
    }
    phase = 'done';
    show();
  }
  function drop() {
    clock = 0;
    phase = 'drop';
    phaseAt = 0;
    calm = 0;
    // A shuffled rain over the whole board, from well above the frame, all spinning.
    const order = objs.map((_, i) => i).sort(() => Math.random() - 0.5);
    order.forEach((idx, n) => {
      const o = objs[idx];
      o.startAt = n * 0.07 + rand(0, 0.04);
      o.mode = 'wait';
      o.body.setEnabled(true); // a replay can start while pieces are still waiting (disabled)
      o.body.setBodyType(DYN, false);
      o.body.setTranslation({ x: rand(-1.7, 1.7), y: rand(4.5, 7), z: rand(-1.3, 1.1) }, false);
      o.body.setRotation(new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(0, 6.3), rand(0, 6.3), rand(0, 6.3))), false);
      o.body.setLinvel({ x: rand(-2.5, 2.5), y: -rand(1, 4), z: rand(-1.5, 1.5) }, false);
      o.body.setAngvel({ x: rand(-12, 12), y: rand(-12, 12), z: rand(-12, 12) }, false);
      o.body.setEnabled(false);
    });
    show();
  }
  /** Phase two: lift each loose piece out of the heap, top first, and snap it into its slot. */
  function tidy() {
    phase = 'tidy';
    const loose = objs.filter((o) => o.mode === 'free').sort((a, b) => b.body.translation().y - a.body.translation().y);
    loose.forEach((o, n) => {
      const t = o.body.translation();
      const r = o.body.rotation();
      o.from.set(t.x, t.y, t.z);
      o.fromQ.set(r.x, r.y, r.z, r.w);
      o.body.setBodyType(KIN, true);
      o.mode = 'tidy';
      o.t0 = clock + n * 0.09;
      o.dur = HOP + Math.min(0.2, o.from.distanceTo(o.home) * 0.06);
    });
  }

  const tp = new THREE.Vector3();
  const tq = new THREE.Quaternion();
  function step() {
    clock += STEP;
    for (const o of objs) if (o.mode === 'wait' && clock >= o.startAt) goFree(o);
    for (const o of objs) {
      if (o.mode !== 'tidy') continue;
      const t = clock - o.t0;
      if (t <= 0) continue;
      if (t < o.dur) {
        // Hop: a jump up out of the heap that comes down square in the slot.
        const u = t / o.dur;
        tp.lerpVectors(o.from, o.home, smooth(u));
        tp.y = THREE.MathUtils.lerp(o.from.y, o.home.y, u) + 4 * 0.9 * u * (1 - u);
        tq.slerpQuaternions(o.fromQ, o.homeQ, smooth(Math.min(1, u * 1.25)));
      } else {
        // Landing: a couple of small springy bounces in place.
        const s = Math.min(1, (t - o.dur) / LAND);
        tp.copy(o.home);
        tp.y += landBounce(s);
        tq.copy(o.homeQ);
        if (s >= 1) o.mode = 'home';
      }
      o.body.setNextKinematicTranslation(tp);
      o.body.setNextKinematicRotation(tq);
    }
    world.step();
    // Pieces knocked off the board come back from above.
    for (const o of objs) {
      if (o.mode !== 'free') continue;
      const t = o.body.translation();
      if (t.y < -3) { o.body.setTranslation({ x: rand(-1.5, 1.5), y: 5, z: rand(-1, 1) }, true); o.body.setLinvel({ x: 0, y: -2, z: 0 }, true); }
    }
    // Phase change: once the loose pieces come to rest (or after a while regardless), tidy up.
    if (phase === 'drop' || phase === 'loose') {
      const all = objs.every((o) => o.mode !== 'wait');
      if (all && !phaseAt) phaseAt = clock;
      const still = objs.every((o) => {
        if (o.mode !== 'free') return o.mode !== 'wait';
        const v = o.body.linvel(), w = o.body.angvel();
        return v.x * v.x + v.y * v.y + v.z * v.z < 0.05 && w.x * w.x + w.y * w.y + w.z * w.z < 0.3;
      });
      calm = still ? calm + 1 : 0;
      const since = clock - phaseAt;
      // A short beat at rest so the mess reads before it gets organized.
      if (all && ((calm > 18 && since > 0.6) || since > (phase === 'drop' ? 2.8 : 2))) tidy();
    }
    if (phase === 'tidy' && objs.every((o) => o.mode === 'home')) {
      for (const o of objs) { o.body.setTranslation(o.home, false); o.body.setRotation(o.homeQ, false); }
      phase = 'done';
    }
  }
  const awake = () => phase !== 'done';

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
    const reach = 1.4;
    let any = false;
    for (const o of objs) {
      if (o.mode === 'wait') continue;
      const t = o.body.translation();
      const dx = t.x - hit.x, dz = t.z - hit.z;
      const d = Math.hypot(dx, dz);
      if (d > reach) continue;
      any = true;
      const f = 1 - d / reach;
      const n = Math.max(d, 0.001);
      goFree(o);
      o.body.setLinvel({ x: (dx / n) * (1 + 2.5 * f) + rand(-0.4, 0.4), y: 4 + 4 * f, z: (dz / n) * (1 + 2.5 * f) + rand(-0.4, 0.4) }, true);
      o.body.setAngvel({ x: rand(-10, 10), y: rand(-10, 10), z: rand(-10, 10) }, true);
    }
    if (!any) return;
    if (phase !== 'drop') { phase = 'loose'; phaseAt = clock; calm = 0; }
    request();
  }
  canvas.addEventListener('click', poke);

  // ---- drawing: only while active, on screen, and something is moving
  let active = false;
  let onScreen = false;
  let raf = 0;
  let last = 0;
  let acc = 0;
  const live = () => active && onScreen && !document.hidden;
  function frame(now: number) {
    raf = 0;
    const dt = Math.min(0.05, last ? (now - last) / 1000 : STEP);
    last = now;
    if (awake()) {
      acc = Math.min(acc + dt, 3 * STEP);
      while (acc >= STEP) { step(); acc -= STEP; }
      show();
    }
    renderer.render(scene, camera);
    if (awake() && live()) raf = requestAnimationFrame(frame);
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
  canvas.classList.add('ready');
  if (import.meta.env.DEV) {
    // Dev only: advance the animation by hand (a hidden browser pane gets no animation frames).
    (window as unknown as { __kanban: unknown }).__kanban = {
      advance(sec: number) { for (let i = 0; i < sec * 60; i++) step(); show(); renderer.render(scene, camera); return { phase, clock: +clock.toFixed(2) }; },
      drop() { drop(); },
      heights() { return objs.map((o) => +o.body.translation().y.toFixed(3)); },
      poke(x: number, y: number) { poke({ clientX: x, clientY: y } as MouseEvent); },
    };
  }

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
      world.free();
      scene.traverse((m) => { if (m instanceof THREE.Mesh) m.geometry.dispose(); });
      fill.dispose(); ink.dispose(); ramp.dispose();
      renderer.dispose();
    },
  };
}
