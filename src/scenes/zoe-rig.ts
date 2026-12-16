// Zoë as a rigged, animatable dog (KEV-430). zoe.ts builds her as 47 separate pieces, each on
// one joint; here they're merged into three skinned meshes (merle coat, flat colours, ink) that
// share one skeleton, so she's three draw calls on a phone. The skeleton adds joints the model
// doesn't have: each leg bends at the elbow/knee and the wrist/hock, and the tail has three
// segments. Vertices blend between neighbouring joints by height (legs) or by distance along
// the tail, so the sweeps bend smoothly and the flush markings stay flush.
import * as THREE from 'three';
import type { Part } from './pile-parts';
import { merleCoat, zoe } from './zoe';

type V = [number, number, number];
export type Leg = 'frontL' | 'frontR' | 'hindL' | 'hindR';
export const LEGS: Leg[] = ['frontL', 'frontR', 'hindL', 'hindR'];
/** Heights of the two lower joints on each leg: front elbow and wrist, hind knee and hock. */
const JOINT_Y = { front: [0.25, 0.09], hind: [0.27, 0.14] } as const;
const LEG_BLEND = 0.035; // half-width of the bend zone at each leg joint
/** zoe.ts turns her head 25° toward the viewer for the review page; this faces it forward. */
export const HEAD_STRAIGHT = (25 * Math.PI) / 180;
/**
 * The VR headset on her face (KEV-441), in the head joint's frame: position (model units), length
 * of the headset (model units), nose-up tilt and turn (radians). Tune in /dev/zoe?view=rig.
 */
export const HEADSET = { x: 0.075, y: 0.13, z: 0.025, size: 0.265, tilt: 0, turn: 0 }; // fitted by Kevan
/** Puts a headset mesh (`len` long as built) on her head. The head geometry sits 25° off its joint's axes, and the visor faces +z. */
export function placeHeadset(obj: THREE.Object3D, len: number, h = HEADSET) {
  obj.position.set(h.x, h.y, h.z);
  obj.rotation.set(0, Math.PI / 2 - HEAD_STRAIGHT + h.turn, h.tilt, 'YXZ');
  obj.scale.setScalar(h.size / len);
}
// Spine joints (KEV-433), along her length (x): mid-back and behind the shoulders, and the
// stretch of body each bend spreads over.
const SPINE_X = -0.05, CHEST_X = 0.12, SPINE_BLEND = [-0.17, 0.07], CHEST_BLEND = [0.02, 0.2];
const TAIL_BLEND = 0.09; // the same along the tail, as a fraction of its length

export interface ZoeRig {
  /** Place and turn this in the world. Paws rest on y = 0; her nose points along +x. */
  root: THREE.Group;
  body: THREE.Bone;
  /** Mid-back and chest joints (KEV-433): bend her spine, e.g. to curl up asleep. The game leaves them at rest. */
  spine: THREE.Bone;
  chest: THREE.Bone;
  head: THREE.Bone;
  /** Base, middle, tip. */
  tail: THREE.Bone[];
  /** Shoulder or hip, elbow or knee, wrist or hock. */
  legs: Record<Leg, [THREE.Bone, THREE.Bone, THREE.Bone]>;
  /** Child of the head where carried things go. */
  mouth: THREE.Object3D;
  materials: THREE.Material[];
  /** Advance the procedural animation. */
  animate(dt: number, s: Motion): void;
  dispose(): void;
}

export interface Motion {
  /** Ground speed in units per second (she's about 0.8 long). */
  speed: number;
  /** Excitement 0..1: tail height and wag speed. */
  wag: number;
  /** Play bow 0..1. */
  bow: number;
  /** Carrying something: head held up. */
  carry: boolean;
  /** Head turn toward something, radians (+ = her left). */
  look: number;
  /** Lean into a turn, radians. */
  lean: number;
  /** Turning rate, radians per second: turning on the spot, she steps round. */
  turn?: number;
  /** Being petted, 0..1: leans in, tilts her head, wiggles her rear. */
  pet?: number;
  /** Head down to pick up or drop, 0..1. */
  dip?: number;
  /** Asleep, 0..1 (KEV-441): blends every joint to the curled nap pose from the Min couch still. */
  sleep?: number;
  /** Waking stretch, 0..1: rear up and back, hind legs pushed out straight behind. */
  stretch?: number;
  /** Reduced motion: hold a calm standing pose. */
  still: boolean;
}

// Gaits (KEV-441): which part of the stride each foot lands at (fraction of a cycle), the share
// of the stride it's on the ground (duty), and strides per second for a speed (model units/s).
// Trot: diagonal pairs. Canter: three beats, the diagonal pair together. Gallop: rotary, hind
// pair then front pair, with a gathered flight while the hinds swing under her.
// KEV-539, from dog gait studies (e.g. Fischer & Lilje, Dogs in Motion; PMC6826507): the walk is
// a four-beat lateral sequence (left hind, left fore, right hind, right fore), the fore landing
// a little under a quarter-stride after the hind on its side, each paw down ~60% of the stride;
// the trot's diagonal pairs are down ~45%, so there's a brief float between them.
type GaitName = 'walk' | 'trot' | 'canter' | 'gallop';
const GAITS: GaitName[] = ['walk', 'trot', 'canter', 'gallop'];
const GAIT: Record<GaitName, { offset: Record<Leg, number>; duty: number; freq: (v: number) => number }> = {
  walk: { offset: { hindL: 0, frontL: 0.22, hindR: 0.5, frontR: 0.72 }, duty: 0.62, freq: (v) => 1.35 + 0.45 * v },
  trot: { offset: { frontR: 0, hindL: 0, frontL: 0.5, hindR: 0.5 }, duty: 0.45, freq: (v) => 1.8 + 0.4 * v },
  canter: { offset: { hindL: 0, hindR: 0.3, frontL: 0.3, frontR: 0.6 }, duty: 0.32, freq: () => 2.6 },
  gallop: { offset: { hindL: 0, hindR: 0.1, frontR: 0.4, frontL: 0.5 }, duty: 0.27, freq: (v) => 2.8 + 0.2 * Math.max(0, v - 4) },
};

// The nap pose (KEV-441), adapted from the couch still (dev/couch.astro): on her belly, rolled a
// little onto one hip, spine curled, legs tucked like a loaf, chin down on her front paws, tail
// round her hip. Joint rotations as Euler x, y, z; body is the trunk's root.
const NAP = {
  roll: -0.25, lift: -0.3,
  spine: [0, -0.35, 0], chest: [0, -0.25, 0],
  head: [-0.2, -0.15, -0.3], // + HEAD_STRAIGHT on y
  front: [-1.5, 2.7, 0.3], hind: [1.5, -1.9, 1.7],
  tailAt: [0.03, 0.07, 0], tail: [[0, 0, -0.15], [0, 1.0, -0.5], [0, 1.3, -0.3]],
};

const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

export function createZoeRig(fillTemplate: THREE.MeshToonMaterial, inkTemplate: THREE.MeshBasicMaterial, outline = 0.012, asleep = false): ZoeRig {
  const kind = zoe(outline, asleep);
  const pivots = kind.bones as Record<string, V>;

  // Model-space copies of each piece (fill and shell), grouped by the joint they're on.
  interface Piece { part: Part; fill: THREE.BufferGeometry; coat: Float32Array; shell: THREE.BufferGeometry | null }
  const pieces: Piece[] = kind.parts.map((part) => {
    const fill = part.geo.index ? part.geo.toNonIndexed() : part.geo.clone();
    if (!fill.attributes.normal) fill.computeVertexNormals();
    const coat = new Float32Array(fill.attributes.position.array);
    fill.applyMatrix4(part.matrix);
    let shell: THREE.BufferGeometry | null = null;
    if (part.shell) {
      shell = part.shell.index ? part.shell.toNonIndexed() : part.shell.clone();
      shell.applyMatrix4(part.matrix);
    }
    return { part, fill, coat, shell };
  });
  const vertsOf = (bone: string) => {
    const out: THREE.Vector3[] = [];
    for (const p of pieces) {
      if (p.part.bone !== bone) continue;
      const a = p.fill.attributes.position;
      for (let i = 0; i < a.count; i++) out.push(new THREE.Vector3().fromBufferAttribute(a, i));
    }
    return out;
  };
  const centroid = (vs: THREE.Vector3[], fallback: THREE.Vector3) =>
    vs.length ? vs.reduce((s, v) => s.add(v), new THREE.Vector3()).divideScalar(vs.length) : fallback.clone();

  // ---- skeleton (all in model space first; bones get parent-relative positions below)
  const bones: THREE.Bone[] = [];
  const at = new Map<THREE.Bone, THREE.Vector3>();
  const bone = (name: string, p: THREE.Vector3, parent?: THREE.Bone) => {
    const b = new THREE.Bone();
    b.name = name;
    at.set(b, p.clone());
    b.position.copy(parent ? p.clone().sub(at.get(parent)!) : p);
    parent?.add(b);
    bones.push(b);
    return b;
  };
  const body = bone('body', new THREE.Vector3());
  const spine = bone('spine', new THREE.Vector3(SPINE_X, 0.45, 0), body);
  const chest = bone('chest', new THREE.Vector3(CHEST_X, 0.47, 0), spine);
  const head = bone('head', new THREE.Vector3(...pivots.head), chest);

  const legs = {} as ZoeRig['legs'];
  for (const leg of LEGS) {
    const [y1, y2] = JOINT_Y[leg.startsWith('front') ? 'front' : 'hind'];
    const vs = vertsOf(leg);
    const top = new THREE.Vector3(...pivots[leg]);
    const near = (y: number) => {
      const c = centroid(vs.filter((v) => Math.abs(v.y - y) < 0.015), new THREE.Vector3(top.x, y, top.z));
      return c.setY(y);
    };
    const upper = bone(leg, top, leg.startsWith('front') ? chest : body);
    const lower = bone(leg + '2', near(y1), upper);
    const foot = bone(leg + '3', near(y2), lower);
    legs[leg] = [upper, lower, foot];
  }

  // Tail: measure along the line from its root to its farthest point.
  const tailVs = vertsOf('tail');
  const tailBase = new THREE.Vector3(...pivots.tail);
  const far = tailVs.reduce((f, v) => (v.distanceTo(tailBase) > f.distanceTo(tailBase) ? v : f), tailBase.clone().add(new THREE.Vector3(-0.2, -0.2, 0)));
  const tailDir = far.clone().sub(tailBase);
  const tailLen = tailDir.length();
  tailDir.normalize();
  const along = (v: THREE.Vector3) => v.clone().sub(tailBase).dot(tailDir) / tailLen;
  const tailAt = (u: number) =>
    centroid(tailVs.filter((v) => Math.abs(along(v) - u) < 0.04), tailBase.clone().addScaledVector(tailDir, u * tailLen)).setZ(0);
  const t0 = bone('tail', tailBase, body);
  const t1 = bone('tail2', tailAt(1 / 3), t0);
  const t2 = bone('tail3', tailAt(2 / 3), t1);
  const tail = [t0, t1, t2];
  // Each tail segment wags about the axis across its own direction, so the swing reads as
  // side to side however high the tail is held.
  const segDir = [at.get(t1)!.clone().sub(at.get(t0)!), at.get(t2)!.clone().sub(at.get(t1)!), far.clone().sub(at.get(t2)!)];
  const wagAxis = segDir.map((d) => new THREE.Vector3(d.y, -d.x, 0).normalize());

  const index = new Map(bones.map((b, i) => [b.name, i]));
  const I = (name: string) => index.get(name)!;

  // ---- skin weights, from each vertex's model-space position
  function weights(group: string | undefined, v: THREE.Vector3): [number, number][] {
    if (!group) {
      // The trunk bends along its length: rear on the body (hips), middle on the spine, front on the chest.
      const ws = smooth(SPINE_BLEND[0], SPINE_BLEND[1], v.x), wc = smooth(CHEST_BLEND[0], CHEST_BLEND[1], v.x);
      return [[I('body'), 1 - ws], [I('spine'), ws - wc], [I('chest'), wc]];
    }
    if (group === 'head') return [[I('head'), 1]];
    if (group === 'tail') {
      const u = along(v);
      const w1 = smooth(1 / 3 - TAIL_BLEND, 1 / 3 + TAIL_BLEND, u);
      const w2 = smooth(2 / 3 - TAIL_BLEND, 2 / 3 + TAIL_BLEND, u);
      return [[I('tail'), 1 - w1], [I('tail2'), w1 - w2], [I('tail3'), w2]];
    }
    const [y1, y2] = JOINT_Y[group.startsWith('front') ? 'front' : 'hind'];
    const lw = smooth(y1 + LEG_BLEND, y1 - LEG_BLEND, v.y);
    const fw = Math.min(lw, smooth(y2 + LEG_BLEND, y2 - LEG_BLEND, v.y));
    return [[I(group), 1 - lw], [I(group + '2'), lw - fw], [I(group + '3'), fw]];
  }

  // ---- merge into three skinned geometries
  function merge(sel: (p: Piece) => THREE.BufferGeometry | null, withCoat: boolean, withColor: boolean) {
    const pos: number[] = [], nrm: number[] = [], col: number[] = [], coat: number[] = [], si: number[] = [], sw: number[] = [];
    const c = new THREE.Color(), v = new THREE.Vector3();
    for (const p of pieces) {
      const g = sel(p);
      if (!g) continue;
      const a = g.attributes.position, n = g.attributes.normal;
      if (withColor) c.setHex(p.part.color as number);
      for (let i = 0; i < a.count; i++) {
        v.fromBufferAttribute(a, i);
        pos.push(v.x, v.y, v.z);
        if (n) nrm.push(n.getX(i), n.getY(i), n.getZ(i));
        if (withColor) col.push(c.r, c.g, c.b);
        if (withCoat) coat.push(p.coat[i * 3], p.coat[i * 3 + 1], p.coat[i * 3 + 2]);
        const w = weights(p.part.bone, v).filter(([, x]) => x > 1e-4);
        for (let k = 0; k < 4; k++) {
          si.push(w[k]?.[0] ?? 0);
          sw.push(w[k]?.[1] ?? 0);
        }
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    if (nrm.length === pos.length) geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
    if (withColor) geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    if (withCoat) geo.setAttribute('coat', new THREE.Float32BufferAttribute(coat, 3));
    geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(si, 4));
    geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(sw, 4));
    return geo;
  }
  const coatGeo = merge((p) => (p.part.merle ? p.fill : null), true, true);
  const flatGeo = merge((p) => (p.part.merle ? null : p.fill), false, true);
  const inkGeo = merge((p) => p.shell, false, false);
  for (const p of pieces) {
    p.fill.dispose();
    p.shell?.dispose();
  }

  const coatMat = merleCoat(fillTemplate.clone(), 'coat');
  const flatMat = fillTemplate.clone();
  for (const m of [coatMat, flatMat]) {
    m.vertexColors = true;
    m.color.setHex(0xffffff);
  }
  const inkMat = inkTemplate.clone();

  const root = new THREE.Group();
  root.add(body);
  root.updateMatrixWorld(true);
  const skeleton = new THREE.Skeleton(bones);
  ([[coatGeo, coatMat], [flatGeo, flatMat], [inkGeo, inkMat]] as const).map(([g, m]) => {
    const mesh = new THREE.SkinnedMesh(g, m);
    mesh.frustumCulled = false;
    mesh.bind(skeleton, new THREE.Matrix4());
    root.add(mesh);
    return mesh;
  });

  // Mouth: just behind and below the tip of her nose.
  const headVs = vertsOf('head');
  const tip = headVs.reduce((t, v) => (v.x > t.x ? v : t), new THREE.Vector3(...pivots.head));
  const mouth = new THREE.Object3D();
  mouth.position.set(tip.x - 0.05, tip.y - 0.06, 0).sub(at.get(head)!);
  head.add(mouth);

  // ---- procedural animation
  const rest = new Map(bones.map((b) => [b, b.position.clone()]));
  const hip = at.get(legs.hindL[0])!.clone().setZ(0); // the bow pivots about her hips
  let cycle = 0, wagPhase = 0, time = 0, strS = 0, bowS = 0, dipS = 0, petS = 0, wagS = 0.5, speedS = 0, stepS = 0;
  let gaitNow: GaitName = 'walk';
  const mix: Record<GaitName, number> = { walk: 1, trot: 0, canter: 0, gallop: 0 };
  const q = new THREE.Quaternion(), qz = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1);
  const tmp = new THREE.Vector3(), qn = new THREE.Quaternion(), eu = new THREE.Euler();

  // Two-joint leg IK in her side plane (KEV-441). Each leg's rest shape, in model space: the
  // shoulder/hip (A), elbow/knee (B) and wrist/hock (C), segment lengths, and which way it bends.
  const legGeo = Object.fromEntries(LEGS.map((leg) => {
    const [u, l, f] = legs[leg];
    const A = at.get(u)!, B = at.get(l)!, C = at.get(f)!;
    const au = Math.atan2(B.y - A.y, B.x - A.x), al = Math.atan2(C.y - B.y, C.x - B.x);
    return [leg, {
      a: Math.hypot(B.x - A.x, B.y - A.y), b: Math.hypot(C.x - B.x, C.y - B.y), au, al,
      bend: leg.startsWith('front') ? -1 : 1, // elbows bend back, knees forward (her legs are straight at rest)
      foot: new THREE.Vector2(C.x, C.y), // where the wrist/hock sits standing
    }];
  })) as Record<Leg, { a: number; b: number; au: number; al: number; bend: number; foot: THREE.Vector2 }>;
  const ik = { u: 0, l: 0 };
  /** Upper and lower rotations that put the wrist/hock at (tx, ty), relative to the shoulder in the parent's frame. */
  function solve(leg: Leg, tx: number, ty: number) {
    const g = legGeo[leg];
    const d = Math.min(g.a + g.b - 1e-4, Math.max(Math.abs(g.a - g.b) + 1e-4, Math.hypot(tx, ty)));
    const gam = Math.acos(Math.min(1, Math.max(-1, (g.a * g.a + d * d - g.b * g.b) / (2 * g.a * d))));
    const tu = Math.atan2(ty, tx) + g.bend * gam;
    const ex = g.a * Math.cos(tu), ey = g.a * Math.sin(tu);
    const tl = Math.atan2(ty - ey, tx - ex);
    ik.u = tu - g.au;
    ik.l = tl - tu - (g.al - g.au);
  }

  function animate(dt: number, s: Motion) {
    time += dt;
    // Ease the inputs so state changes don't snap.
    const k = 1 - Math.exp(-dt * 8);
    bowS += ((s.still ? 0 : s.bow) - bowS) * k;
    dipS += ((s.dip ?? 0) - dipS) * (1 - Math.exp(-dt * 14));
    petS += ((s.still ? 0 : s.pet ?? 0) - petS) * (1 - Math.exp(-dt * 5));
    wagS += ((s.still ? 0.2 : s.wag) - wagS) * (1 - Math.exp(-dt * 3));
    speedS += ((s.still ? 0 : s.speed) - speedS) * k;
    strS += ((s.still ? 0 : s.stretch ?? 0) - strS) * k;
    // Turning on the spot: she steps round instead of spinning on her feet.
    stepS += ((s.still ? 0 : Math.min(1, Math.abs(s.turn ?? 0) / 2.5)) - stepS) * k;
    const v = speedS;

    // Pick a gait by speed (with a little hysteresis) and cross-fade to it over ~0.3 s.
    // Walk below ~1 unit/s, trot to ~2.5, canter, then gallop (with a little hysteresis).
    const want: GaitName = v > (gaitNow === 'gallop' ? 3.6 : 3.8) ? 'gallop' : v > (gaitNow === 'canter' || gaitNow === 'gallop' ? 2.4 : 2.6) ? 'canter'
      : v > (gaitNow === 'walk' ? 1.1 : 0.9) ? 'trot' : 'walk';
    gaitNow = want;
    let tot = 0;
    for (const g of GAITS) tot += (mix[g] += ((g === want ? 1 : 0) - mix[g]) * (1 - Math.exp(-dt * 8)));
    for (const g of GAITS) mix[g] /= tot;
    const blend = (f: (g: GaitName) => number) => GAITS.reduce((sum, g) => sum + mix[g] * f(g), 0);
    // No two real strides are alike: let the cadence drift a few percent (slow, non-repeating).
    const drift = 1 + 0.03 * Math.sin(time * 0.71) + 0.02 * Math.sin(time * 1.93 + 1.3);
    const freq = blend((g) => GAIT[g].freq(v)) * drift;
    const duty = blend((g) => GAIT[g].duty);
    // Advance the stride by distance covered: each stance sweeps the foot back exactly as far as
    // her body travels in that time, so a planted paw stays put.
    cycle = (cycle + dt * Math.max(freq, 1.6 * stepS)) % 1;
    const reach = ((s.still ? 0 : s.speed) * duty) / Math.max(freq, 0.01); // stance length, model units: the actual speed, not the eased one, so a slowing paw doesn't skid
    const moving = Math.max(smooth(0.03, 0.5, v), stepS); // 0 standing .. 1 walking
    const lift = (0.035 * mix.walk + 0.045 * mix.trot + 0.065 * mix.canter + 0.085 * mix.gallop) * moving * (0.9 + 0.1 * drift);
    const run = mix.canter * 0.6 + mix.gallop;
    const gait = mix.walk + mix.trot; // the symmetric gaits: hips roll and the spine sways side to side
    const at2pi = (c: number) => Math.cos(2 * Math.PI * c);

    // Body. Walk and trot: lowest mid-stance, highest as the load passes to the next paws, twice
    // a stride (the old bob peaked four times: the jitter). Canter: a rocking horse. Gallop: nose
    // down as the fronts land, up as the hinds land, rising through the gathered flight. The
    // spine coils and uncoils through the canter and gallop. Lean into turns; bow about the hips.
    const bob = moving * (mix.walk * 0.007 * at2pi(2 * (cycle - 0.06)) + mix.trot * 0.013 * at2pi(2 * (cycle + 0.025))
      + mix.canter * 0.03 * Math.max(0, at2pi(cycle - 0.05)) + mix.gallop * 0.05 * Math.pow(Math.max(0, at2pi(cycle - 0.88)), 2));
    const pitch = 0.12 * strS + moving * (mix.walk * 0.012 * at2pi(2 * (cycle - 0.18)) + mix.trot * 0.012 * at2pi(2 * (cycle - 0.2))
      + mix.canter * 0.08 * at2pi(cycle - 0.15) + mix.gallop * 0.08 * at2pi(cycle - 0.12)) - 0.3 * bowS;
    const flex = moving * (mix.canter * 0.1 * at2pi(cycle - 0.9) + mix.gallop * 0.24 * at2pi(cycle - 0.95)); // + = arched
    // The hips roll toward the swinging hind leg and the trunk snakes: hips and shoulders yaw
    // opposite ways once a stride. Small, but without it she moves like a table.
    const sway = moving * gait * (1 - 0.5 * stepS);
    const roll = sway * (0.035 * mix.walk + 0.03 * mix.trot) * Math.sin(2 * Math.PI * cycle);
    const yaw = sway * 0.045 * Math.sin(2 * Math.PI * (cycle - 0.1));
    body.rotation.set((s.still ? 0 : s.lean) + petS * 0.06 + roll, petS * 0.12 * Math.sin(time * 9) + yaw, pitch + petS * 0.05);
    const turned = hip.clone().applyEuler(body.rotation);
    body.position.copy(hip).sub(turned).setX(hip.x - turned.x + 0.05 * strS).setY(hip.y - turned.y + bob - 0.035 * bowS - moving * (0.035 * mix.walk + 0.04 * mix.trot + 0.06 * mix.canter + 0.065 * mix.gallop)); // lower on the move: her legs are straight standing, so they need room to reach
    spine.rotation.set(-0.4 * roll, -1.1 * yaw, -0.55 * flex);
    chest.rotation.set(-0.3 * roll, -0.9 * yaw, -0.45 * flex);

    // Legs. Standing (and bowing) they hold a pose; moving, each wrist/hock follows a path in her
    // own frame (back along the ground in stance, up and forward in swing) and IK bends the leg to
    // it, so a paw on the ground stays where it landed.
    root.updateMatrixWorld(true);
    const ik0 = smooth(0, 0.35, moving);
    for (const leg of LEGS) {
      const [u, l, f] = legs[leg];
      const front = leg.startsWith('front');
      const g = legGeo[leg];
      const c = (cycle - blend((x) => GAIT[x].offset[leg]) + 2) % 1;
      let x: number, y: number, tilt: number;
      if (c < duty) {
        const p = c / duty;
        x = reach * (0.5 - p);
        y = 0;
        tilt = front ? -0.5 * smooth(0.7, 1, p) * moving : 0; // the wrist rolls over as it pushes off
      } else {
        // Swing (KEV-539): the paw snaps up early (peak about a third of the way), travels
        // forward fast, and a front paw reaches a touch past its landing spot, then settles
        // back onto it. The hind paw lifts lower and swings later, from the hock.
        const p = (c - duty) / (1 - duty);
        x = front
          ? reach * (smooth(0, 0.85, p) - 0.5 + 0.12 * Math.sin(Math.PI * smooth(0.3, 1, p)))
          : reach * (smooth(0.05, 1, p) - 0.5 + 0.05 * Math.sin(Math.PI * smooth(0.4, 1, p)));
        y = lift * (front ? Math.sin(Math.PI * Math.pow(p, 0.7)) : 0.8 * Math.sin(Math.PI * Math.pow(p, 0.85)));
        const fold = Math.sin(Math.PI * Math.min(1, p * 1.15)) * moving;
        tilt = front ? -1.4 * fold * (0.6 + 0.4 * run) : 0.5 * fold;
      }
      // The target in her root frame, then into the shoulder/hip's parent frame.
      const parentPitch = body.rotation.z + (front ? spine.rotation.z + chest.rotation.z : 0);
      u.getWorldPosition(tmp);
      root.worldToLocal(tmp);
      const tx = g.foot.x + x + (front ? 0.02 : -0.01) * run - tmp.x, ty = g.foot.y + y - tmp.y;
      const cs = Math.cos(-parentPitch), sn = Math.sin(-parentPitch);
      solve(leg, tx * cs - ty * sn, tx * sn + ty * cs);
      const fz = tilt - parentPitch - ik.u - ik.l; // paw keeps its own angle to the ground
      // Standing pose (bow) when still.
      const su = front ? bowS * 1.05 : bowS * 0.3 - 0.75 * strS, sl = front ? bowS * 0.25 : 0.35 * strS, sf = front ? bowS * 0.2 : 0.45 * strS;
      u.rotation.z = su + (ik.u - su) * ik0;
      l.rotation.z = sl + (ik.l - sl) * ik0;
      f.rotation.z = sf + (fz - sf) * ik0;
    }

    // Head: counter the bob, look around, up when carrying or bowing, down to pick up. Walking,
    // she nods as each front paw takes her weight (less at a trot), and holds her gaze steady
    // against the trunk's side-to-side snake.
    const nod = s.still ? 0 : -0.7 * (pitch + 0.3 * bowS) + 0.6 * flex * run + (1 - moving) * 0.025 * Math.sin(time * 1.7)
      - moving * (0.05 * mix.walk * at2pi(2 * (cycle - 0.3)) + 0.02 * mix.trot * at2pi(2 * (cycle - 0.08)));
    head.rotation.set(petS * (0.32 + 0.06 * Math.sin(time * 2.2)) + 0.5 * roll, HEAD_STRAIGHT + THREE.MathUtils.clamp(s.look, -0.7, 0.7) + petS * 0.25 + (s.still ? 0 : 0.7 * yaw),
      nod + (s.carry ? 0.22 : 0) + bowS * 0.45 - dipS * 0.75 + petS * 0.18);

    // Tail: a wave travelling from root to tip, the tip whipping widest. Happier = higher,
    // faster and wider, with the tip curling up: the sass.
    // Galloping, the tail streams out behind and the wag calms.
    const w = wagS;
    const wagFreq = 9 + 9 * w;
    // Advance the wag by its current speed; time * freq would jump whenever the speed changes.
    wagPhase += dt * wagFreq;
    const amp = s.still ? 0 : (0.18 + 0.32 * w) * (1 - 0.6 * run);
    const tl = [-(0.15 + 0.75 * w) * (1 - run) - 0.55 * run + 0.12 * flex, -0.3 * w * (1 - run), -0.45 * w * (1 - run) + 0.1 * run];
    const spread = [0.55, 0.9, 1.25];
    tail.forEach((b, i) => {
      q.setFromAxisAngle(wagAxis[i], amp * spread[i] * Math.sin(wagPhase - i * 0.95));
      qz.setFromAxisAngle(Z, tl[i]);
      b.quaternion.copy(qz).multiply(q);
    });
    // Keep bones that only rotate at their bind positions.
    for (const b of bones) if (b !== body) b.position.copy(rest.get(b)!);

    // Asleep: every joint eases to the nap pose, and she breathes.
    const sl = s.sleep ?? 0;
    if (sl > 0) {
      const e = sl * sl * (3 - 2 * sl), breath = Math.sin(time * 1.5);
      const to = (b: THREE.Bone, x: number, y: number, z: number) => b.quaternion.slerp(qn.setFromEuler(eu.set(x, y, z)), e);
      to(body, NAP.roll + 0.015 * breath, 0, 0);
      body.position.lerp(tmp.set(0, NAP.lift + 0.004 * breath, 0), e);
      to(spine, NAP.spine[0], NAP.spine[1], NAP.spine[2] + 0.02 * breath);
      to(chest, NAP.chest[0], NAP.chest[1], NAP.chest[2]);
      to(head, NAP.head[0], NAP.head[1] + HEAD_STRAIGHT, NAP.head[2]);
      for (const leg of LEGS) {
        const p = leg.startsWith('front') ? NAP.front : NAP.hind;
        const k2 = leg.endsWith('R') ? 1.08 : 0.94; // a little asymmetry reads as relaxed
        legs[leg].forEach((b, i) => to(b, 0, 0, p[i] * k2));
      }
      tail.forEach((b, i) => to(b, NAP.tail[i][0], NAP.tail[i][1], NAP.tail[i][2]));
      tail[0].position.addScaledVector(tmp.set(NAP.tailAt[0], NAP.tailAt[1], NAP.tailAt[2]), e);
    }
  }

  return {
    root, body, spine, chest, head, tail, legs, mouth,
    materials: [coatMat, flatMat, inkMat],
    animate,
    dispose() {
      for (const g of [coatGeo, flatGeo, inkGeo]) g.dispose();
      for (const m of [coatMat, flatMat, inkMat]) m.dispose();
    },
  };
}
