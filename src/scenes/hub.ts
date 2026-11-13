// Miris chapter diorama (KEV-416): "the PM as the hub". The kanban board (three lanes of index
// cards and sticky pads, dry-erase markers in a tray along the front, our homage bunny in the
// middle lane) sits in the middle of a desk, with the team's tools around it: terminal
// (engineering), clipboard (QA), docs booklet, split-screen monitor (sales demo), phone and VR
// headset.
//
// Motion: everything rains onto the desk and bounces about (Rapier), then each piece hops into
// place with two springy bounces. Click/tap knocks pieces loose; after a short pause the scene
// cleans itself up, putting pieces back one after another.
//
// Light for phones: 18 bodies, two draw calls per piece, and no frames once everything is in
// place or while the panel is off screen.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  BLACK, BLUE, CORAL, INK, MUSTARD, TEAL, builder, bunny, clipboard, docsBooklet, indexCard, initRapier, marker,
  phone, splitMonitor, stickyNote, terminal, toonRamp, vrHeadset, type Kind,
} from './pile';

const T_WORLD = 0.016; // ink thickness in world units, matched by eye to the hero pile
const GRAVITY = 22;
const STEP = 1 / 60;

// The kanban board, laid out in its own units (top at y = 0, +z toward the viewer), then
// scaled by BS and set on the desk.
const BS = 0.62;
const OS = 1.3; // card, pad and marker scale on the board (board units)
const LANE_X = [-1.36, 0, 1.36];
const ROW_Z = [-0.88, -0.18, 0.52];
const HEADER_Z = -1.36;
const TRAY_Z = 1.22;
const TRAY_TOP = 0.04;
const LIFT = 0.12 * BS; // board thickness: its top sits this far above the desk
const W = (x: number, y: number, z: number) => new THREE.Vector3(x * BS, LIFT + y * BS, z * BS);

// Desk walls (world units) keep the chaos in frame.
const DESK = { halfW: 3.7, z0: -2.1, z1: 2.4 };

const HOP = 0.5; // seconds in the air on the hop home
const LAND = 0.5; // seconds of springy bounce after landing
/** Height above the slot after landing: a bounce, then a smaller one. */
const landBounce = (s: number) => (s < 0.58 ? 0.2 * Math.sin((Math.PI * s) / 0.58) : 0.07 * Math.sin((Math.PI * (s - 0.58)) / 0.42));
const smooth = (u: number) => u * u * (3 - 2 * u);

type Mode = 'wait' | 'free' | 'tidy' | 'home';
interface Obj {
  group: THREE.Group;
  body: RAPIER.RigidBody;
  home: THREE.Vector3;
  homeQ: THREE.Quaternion;
  mode: Mode;
  startAt: number;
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
    c.setHex(typeof p.color === 'number' ? p.color : choose[p.color] ?? kind.variants[p.color]?.[0] ?? 0xffffff);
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

/** Lowest point of a kind, from its colliders (local units). */
function bottomOf(kind: Kind) {
  let lo = Infinity;
  for (const c of kind.colliders) {
    const ext = c.kind === 'box' ? c.half[1] : c.axis === 'y' ? c.halfH : c.r;
    lo = Math.min(lo, c.pos[1] - ext);
  }
  return lo;
}

/** The kanban board (board units): lanes with coloured header strips, and the marker tray. */
function board(t: number): Kind {
  const b = builder(t);
  b.box(4.3, 0.12, 3.5, 0, -0.06, -0.02, 0x22406a);
  [CORAL, MUSTARD, TEAL].forEach((col, i) => {
    b.box(1.2, 0.008, 2.5, LANE_X[i], 0.004, -0.36, 0x2d5384, false);
    b.box(1.1, 0.03, 0.2, LANE_X[i], 0.015, HEADER_Z, col);
  });
  b.box(3.5, 0.04, 0.5, 0, TRAY_TOP / 2, TRAY_Z, 0x5c6f8c);
  b.box(3.5, 0.12, 0.05, 0, 0.06, TRAY_Z - 0.25, 0x6f84a3);
  b.box(3.5, 0.12, 0.05, 0, 0.06, TRAY_Z + 0.25, 0x6f84a3);
  b.box(0.05, 0.12, 0.5, -1.75, 0.06, TRAY_Z, 0x6f84a3);
  b.box(0.05, 0.12, 0.5, 1.75, 0.06, TRAY_Z, 0x6f84a3);
  return { name: 'board', ...b, variants: {} };
}

function desk(t: number): Kind {
  const b = builder(t);
  b.box(DESK.halfW * 2 + 7, 0.12, DESK.z1 - DESK.z0 + 3.4, 0, -0.06, (DESK.z0 + DESK.z1) / 2 - 1.1, 0x123456); // bleeds off the panel
  return { name: 'desk', ...b, variants: {} };
}

export interface Hub {
  /** The chapter is (or isn't) the active one. Becoming active replays the drop. */
  setActive(on: boolean): void;
  dispose(): void;
}

export async function startHub(canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}): Promise<Hub> {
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
  scene.add(bake(desk(T_WORLD), {}, fill, ink));
  const boardGroup = bake(board(T_WORLD / BS), {}, fill, ink);
  boardGroup.scale.setScalar(BS);
  boardGroup.position.y = LIFT;
  scene.add(boardGroup);

  // ---- physics: desk, board, tray, and invisible walls round the desk
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  world.timestep = STEP;
  const ground = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  const solid = (hx: number, hy: number, hz: number, p: THREE.Vector3) =>
    world.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setTranslation(p.x, p.y, p.z).setFriction(0.7).setRestitution(0.6), ground);
  const cz = (DESK.z0 + DESK.z1) / 2, hz = (DESK.z1 - DESK.z0) / 2;
  solid(DESK.halfW + 1, 0.5, hz + 1, new THREE.Vector3(0, -0.5, cz));
  solid(2.15 * BS, 0.06 * BS, 1.75 * BS, W(0, -0.06, -0.02));
  solid(1.75 * BS, (TRAY_TOP / 2) * BS, 0.25 * BS, W(0, TRAY_TOP / 2, TRAY_Z));
  solid(1.75 * BS, 0.06 * BS, 0.025 * BS, W(0, 0.06, TRAY_Z - 0.25));
  solid(1.75 * BS, 0.06 * BS, 0.025 * BS, W(0, 0.06, TRAY_Z + 0.25));
  const H = 4;
  solid(0.2, H, hz + 0.4, new THREE.Vector3(-DESK.halfW - 0.2, H, cz));
  solid(0.2, H, hz + 0.4, new THREE.Vector3(DESK.halfW + 0.2, H, cz));
  solid(DESK.halfW + 0.4, H, 0.2, new THREE.Vector3(0, H, DESK.z0 - 0.2));
  solid(DESK.halfW + 0.4, H, 0.2, new THREE.Vector3(0, H, DESK.z1 + 0.2));

  const xAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2));
  const zAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0));
  const objs: Obj[] = [];
  const rand = (a: number, b: number) => a + Math.random() * (b - a);
  const yawQ = (yaw: number) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);

  /** A piece at world (x, baseY, z), resting on its lowest point. */
  function add(make: (t: number) => Kind, scale: number, x: number, z: number, choose: Record<string, number>, baseY = 0, yaw = 0) {
    const kind = make(T_WORLD / scale);
    const group = bake(kind, choose, fill, ink);
    group.scale.setScalar(scale);
    scene.add(group);
    const home = new THREE.Vector3(x, baseY - bottomOf(kind) * scale, z);
    const body = world.createRigidBody(
      RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(home.x, home.y, home.z).setAngularDamping(0.3).setCcdEnabled(true),
    );
    for (const c of kind.colliders) {
      const desc = c.kind === 'box'
        ? RAPIER.ColliderDesc.cuboid(c.half[0] * scale, c.half[1] * scale, c.half[2] * scale)
        : RAPIER.ColliderDesc.cylinder(c.halfH * scale, c.r * scale).setRotation(c.axis === 'x' ? xAxis : c.axis === 'z' ? zAxis : new THREE.Quaternion());
      world.createCollider(
        desc.setTranslation(c.pos[0] * scale, c.pos[1] * scale, c.pos[2] * scale).setFriction(0.6).setRestitution(0.6)
          .setRestitutionCombineRule(RAPIER.CoefficientCombineRule.Max),
        body,
      );
    }
    objs.push({
      group, body, home, homeQ: yawQ(yaw), mode: 'home', startAt: 0,
      from: new THREE.Vector3(), fromQ: new THREE.Quaternion(), t0: 0, dur: 0,
    });
  }

  // The board, as in v1: To do / Doing / Done in squared-up rows. The bunny takes Doing's last row.
  const lanes = [['card', 'note', 'card'], ['note', 'card'], ['card', 'note', 'card']];
  const cardAccents = [CORAL, BLUE, TEAL, CORAL, BLUE];
  const noteColors = [0xffe066, 0xff8fb1, 0x8ee3c8];
  let nc = 0, nn = 0;
  lanes.forEach((lane, li) => lane.forEach((item, ri) => {
    const isNote = item === 'note';
    const p = W(LANE_X[li] + (isNote ? -0.25 : 0), 0, ROW_Z[ri]);
    if (isNote) add(stickyNote, OS * BS, p.x, p.z, { note: noteColors[nn++ % noteColors.length] }, LIFT);
    else add(indexCard, OS * BS, p.x, p.z, { accent: cardAccents[nc++ % cardAccents.length] }, LIFT);
  }));
  { const p = W(0.05, 0, ROW_Z[2] + 0.02); add(bunny, 1.1 * BS, p.x, p.z, { fur: 0xece4d6 }, LIFT, -0.35); }
  // Dry-erase markers lined up in the tray.
  [BLUE, CORAL, BLACK].forEach((cap, i) => {
    const p = W((i - 1) * 1.08 + 0.05, 0, TRAY_Z);
    add(marker, OS * BS, p.x, p.z, { cap }, LIFT + TRAY_TOP * BS);
  });

  // The team's tools in two columns either side of the board (world units): tall pieces at the
  // back of each column, flat ones at the front, so nothing hides behind the board or each other.
  const stations: { make: (t: number) => Kind; scale: number; x: number; z: number; yaw: number; choose: Record<string, number> }[] = [
    { make: terminal, scale: 1.4, x: -2.55, z: -1.05, yaw: 0.3, choose: { shell: 0xb9bcc4 } }, // engineering
    { make: vrHeadset, scale: 1.3, x: -2.5, z: 0.15, yaw: 0.9, choose: { shell: 0xefe6d8, strap: 0x45474f } },
    { make: clipboard, scale: 1.4, x: -2.5, z: 1.4, yaw: 0.15, choose: { board: 0xb07a45 } }, // QA
    { make: splitMonitor, scale: 1.4, x: 2.55, z: -1.05, yaw: -0.3, choose: {} }, // sales demo
    { make: docsBooklet, scale: 1.4, x: 2.5, z: 0.1, yaw: -0.15, choose: { cover: BLUE } }, // docs
    { make: phone, scale: 1.9, x: 2.45, z: 1.4, yaw: -0.25, choose: { body: BLACK } },
  ];
  for (const s of stations) add(s.make, s.scale, s.x, s.z, s.choose, 0, s.yaw);

  // ---- camera: a three-quarter view from the front, fitted to the panel
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  const look = new THREE.Vector3(0, 0, 0.1);
  const dir = new THREE.Vector3(0, Math.sin(0.9), Math.cos(0.9));
  const corners = [-3.25, 3.25].flatMap((x) => [0, 0.9].flatMap((y) => [-1.55, 1.9].map((z) => new THREE.Vector3(x, y, z))));
  const ndc = new THREE.Vector3();
  function fit() {
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    let lo = 2, hi = 60;
    for (let i = 0; i < 24; i++) {
      const d = (lo + hi) / 2;
      camera.position.copy(dir).multiplyScalar(d).add(look);
      camera.lookAt(look);
      camera.updateMatrixWorld();
      const out = corners.some((c) => { ndc.copy(c).project(camera); return Math.abs(ndc.x) > 0.96 || Math.abs(ndc.y) > 0.94; });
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
  /** 'drop' = the opening chaos, 'loose' = knocked about, 'tidy' = pieces going home. */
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
    o.body.setEnabled(true); // Rapier can't change a disabled body's type
    o.body.setBodyType(DYN, true);
    o.mode = 'free';
  }
  function settleNow() {
    for (const o of objs) {
      o.body.setEnabled(true);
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
    const order = objs.map((_, i) => i).sort(() => Math.random() - 0.5);
    order.forEach((idx, n) => {
      const o = objs[idx];
      o.startAt = n * 0.06 + rand(0, 0.04);
      o.mode = 'wait';
      o.body.setEnabled(true); // a replay can start while pieces are still waiting (disabled)
      o.body.setBodyType(DYN, false);
      o.body.setTranslation({ x: rand(-3.1, 3.1), y: rand(4.5, 7), z: rand(-1.5, 1.6) }, false);
      o.body.setRotation(new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(0, 6.3), rand(0, 6.3), rand(0, 6.3))), false);
      o.body.setLinvel({ x: rand(-2.5, 2.5), y: -rand(1, 4), z: rand(-1.5, 1.5) }, false);
      o.body.setAngvel({ x: rand(-12, 12), y: rand(-12, 12), z: rand(-12, 12) }, false);
      o.body.setEnabled(false);
    });
    show();
  }
  /**
   * Each loose piece hops out of the heap, top first, and bounces into its slot. After the opening
   * drop they go in a quick ripple; after a poke, one at a time, like someone putting things away.
   */
  function tidy(gap: number) {
    phase = 'tidy';
    const loose = objs.filter((o) => o.mode === 'free').sort((a, b) => b.body.translation().y - a.body.translation().y);
    loose.forEach((o, n) => {
      const t = o.body.translation();
      const r = o.body.rotation();
      o.from.set(t.x, t.y, t.z);
      o.fromQ.set(r.x, r.y, r.z, r.w);
      o.body.setBodyType(KIN, true);
      o.mode = 'tidy';
      o.t0 = clock + n * gap;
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
        const u = t / o.dur;
        tp.lerpVectors(o.from, o.home, smooth(u));
        tp.y = THREE.MathUtils.lerp(o.from.y, o.home.y, u) + 4 * 0.9 * u * (1 - u);
        tq.slerpQuaternions(o.fromQ, o.homeQ, smooth(Math.min(1, u * 1.25)));
      } else {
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
    for (const o of objs) {
      if (o.mode !== 'free') continue;
      const t = o.body.translation();
      if (t.y < -3) { o.body.setTranslation({ x: rand(-2, 2), y: 5, z: rand(-1, 1) }, true); o.body.setLinvel({ x: 0, y: -2, z: 0 }, true); }
    }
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
      if (phase === 'drop' && all && ((calm > 18 && since > 0.6) || since > 2.8)) tidy(0.07);
      // After a poke: let the mess sit still for a beat, then clean up one piece at a time.
      if (phase === 'loose' && ((calm > 40 && since > 1) || since > 2.4)) tidy(0.22);
    } else if (phase === 'tidy' && objs.every((o) => o.mode === 'home')) {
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
    const reach = 1.3;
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
    (window as unknown as { __hub: unknown }).__hub = {
      advance(sec: number) { for (let i = 0; i < sec * 60; i++) step(); show(); renderer.render(scene, camera); return { phase, clock: +clock.toFixed(2) }; },
      drop() { drop(); },
      poke(x: number, y: number) { poke({ clientX: x, clientY: y } as MouseEvent); },
      modes() { return objs.map((o) => o.mode[0]).join(''); },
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
