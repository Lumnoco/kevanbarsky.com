// Miris chapter diorama (KEV-416): "the PM as the hub". A small roadmap board sits in the middle
// of a desk, ringed by team stations and devices: engineering (terminal), QA (clipboard), docs,
// sales (split-screen monitor), phone, VR headset, design (sticky pad, marker).
//
// Motion: everything rains onto the desk and bounces about (Rapier), then each piece hops into
// place with two springy bounces. Glowing wires then grow out from the hub to every station, and
// a Stanford bunny streams in along the engineering wire, block by block, onto the board.
// Click/tap knocks pieces loose; they bounce back and the wires relight.
//
// Light for phones: 12 bodies, two draw calls per piece, one instanced mesh for the stream
// blocks, and no frames once everything is in place or while the panel is off screen.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import {
  BLACK, BLUE, CORAL, INK, MUSTARD, TEAL, builder, clipboard, docsBooklet, indexCard, initRapier, marker, phone,
  splitMonitor, stickyNote, terminal, toonRamp, vrHeadset, type Kind,
} from './pile';

const T_WORLD = 0.016; // ink thickness in world units, matched by eye to the hero pile
const GRAVITY = 22;
const STEP = 1 / 60;
const GLOW = 0x85b7eb; // Product/Miris chapter accent

// Desk and hub board (world units, desk top at y = 0, +z toward the viewer).
const DESK = { halfW: 3.25, z0: -2.15, z1: 2.05 };
const HUB = { halfW: 1.25, halfD: 0.85, top: 0.1 };
const LANE_X = [-0.82, 0, 0.82];
const BUNNY_AT = new THREE.Vector3(0, HUB.top + 0.012, 0.06);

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
    c.setHex(typeof p.color === 'number' ? p.color : choose[p.color] ?? Object.values(kind.variants[p.color] ?? [0xffffff])[0]);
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

function desk(t: number): Kind {
  const b = builder(t);
  b.box(DESK.halfW * 2 + 2.4, 0.12, DESK.z1 - DESK.z0 + 3.4, 0, -0.06, (DESK.z0 + DESK.z1) / 2 - 1.1, 0x123456); // bleeds off the panel
  // The hub: a small roadmap board with three lanes and a screen disc in the middle lane.
  b.box(HUB.halfW * 2, HUB.top, HUB.halfD * 2, 0, HUB.top / 2, 0, 0x22406a);
  [CORAL, MUSTARD, TEAL].forEach((col, i) => {
    b.box(0.75, 0.008, 1.5, LANE_X[i], HUB.top + 0.004, 0.02, 0x2d5384, false);
    b.box(0.68, 0.02, 0.14, LANE_X[i], HUB.top + 0.01, -0.7, col);
  });
  b.cyl(0.34, 0.012, BUNNY_AT.x, HUB.top + 0.006, BUNNY_AT.z, 0x3a6fa5, 'y', true, 40); // the bunny's stage
  return { name: 'desk', ...b, variants: {} };
}

export interface Hub {
  /** The chapter is (or isn't) the active one. Becoming active replays the drop. */
  setActive(on: boolean): void;
  dispose(): void;
}

export async function startHub(canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean; bunnyUrl?: string } = {}): Promise<Hub> {
  await initRapier();
  const reducedMotion = opts.reducedMotion || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.localClippingEnabled = true;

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

  // ---- physics: desk, hub board, and invisible walls round the desk so the chaos stays in frame
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  world.timestep = STEP;
  const ground = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  const solid = (hx: number, hy: number, hz: number, x: number, y: number, z: number) =>
    world.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setTranslation(x, y, z).setFriction(0.7).setRestitution(0.6), ground);
  const cz = (DESK.z0 + DESK.z1) / 2, hz = (DESK.z1 - DESK.z0) / 2;
  solid(DESK.halfW + 1, 0.5, hz + 1, 0, -0.5, cz);
  solid(HUB.halfW, HUB.top / 2, HUB.halfD, 0, HUB.top / 2, 0);
  const H = 4;
  solid(0.2, H, hz + 0.4, -DESK.halfW - 0.2, H, cz);
  solid(0.2, H, hz + 0.4, DESK.halfW + 0.2, H, cz);
  solid(DESK.halfW + 0.4, H, 0.2, 0, H, DESK.z0 - 0.2);
  solid(DESK.halfW + 0.4, H, 0.2, 0, H, DESK.z1 + 0.2);

  const xAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2));
  const zAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0));
  const objs: Obj[] = [];
  const rand = (a: number, b: number) => a + Math.random() * (b - a);
  const yawQ = (yaw: number) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);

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
    const o: Obj = {
      group, body, home, homeQ: yawQ(yaw), mode: 'home', startAt: 0,
      from: new THREE.Vector3(), fromQ: new THREE.Quaternion(), t0: 0, dur: 0,
    };
    objs.push(o);
    return o;
  }

  // The roadmap on the hub: cards and pads in the side lanes, the bunny's screen in the middle.
  const HS = 0.8;
  add(indexCard, HS, LANE_X[0], -0.3, { accent: CORAL }, HUB.top);
  add(stickyNote, HS, LANE_X[0] - 0.1, 0.36, { note: 0xffe066 }, HUB.top);
  add(stickyNote, HS, LANE_X[2] - 0.1, -0.3, { note: 0x8ee3c8 }, HUB.top);
  add(indexCard, HS, LANE_X[2], 0.36, { accent: TEAL }, HUB.top);

  // Stations on an ellipse round the hub, back row first. Each gets a wire from the hub.
  const RX = 2.45, RZ = 1.5;
  const stations: { make: (t: number) => Kind; scale: number; deg: number; choose: Record<string, number> }[] = [
    { make: terminal, scale: 0.95, deg: 157.5, choose: { shell: 0xb9bcc4 } }, // engineering
    { make: clipboard, scale: 0.95, deg: 112.5, choose: { board: 0xb07a45 } }, // QA
    { make: docsBooklet, scale: 0.95, deg: 67.5, choose: { cover: BLUE } }, // docs
    { make: splitMonitor, scale: 0.95, deg: 22.5, choose: {} }, // sales demo
    { make: phone, scale: 1.35, deg: -22.5, choose: { body: BLACK } },
    { make: vrHeadset, scale: 0.95, deg: -67.5, choose: { shell: 0xefe6d8, strap: 0x45474f } },
    { make: stickyNote, scale: 1.0, deg: -112.5, choose: { note: 0xff8fb1 } }, // design
    { make: marker, scale: 1.0, deg: -157.5, choose: { cap: CORAL } }, // design
  ];
  const stationObjs = stations.map((s) => {
    const a = THREE.MathUtils.degToRad(s.deg);
    const x = RX * Math.cos(a), z = -RZ * Math.sin(a);
    return add(s.make, s.scale, x, z, s.choose, 0, -0.18 * x);
  });

  // ---- wires: dim cables from the hub's edge to each station, with a glowing copy that grows along them
  const SEG = 32, RAD = 6;
  const wireDim = new THREE.MeshBasicMaterial({ color: 0x1d4a75 });
  const wireLit = new THREE.MeshBasicMaterial({ color: 0xd6ecff });
  wireLit.toneMapped = false;
  const wireHalo = new THREE.MeshBasicMaterial({ color: GLOW, transparent: true, opacity: 0.35, blending: THREE.AdditiveBlending, depthWrite: false });
  const wires = stationObjs.map((o) => {
    const dx = o.home.x, dz = o.home.z;
    const k = Math.min(HUB.halfW / Math.abs(dx || 1e-6), HUB.halfD / Math.abs(dz || 1e-6));
    const start = new THREE.Vector3(dx * k, 0.03, dz * k);
    const end = new THREE.Vector3(dx, 0.03, dz).addScaledVector(new THREE.Vector3(dx, 0, dz).normalize(), -0.32);
    const mid = start.clone().lerp(end, 0.5).add(new THREE.Vector3(-dz, 0, dx).normalize().multiplyScalar(0.18));
    const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
    const dim = new THREE.Mesh(new THREE.TubeGeometry(curve, SEG, 0.022, RAD), wireDim);
    const lit = new THREE.Mesh(new THREE.TubeGeometry(curve, SEG, 0.026, RAD), wireLit);
    const halo = new THREE.Mesh(new THREE.TubeGeometry(curve, SEG, 0.07, RAD), wireHalo);
    scene.add(dim, lit, halo);
    return { curve, dim, lit, halo };
  });
  /** 0..1 of each wire glowing, from the hub outwards. */
  function setGlow(i: number, p: number) {
    const n = Math.round(THREE.MathUtils.clamp(p, 0, 1) * SEG) * RAD * 6;
    wires[i].lit.geometry.setDrawRange(0, n);
    wires[i].halo.geometry.setDrawRange(0, n);
  }
  const wiresVisible = (on: boolean) => wires.forEach((w) => { w.dim.visible = on; w.lit.visible = on; w.halo.visible = on; });

  // ---- the bunny: a real scan, cel-shaded, revealed bottom-up as stream blocks arrive
  const clip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0);
  let bunny: { group: THREE.Group; targets: THREE.Vector3[]; top: number; bottom: number } | null = null;
  const NB = 40;
  const blocks = new THREE.InstancedMesh(new THREE.BoxGeometry(0.05, 0.05, 0.05), new THREE.MeshToonMaterial({ color: GLOW, gradientMap: ramp }), NB);
  blocks.count = 0;
  blocks.frustumCulled = false;
  scene.add(blocks);
  if (opts.bunnyUrl) {
    try {
      const res = await fetch(opts.bunnyUrl);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const buf = await res.arrayBuffer();
      const [nv, nt] = new Uint32Array(buf, 0, 2);
      const pos = new Float32Array(buf, 8, nv * 3);
      const idx = new Uint16Array(buf, 8 + nv * 12, nt * 3);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(pos.slice(), 3));
      geo.setIndex(new THREE.BufferAttribute(idx.slice(), 1));
      // Sit it on the disc, 0.62 tall, facing the camera.
      geo.computeBoundingBox();
      const bb = geo.boundingBox!;
      const s = 0.62 / (bb.max.y - bb.min.y);
      geo.translate(-(bb.min.x + bb.max.x) / 2, -bb.min.y, -(bb.min.z + bb.max.z) / 2);
      geo.scale(s, s, s);
      geo.rotateY(0.5);
      geo.computeVertexNormals();
      // Ink: the same mesh pushed out along its normals, drawn back faces only.
      const shell = geo.clone();
      const p = shell.attributes.position, nrm = shell.attributes.normal;
      for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) + nrm.getX(i) * T_WORLD, p.getY(i) + nrm.getY(i) * T_WORLD, p.getZ(i) + nrm.getZ(i) * T_WORLD);
      const bFill = new THREE.MeshToonMaterial({ color: 0xece4d6, gradientMap: ramp, clippingPlanes: [clip] });
      bFill.toneMapped = false;
      const bInk = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide, clippingPlanes: [clip] });
      bInk.toneMapped = false;
      const group = new THREE.Group();
      group.add(new THREE.Mesh(geo, bFill), new THREE.Mesh(shell, bInk));
      group.position.copy(BUNNY_AT);
      scene.add(group);
      // Stream targets: surface points, lowest first, so the reveal climbs with each arrival.
      const targets: THREE.Vector3[] = [];
      for (let i = 0; i < NB; i++) {
        const v = Math.floor(((i + 0.5) / NB) * p.count);
        targets.push(new THREE.Vector3().fromBufferAttribute(geo.attributes.position, v).add(BUNNY_AT));
      }
      targets.sort((a, b) => a.y - b.y);
      bunny = { group, targets, bottom: BUNNY_AT.y - 0.01, top: BUNNY_AT.y + 0.64 };
    } catch (err) {
      console.warn('Bunny model unavailable.', err);
    }
  }
  let reveal = 0; // 0..1 of the bunny shown
  const setReveal = (r: number) => {
    reveal = r;
    if (!bunny) return;
    clip.constant = THREE.MathUtils.lerp(bunny.bottom, bunny.top, r);
    bunny.group.visible = r > 0;
  };
  setReveal(0);

  // ---- camera: a three-quarter view from the front, fitted to the panel
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  const look = new THREE.Vector3(0, 0, 0.0);
  const dir = new THREE.Vector3(0, Math.sin(0.9), Math.cos(0.9));
  const corners = [-2.85, 2.85].flatMap((x) => [0, 0.6].flatMap((y) => [-1.95, 1.9].map((z) => new THREE.Vector3(x, y, z))));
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
  type Phase = 'drop' | 'loose' | 'tidy' | 'wire' | 'stream' | 'done';
  let phase: Phase = 'done';
  let phaseAt = 0;
  let calm = 0;
  let streamed = false;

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
    wiresVisible(true);
    wires.forEach((_, i) => setGlow(i, 1));
    blocks.count = 0;
    setReveal(1);
    streamed = true;
    phase = 'done';
    show();
  }
  function drop() {
    clock = 0;
    phase = 'drop';
    phaseAt = 0;
    calm = 0;
    streamed = false;
    setReveal(0);
    blocks.count = 0;
    wiresVisible(false);
    const order = objs.map((_, i) => i).sort(() => Math.random() - 0.5);
    order.forEach((idx, n) => {
      const o = objs[idx];
      o.startAt = n * 0.07 + rand(0, 0.04);
      o.mode = 'wait';
      o.body.setEnabled(true); // a replay can start while pieces are still waiting (disabled)
      o.body.setBodyType(DYN, false);
      o.body.setTranslation({ x: rand(-2.8, 2.8), y: rand(4.5, 7), z: rand(-1.7, 1.6) }, false);
      o.body.setRotation(new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(0, 6.3), rand(0, 6.3), rand(0, 6.3))), false);
      o.body.setLinvel({ x: rand(-2.5, 2.5), y: -rand(1, 4), z: rand(-1.5, 1.5) }, false);
      o.body.setAngvel({ x: rand(-12, 12), y: rand(-12, 12), z: rand(-12, 12) }, false);
      o.body.setEnabled(false);
    });
    show();
  }
  /** Each loose piece hops out of the heap, top first, and bounces into its slot. */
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
      o.t0 = clock + n * 0.08;
      o.dur = HOP + Math.min(0.2, o.from.distanceTo(o.home) * 0.06);
    });
  }

  const tp = new THREE.Vector3();
  const tq = new THREE.Quaternion();
  const bm = new THREE.Matrix4();
  const WIRE_T = 0.7; // seconds for one wire to light, hub to station
  const ENG = 0; // the engineering wire carries the stream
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
      if (all && ((calm > 18 && since > 0.6) || since > (phase === 'drop' ? 2.8 : 2))) tidy();
    } else if (phase === 'tidy') {
      if (objs.every((o) => o.mode === 'home')) {
        for (const o of objs) { o.body.setTranslation(o.home, false); o.body.setRotation(o.homeQ, false); }
        phase = 'wire';
        phaseAt = clock;
        wiresVisible(true);
        wires.forEach((_, i) => setGlow(i, 0));
      }
    } else if (phase === 'wire') {
      // Wires light up one after another, round the ring.
      const t = clock - phaseAt;
      wires.forEach((_, i) => setGlow(i, (t - i * 0.07) / WIRE_T));
      if (t > WIRE_T + wires.length * 0.07) {
        if (bunny && !streamed) { phase = 'stream'; phaseAt = clock; } else phase = 'done';
      }
    } else if (phase === 'stream' && bunny) {
      // Blocks run down the engineering wire from the terminal to the hub, then fly onto the
      // bunny; it builds up from the bottom as they land.
      const t = clock - phaseAt;
      const curve = wires[ENG].curve;
      let arrived = 0;
      blocks.count = NB;
      for (let i = 0; i < NB; i++) {
        const t0 = i * 0.035;
        const u = (t - t0) / 0.5; // along the wire
        const v = (t - t0 - 0.5) / 0.22; // wire end to the bunny
        if (u < 0 || v >= 1) {
          if (v >= 1) arrived = i + 1;
          bm.makeScale(0, 0, 0);
        } else if (u < 1) {
          curve.getPoint(1 - u, tp);
          tp.y += 0.05;
          bm.makeTranslation(tp.x, tp.y, tp.z);
        } else {
          curve.getPoint(0, tp);
          tp.y += 0.05;
          tp.lerp(bunny.targets[i], smooth(v));
          tp.y += Math.sin(Math.PI * v) * 0.25;
          bm.makeTranslation(tp.x, tp.y, tp.z);
        }
        blocks.setMatrixAt(i, bm);
      }
      blocks.instanceMatrix.needsUpdate = true;
      setReveal(arrived / NB);
      if (arrived >= NB) { blocks.count = 0; setReveal(1); streamed = true; phase = 'done'; }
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
    if (phase !== 'drop') {
      // Knocked loose: the wires go dark until everything is back.
      phase = 'loose'; phaseAt = clock; calm = 0;
      wires.forEach((_, i) => setGlow(i, 0));
      if (!streamed) { blocks.count = 0; setReveal(0); }
    }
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
      heights() { return objs.map((o) => +o.body.translation().y.toFixed(3)); },
      bunny: () => !!bunny,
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
      scene.traverse((m) => {
        if (m instanceof THREE.Mesh) {
          m.geometry.dispose();
          for (const mat of [m.material].flat()) if (mat !== fill && mat !== ink) mat.dispose();
        }
      });
      fill.dispose(); ink.dispose(); ramp.dispose();
      renderer.dispose();
    },
  };
}
