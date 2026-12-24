// Zoë as a rigged, animatable dog (KEV-430). zoe.ts builds her as 47 separate pieces, each on
// one joint; here they're merged into three skinned meshes (merle coat, flat colours, ink) that
// share one skeleton, so she's three draw calls on a phone. The skeleton adds joints the model
// doesn't have: each leg bends at the elbow/knee and the wrist/hock, and the tail has three
// segments. Vertices blend between neighbouring joints by height (legs) or by distance along
// the tail, so the sweeps bend smoothly and the flush markings stay flush.
import * as THREE from 'three';
import type { Part } from './pile-parts';
import { merleCoat, zoe } from './zoe';
import { pawLift, trunkPose, type Gait as GaitName } from './zoe-poses';
import { Contact, secondaryMotion, softTail } from './zoe-motion';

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
  /** Preview only: the floor travels instead of the root. */
  treadmill?: boolean;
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
  /** Which side the hand is on while she's petted, -1 (her left) to 1 (her right). */
  petSide?: number;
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
const GAITS: GaitName[] = ['walk', 'trot', 'canter', 'gallop'];
const GAIT: Record<GaitName, { offset: Record<Leg, number>; duty: number; freq: (v: number) => number }> = {
  walk: { offset: { hindL: 0, frontL: 0.22, hindR: 0.5, frontR: 0.72 }, duty: 0.62, freq: (v) => 1.35 + 0.45 * v },
  trot: { offset: { frontR: 0, hindL: 0.02, frontL: 0.5, hindR: 0.52 }, duty: 0.46, freq: (v) => 1.85 + 0.35 * v },
  canter: { offset: { hindL: 0, hindR: 0.26, frontL: 0.29, frontR: 0.58 }, duty: 0.33, freq: (v) => 2.45 + 0.15 * Math.max(0, v - 2.4) },
  gallop: { offset: { hindL: 0, hindR: 0.11, frontR: 0.43, frontL: 0.55 }, duty: 0.27, freq: (v) => 2.75 + 0.18 * Math.max(0, v - 3.6) },
};

/** Follows a value the way a body does: it starts gently, stops gently, and never overshoots. `pace` is about 4 / the seconds it takes. */
export function glide(pace: number) {
  let at = 0, speed = 0;
  return (dt: number, to: number) => {
    const e = Math.exp(-pace * dt), gap = at - to, push = (speed + pace * gap) * dt;
    at = to + (gap + push) * e;
    speed = (speed - pace * push) * e;
    return at;
  };
}

/** Like glide(), but it looks a little ahead, so it lags less behind ordinary movement and
 * softens what changes faster than `most` a second. Measured (KEV-562): half the jerk in her legs, about the same paw slip. */
export function keepUp(pace: number, most: number) {
  const ease = glide(pace);
  let from: number | null = null, last = 0, rate = 0;
  return (dt: number, to: number) => {
    if (from === null) from = last = to;
    if (dt > 0) rate += (THREE.MathUtils.clamp((to - last) / dt, -most, most) - rate) * (1 - Math.exp(-dt * 90));
    last = to;
    return from + ease(dt, to - from + (rate * 0.7) / pace);
  };
}

const wrap01 = (x: number) => ((x % 1) + 1) % 1;
const wrapHalf = (x: number) => {
  const w = wrap01(x + 0.5) - 0.5;
  return w;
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

type PerGait = Record<GaitName, number>;
type Turns = [number, number, number];
/** Taken from the videos of the real Zoë (KEV-562). Angles are added to how the model stands. */
export interface Manner {
  /** Strides per second, compared with the game dog. */
  cadence: PerGait;
  /** The longest a paw stays down for, as ground covered. */
  travel: PerGait;
  /** How far she lowers her neck when moving; her head tips back as much, so she still looks ahead. */
  reach: PerGait;
  /** Tail: turn at its root and along the rest of it together; calm, how much more when excited, and at a full run. */
  tail: { calm: [number, number]; happy: [number, number]; run: [number, number] };
  /** Wag: turns a second (radians), and how much of the game dog's width, standing and moving. */
  wag: { rate: number; still: number; moving: number };
  /** How far each paw lands from her middle: closer in than she stands, as dogs do. */
  track: { front: number; hind: number };
  /** Hind stride: the share of it that falls ahead of where the paw stands, and how far she rolls onto her toes
   *  pushing off (the game dog's is 0.35), from what point of the step on, and how much of that dog's crouch she keeps. */
  hind: { ahead: number; push: number; from: number; crouch: number };
  /** How far each hind paw stands from her middle. */
  stance: number;
  /** Play bow: how far her trunk tips, where her wrists go (ahead of standing, height), her paws' turn, and her neck's and head's. */
  bow: { pitch: number; ahead: number; height: number; paw: number; neck: number; head: number };
  /** Reaching to the floor to pick up: how far her trunk, chest, neck and head tip down. Her front legs bend to let her. */
  pick: { trunk: number; chest: number; neck: number; head: number };
  /** Asleep: where her body goes, and how far every joint turns from rest. */
  nap: { at: THREE.Vector3Tuple; turns: Record<string, Turns> };
}

/** A skeleton for the approved movement to drive: joints that only move and turn, unturned at rest. */
export interface Skeleton {
  root: THREE.Group;
  bones: THREE.Bone[];
  /** Where each joint rests, in model space. */
  at: Map<THREE.Bone, THREE.Vector3>;
  legs: ZoeRig['legs'];
  tail: THREE.Bone[];
  /** What each tail segment wags about: across its own direction. */
  wagAxis: THREE.Vector3[];
  body: THREE.Bone; spine: THREE.Bone; chest: THREE.Bone; neck: THREE.Bone | null; head: THREE.Bone;
  ears: THREE.Bone[];
  blades: Map<Leg, THREE.Bone>;
  pads: Map<Leg, THREE.Bone>;
  v2: boolean;
  /** Turn that makes her head face forward. */
  headYaw?: number;
  /** Paw pads: how far ahead of the wrist or hock, and how high. */
  pad?: { front: number; hind: number; height: number };
  /** Added to each tail joint, for a tail modelled at another angle than the one the movement was made on. */
  tailTurn?: number[];
  /** The same for each leg's joints, in the held poses (bow, stretch, nap). Walking and running work out their own. */
  legTurn?: { front: number[]; hind: number[] };
  /** Her own way of moving, where it differs from the game dog's. */
  manner?: Manner;
}

/** The walk, trot, canter, gallop, bow, nap and the rest (KEV-441, KEV-539), for any skeleton with her joints. */
export function createMotion({ root, bones, at, legs, tail, wagAxis, body, spine, chest, neck, head, ears, blades, pads, v2, headYaw = HEAD_STRAIGHT, pad: padAt = { front: 0.018, hind: 0.055, height: 0.03 }, tailTurn = [0, 0, 0], legTurn = { front: [0, 0, 0], hind: [0, 0, 0] }, manner }: Skeleton): ZoeRig['animate'] {
  // ---- procedural animation
  const rest = new Map(bones.map((b) => [b, b.position.clone()]));
  const hip = at.get(legs.hindL[0])!.clone().setZ(0); // the bow pivots about her hips
  let cycle = 0, wagPhase = 0, time = 0, strS = 0, bowS = 0, dipS = 0, petS = 0, wagS = 0.5, speedS = 0, stepS = 0;
  let gaitNow: GaitName = 'walk';
  const mix: Record<GaitName, number> = { walk: 1, trot: 0, canter: 0, gallop: 0 };
  const legPhase: Record<Leg, number> = { hindL: 0, frontL: 0.22, hindR: 0.5, frontR: 0.72 };
  const strideVar: Record<Leg, number> = { hindL: 1, frontL: 1, hindR: 1, frontR: 1 };
  const legWasStance: Record<Leg, boolean> = { hindL: true, frontL: true, hindR: true, frontR: true };
  const contacts = new Map(LEGS.map(leg => [leg, new Contact()]));
  const secondary = secondaryMotion(), soft = manner ? softTail(tail.length) : null;
  let bowV = 0;
  const ease = manner ? { dip: glide(12), pet: glide(9), stretch: glide(11), look: glide(11), carry: glide(12), side: glide(6) } : null;
  const target = new THREE.Vector3(), parentQ = new THREE.Quaternion(), rootQ = new THREE.Quaternion();
  let turnS = 0, leanS = 0, impulse = 0;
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
  const ik = { u: 0, l: 0 }, bendy: Partial<Record<Leg, ReturnType<typeof keepUp>>> = {};
  const tips = manner ? (Object.fromEntries(LEGS.map((leg) => [leg, keepUp(60, 12)])) as Record<Leg, ReturnType<typeof keepUp>>) : null; // wrists and hocks
  /** Upper and lower rotations that put the wrist/hock at (tx, ty), relative to the shoulder in the parent's frame. */
  function solve(leg: Leg, tx: number, ty: number, dt = 0) {
    const g = legGeo[leg];
    const maxD = g.a + g.b;
    const minD = Math.abs(g.a - g.b) + 0.01;
    // Soft-clamp near full extension so the elbow/knee eases out instead of snapping straight.
    const raw = Math.hypot(tx, ty);
    const kneeZone = maxD * (dt ? 0.88 : 0.94); // dt: she is moving. Standing, the limit must not change the pose she was modelled in.
    const zone = maxD * 0.992 - kneeZone;
    const soft = raw <= kneeZone ? raw : kneeZone + zone * Math.tanh((raw - kneeZone) / zone);
    let d = Math.min(maxD * 0.995, Math.max(minD, soft));
    if (dt) { // Near straight, a hair less length is a big change of angle: let the elbow or knee itself ease, so it never snaps open.
      const open = Math.acos(THREE.MathUtils.clamp((g.a * g.a + g.b * g.b - d * d) / (2 * g.a * g.b), -1, 1));
      d = Math.sqrt(g.a * g.a + g.b * g.b - 2 * g.a * g.b * Math.cos(Math.min(3, (bendy[leg] ??= keepUp(70, 14))(dt, open))));
    }
    const gam = Math.acos(Math.min(1, Math.max(-1, (g.a * g.a + d * d - g.b * g.b) / (2 * g.a * d))));
    const tu = Math.atan2(ty, tx) + g.bend * gam;
    const ex = g.a * Math.cos(tu), ey = g.a * Math.sin(tu);
    // Both links must aim at the same softened target.
    const scale = d / Math.max(raw, 1e-6);
    const tl = Math.atan2(ty * scale - ey, tx * scale - ex);
    const wrapPi = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
    ik.u = wrapPi(tu - g.au);
    ik.l = wrapPi(tl - tu - (g.al - g.au));
  }

  function animate(dt: number, s: Motion) {
    time += dt;
    // Moving only sets each leg's forward swing, so clear every joint first, or the nap's sideways turns would stay in her legs.
    if (manner) for (const b of bones) b.quaternion.identity();
    // Ease the inputs so state changes don't snap.
    const k = 1 - Math.exp(-dt * 8);
    if (manner) { // she drops into it with a little bounce
      for (let left = Math.min(dt, 0.1); left > 0; left -= 1 / 120) {
        const h = Math.min(left, 1 / 120);
        bowV += (((s.still ? 0 : s.bow) - bowS) * 170 - bowV * 17) * h;
        bowS = Math.max(0, bowS + bowV * h);
      }
    } else bowS += ((s.still ? 0 : s.bow) - bowS) * k;
    if (ease) dipS = ease.dip(dt, s.dip ?? 0); else dipS += ((s.dip ?? 0) - dipS) * (1 - Math.exp(-dt * 14));
    if (ease) petS = ease.pet(dt, s.still ? 0 : s.pet ?? 0); else petS += ((s.still ? 0 : s.pet ?? 0) - petS) * (1 - Math.exp(-dt * 5));
    wagS += ((s.still ? 0.2 : s.wag) - wagS) * (1 - Math.exp(-dt * 3));
    speedS += ((s.still ? 0 : s.speed) - speedS) * k;
    // Reduced motion: she is simply there, looking where she looks.
    const carryS = ease && !s.still ? ease.carry(dt, Number(s.carry)) : Number(s.carry), lookS = ease && !s.still ? ease.look(dt, s.look) : s.look;
    if (ease) strS = ease.stretch(dt, s.still ? 0 : s.stretch ?? 0); else strS += ((s.still ? 0 : s.stretch ?? 0) - strS) * k;
    // Turning on the spot: she steps round instead of spinning on her feet.
    const rawTurn = s.still ? 0 : s.turn ?? 0;
    turnS += (rawTurn - turnS) * k;
    leanS += ((s.still ? 0 : s.lean) - leanS) * k;
    stepS += ((s.still ? 0 : Math.min(1, Math.abs(rawTurn) / 2.5)) - stepS) * k;
    const v = Math.abs(speedS); // backing up, she steps the same way in reverse
    const hand = ease ? ease.side(dt, s.petSide ?? 0) : 0;
    // Hers is posed below, joint by joint, and every couple of seconds she pops up and drops again: come on, play!
    const beat = (time % 2.3) / 0.42, pop = beat < 1 ? Math.sin(Math.PI * beat) ** 2 : 0;
    const bowOld = manner ? 0 : bowS, bowNew = manner ? Math.min(1.03, bowS) * (1 - 0.32 * pop * smooth(0.9, 1, s.bow)) : 0;
    // Velocity already eases in the game. Its lead over our filtered value is
    // a frame-rate independent cue for launch (positive) and braking (negative).
    impulse += (THREE.MathUtils.clamp((s.speed - speedS) * 1.6, -1, 1) - impulse) * k;
    const accel = v2 && !s.still ? impulse * (1 - bowS) : 0;

    // Pick a gait by speed (with a little hysteresis) and cross-fade to it over ~0.3 s.
    // Walk below ~1 unit/s, trot to ~2.5, canter, then gallop (with a little hysteresis).
    const want: GaitName = v > (gaitNow === 'gallop' ? 3.5 : 3.8) ? 'gallop' : v > (gaitNow === 'canter' || gaitNow === 'gallop' ? 2.3 : 2.6) ? 'canter'
      : v > (gaitNow === 'walk' ? 1.15 : 0.9) ? 'trot' : 'walk';
    gaitNow = want;
    let tot = 0;
    for (const g of GAITS) tot += (mix[g] += ((g === want ? 1 : 0) - mix[g]) * (1 - Math.exp(-dt * 7)));
    for (const g of GAITS) mix[g] /= tot;
    const blend = (f: (g: GaitName) => number) => GAITS.reduce((sum, g) => sum + mix[g] * f(g), 0);
    // No two real strides are alike: let the cadence drift a few percent (slow, non-repeating).
    const drift = 1 + 0.03 * Math.sin(time * 0.71) + 0.02 * Math.sin(time * 1.93 + 1.3);
    const freq = blend((g) => GAIT[g].freq(v) * (manner?.cadence[g] ?? 1)) * drift;
    const duty = blend((g) => GAIT[g].duty);
    // Shorten the stance by stepping faster rather than clipping the paw's travel.
    // The straight standing legs have less reach than the crouched running legs.
    const travel = manner ? blend((g) => manner.travel[g]) : 0.32 * mix.walk + 0.36 * mix.trot + 0.39 * mix.canter + 0.4 * mix.gallop;
    const stepFreq = Math.max(freq, 1.6 * stepS, v * duty / travel);
    cycle = wrap01(cycle + dt * stepFreq);
    // Circularly blend target leg offsets so gait transitions take the shortest phase path instead
    // of snapping across 0/1, and smoothly pull each leg's phase toward the target.
    const phaseK = 1 - Math.exp(-dt * 9);
    for (const leg of LEGS) {
      let sx = 0, sy = 0;
      for (const g of GAITS) {
        const a = 2 * Math.PI * GAIT[g].offset[leg];
        sx += mix[g] * Math.cos(a);
        sy += mix[g] * Math.sin(a);
      }
      const targetOff = wrap01(Math.atan2(sy, sx) / (2 * Math.PI));
      legPhase[leg] = wrap01(legPhase[leg] + wrapHalf(targetOff - legPhase[leg]) * phaseK);
    }

    const actualV = s.still ? 0 : s.speed;
    const moving = Math.max(smooth(0.03, 0.45, v), stepS); // 0 standing .. 1 walking
    const lift = (0.042 * mix.walk + 0.056 * mix.trot + 0.08 * mix.canter + 0.105 * mix.gallop) * moving * (0.92 + 0.08 * drift);
    const run = mix.canter * 0.6 + mix.gallop;
    const gait = mix.walk + mix.trot; // the symmetric gaits: hips roll and the spine sways side to side
    const at2pi = (c: number) => Math.cos(2 * Math.PI * c);

    // Body. Walk and trot: inverted pendulum / spring-mass bounce twice per stride, plus subtle
    // lateral weight shift onto the supporting side. Canter: asymmetric 3-beat rock. Gallop:
    // gathered suspension (spine coils, body lifts) then extended drive (spine stretches).
    const pose = v2 ? trunkPose(blend, cycle, moving) : null;
    const bob = pose?.rise ?? moving * (
      mix.walk * 0.008 * at2pi(2 * (cycle - 0.07))
      + mix.trot * 0.018 * at2pi(2 * (cycle + 0.02))
      + mix.canter * (0.032 * Math.max(0, at2pi(cycle - 0.04)) - 0.01 * Math.max(0, -at2pi(cycle - 0.04)))
      + mix.gallop * (0.058 * Math.pow(Math.max(0, at2pi(cycle - 0.88)), 1.7) - 0.014 * Math.max(0, at2pi(cycle - 0.42)))
    );
    const reachDown = manner ? dipS * (1 - Math.min(1, bowNew)) : 0;
    const trunkDown = manner ? manner.bow.pitch * bowNew + manner.pick.trunk * reachDown : 0;
    const pitch = 0.12 * strS + 0.065 * accel + (pose?.pitch ?? moving * (
      mix.walk * 0.014 * at2pi(2 * (cycle - 0.18))
      + mix.trot * 0.016 * at2pi(2 * (cycle - 0.2))
      + mix.canter * (0.095 * at2pi(cycle - 0.14) + 0.02 * at2pi(2 * (cycle - 0.2)))
      + mix.gallop * (0.115 * at2pi(cycle - 0.12) + 0.025 * at2pi(2 * (cycle - 0.18)))
    )) - 0.3 * bowOld - trunkDown;
    // Travelling spine wave: lumbar (spine) leads thoracic (chest) by ~0.07 cycle during gallop/canter,
    // so the back visibly coils from hips to shoulders instead of hinging rigidly as one unit.
    const flexSpine = pose?.lumbar ?? moving * (mix.canter * 0.13 * at2pi(cycle - 0.88) + mix.gallop * 0.3 * at2pi(cycle - 0.92));
    const flexChest = pose?.thoracic ?? moving * (mix.canter * 0.11 * at2pi(cycle - 0.95) + mix.gallop * 0.26 * at2pi(cycle - 0.99));
    // Symmetric gaits: hip roll and counter-yawing trunk (pelvis yaws toward advancing hind,
    // shoulders counter-yaw toward advancing front), plus subtle lateral weight shift.
    const sway = moving * gait * (1 - 0.5 * stepS);
    const roll = sway * (0.042 * mix.walk + 0.034 * mix.trot) * Math.sin(2 * Math.PI * cycle);
    const yaw = sway * (0.055 * mix.walk + 0.045 * mix.trot) * Math.sin(2 * Math.PI * (cycle - 0.1));
    // Curve the spine into turns so she bends through her body instead of pivoting like a plank.
    const turnBend = THREE.MathUtils.clamp(turnS * 0.075 * (0.35 + 0.65 * moving), -0.26, 0.26);
    const latShift = sway * (0.012 * mix.walk + 0.007 * mix.trot) * Math.cos(2 * Math.PI * (cycle - 0.12));

    // Petted, the real Zoë leans her weight into the hand, and her rump sways with her tail.
    if (manner) body.rotation.set(leanS + petS * 0.075 * hand + roll, petS * 0.05 * Math.sin(wagPhase) + yaw, pitch + petS * 0.03);
    else body.rotation.set(leanS + petS * 0.06 + roll, petS * 0.12 * Math.sin(time * 9) + yaw, pitch + petS * 0.05);
    const turned = hip.clone().applyEuler(body.rotation);
    // Lower slightly on the move so straight standing legs have bend room for reach.
    const crouch = 0.024 * Math.abs(accel) + (manner?.hind.crouch ?? 1) * moving * (0.032 * mix.walk + 0.042 * mix.trot + 0.058 * mix.canter + 0.068 * mix.gallop);
    body.position.copy(hip).sub(turned)
      .setX(hip.x - turned.x + 0.05 * strS - 0.027 * accel)
      .setY(hip.y - turned.y + bob - 0.035 * bowOld - crouch)
      .setZ(hip.z - turned.z + latShift);
    spine.rotation.set(-0.45 * roll, -1.15 * yaw + 0.55 * turnBend, -0.58 * flexSpine);
    chest.rotation.set(-0.35 * roll, -0.95 * yaw + 0.45 * turnBend, -0.48 * flexChest - (manner?.pick.chest ?? 0) * reachDown);

    // Legs. Standing (and bowing) they hold a pose; moving, each wrist/hock follows a path in her
    // own frame (back along the ground in stance, up and forward in swing) and IK bends the leg to
    // it, so a paw on the ground stays where it landed.
    for (const [leg, blade] of blades) {
      // The scapula glides forward before strike, then slides back under load.
      const phase = wrap01(cycle - legPhase[leg]);
      const sweep = moving * at2pi(phase + 0.055);
      blade.position.copy(rest.get(blade)!);
      blade.position.x += sweep * (0.022 + 0.027 * run);
      blade.position.y -= 0.012 * moving * at2pi(phase - duty / 2);
    }
    root.updateMatrixWorld(true);
    if (v2) root.getWorldQuaternion(rootQ);
    const ik0 = smooth(0, 0.35, moving);
    for (const leg of LEGS) {
      const [u, l, f] = legs[leg];
      const front = leg.startsWith('front');
      const left = leg.endsWith('L');
      const g = legGeo[leg];
      const c = wrap01(cycle - legPhase[leg]);
      const legDuty = Math.min(0.75, Math.max(0.22, duty + (front ? 0.02 : -0.02) * gait));
      // Each leg's stance reach uses its own duty so the planted paw sweeps back at exact ground speed.
      const sideSpeed = v2 ? (left ? -1 : 1) * turnS * 0.085 : 0;
      const stride = Math.min(0.44 / legDuty, (actualV + sideSpeed) / stepFreq);
      const reach = stride * legDuty;
      // Centre the sweep under the load-bearing joint. The resting hock sits well behind the hip.
      const landing = reach * (front ? 0.51 + 0.03 * run : manner?.hind.ahead ?? 0.68 - 0.04 * run)
        - accel * (front ? 0.035 : 0.018) * moving;
      const inStance = c < legDuty;
      // Subtle per-stride organic variation picked at each swing onset.
      if (legWasStance[leg] && !inStance) {
        strideVar[leg] = 0.94 + 0.12 * (0.5 + 0.5 * Math.sin(time * 3.7 + (front ? 1.1 : 2.7) + (left ? 0 : 1.9)));
      }
      legWasStance[leg] = inStance;
      let x: number, y: number, tilt: number, splay = 0;
      if (inStance) {
        const p = c / legDuty;
        // Stance: paw stays planted on the ground while body moves forward.
        x = landing - reach * p;
        y = 0;
        if (front) {
          // Heel-strike absorbs impact (slight upward dorsiflexion), then flat, then rolls over toe-off.
          const strike = 0.22 * (1 - smooth(0, 0.22, p));
          const push = -0.62 * smooth(0.68, 1, p);
          tilt = (strike + push) * moving;
        } else {
          // Hind hock/paw extends into strong push-off at the end of stance.
          const push = -(manner?.hind.push ?? 0.35) * smooth(manner?.hind.from ?? 0.65, 1, p) * (0.6 + 0.5 * run);
          tilt = push * moving;
        }
      } else {
        // Swing: fast fold right after toe-off, high-clearance arc, front paw reaches past landing
        // spot then retracts slightly ("pawing" / ground-speed matching) before touchdown.
        const p = (c - legDuty) / (1 - legDuty);
        // Match backward ground velocity at both ends, with a brief follow-through
        // after push-off and a longer reach ahead of contact for the front paws.
        const q = 1 - p;
        const follow = p * q ** 6 - q * p ** (front ? 4 : 6);
        x = landing - reach * (1 - smooth(0, 1, p)) - stride * (1 - legDuty) * follow;
        // A skewed bell gives early clearance without a vertical pop at toe-off.
        const arc = 16 * p * p * q * q;
        y = lift * strideVar[leg] * arc * (1 + (front ? 0.65 : 0.35) * (q - p));
        if (front) {
          // Carpus (wrist) starts from toe-off (-0.62), folds deeper during lift, then opens to +0.22 before strike.
          const carryOff = -0.62 * (1 - smooth(0, 0.25, p));
          const fold = Math.sin(Math.PI * smooth(0, 0.78, p)) * (0.65 + 0.35 * run);
          const prep = 0.22 * smooth(0.74, 1, p);
          tilt = (carryOff - 0.95 * fold + prep) * moving;
        } else {
          y *= 0.82 + 0.16 * run;
          // Hind paw continues smoothly out of push-off, folds forward mid-swing, then levels for strike.
          const carryOff = -(manner?.hind.push ?? 0.35) * (0.6 + 0.5 * run) * (1 - smooth(0, manner ? 0.4 : 0.22, p));
          const fold = Math.sin(Math.PI * smooth(0, 0.91, p)) * (0.7 + 0.3 * run);
          tilt = (carryOff + 0.52 * fold) * moving;
        }
        // Subtle outward abduction in swing so legs clear the ribcage/each other naturally,
        // and slight lateral step when turning on the spot.
        if (v2) y = pawLift(blend, front, p) * moving * strideVar[leg];
        if (manner) y *= 1 - 0.65 * dipS; // nose down, a front leg is already folded: small steps
        const swingArc = arc;
        splay = (left ? 1 : -1) * (0.055 * swingArc * moving) + (front ? 1 : -1) * THREE.MathUtils.clamp(turnS * 0.04, -0.14, 0.14) * swingArc * stepS;
      }
      if (tips) tilt = tips[leg](dt, tilt);
      // The target in her root frame, then into the shoulder/hip's parent frame.
      const parentPitch = body.rotation.z + (front ? spine.rotation.z + chest.rotation.z : 0);
      u.getWorldPosition(tmp);
      root.worldToLocal(tmp);
      // Track the pad, not the wrist: rotating the foot around its joint otherwise
      // drags the planted paw backwards during push-off. Pad centres match zoe.ts.
      const padX = front ? padAt.front : padAt.hind;
      const padY = padAt.height - g.foot.y;
      const cos = Math.cos(tilt), sin = Math.sin(tilt);
      const tx = g.foot.x + x + padX * (1 - cos) + padY * sin - tmp.x;
      const ty = g.foot.y + y + padY * (1 - cos) - padX * sin - tmp.y;
      const cs = Math.cos(-parentPitch), sn = Math.sin(-parentPitch);
      if (v2) {
        const pad = at.get(pads.get(leg)!)!;
        const swing = inStance ? 0 : (c - legDuty) / (1 - legDuty);
        const turnReach = THREE.MathUtils.clamp(-turnS * pad.x * legDuty / (2 * stepFreq), -0.08, 0.08);
        const middle = (at.get(legs[front ? 'frontL' : 'hindL'][0])!.z + at.get(legs[front ? 'frontR' : 'hindR'][0])!.z) / 2;
        const padZ = manner ? middle + (left ? -1 : 1) * (front ? manner.track.front : manner.track.hind) : pad.z;
        target.set(pad.x + x, padAt.height + y, padZ + turnReach * (inStance ? 1 - 2 * c / legDuty : 2 * smooth(0, 1, swing) - 1));
        contacts.get(leg)!.place(root, target, inStance, swing, moving * (1 - bowS) * (1 - (s.sleep ?? 0)), s.treadmill ? actualV * dt : 0, manner ? dt : 0);
        // Undo the rotated wrist-to-pad vector, then solve in the actual parent
        // frame. Roll and yaw matter here, particularly on tight turns.
        target.x -= padX * cos - padY * sin;
        target.y -= padX * sin + padY * cos;
        target.z -= pad.z - at.get(f)!.z; // the paw may sit to one side of the wrist or hock
        u.parent!.getWorldQuaternion(parentQ).invert().multiply(rootQ);
        target.sub(tmp).applyQuaternion(parentQ);
        const dz = at.get(f)!.z - at.get(u)!.z;
        const side = Math.atan2(-target.z, -target.y) - Math.atan2(-dz, Math.max(0.01, -target.y));
        splay = THREE.MathUtils.clamp(side, -0.55, 0.55) + splay * 0.45;
        solve(leg, target.x, target.y * Math.cos(splay) + target.z * Math.sin(splay), manner ? dt : 0);
      } else solve(leg, tx * cs - ty * sn, tx * sn + ty * cs);
      const fz = tilt - parentPitch - ik.u - ik.l; // paw keeps its own angle to the ground
      // Standing pose (bow) when still.
      const su = front ? bowOld * 1.05 : bowOld * 0.3 + trunkDown - 0.75 * strS, sl = front ? bowOld * 0.25 : 0.35 * strS, sf = front ? bowOld * 0.2 : 0.45 * strS;
      const [tu, tl, tf] = front ? legTurn.front.map((a) => a * bowOld) : legTurn.hind.map((a) => a * strS);
      u.rotation.z = su + tu + (ik.u - su - tu) * ik0;
      // Standing, her hind legs come in from how she was modelled.
      const hipAt = at.get(u)!, padRest = at.get(pads.get(leg) ?? f)!;
      const stand = manner && !front ? (left ? -1 : 1) * Math.atan((Math.abs(padRest.z - (at.get(legs.hindL[0])!.z + at.get(legs.hindR[0])!.z) / 2) - manner.stance) / (hipAt.y - padRest.y)) : 0;
      u.rotation.x = stand + (splay - stand) * ik0;
      l.rotation.z = sl + tl + (ik.l - sl - tl) * ik0;
      f.rotation.z = sf + tf + (fz - sf - tf) * ik0;
      const pad = pads.get(leg);
      let paw = 0;
      if (manner && front && bowNew + reachDown > 0) {
        // Bowing: her wrists slide forward along the floor and her elbows go down to it. Reaching down: they stay put and her elbows bend.
        const b = bowNew, wx = g.foot.x + manner.bow.ahead * b - tmp.x, wy = g.foot.y + (manner.bow.height - g.foot.y) * b + 0.025 * Math.sin(Math.PI * Math.min(1, b)) - tmp.y;
        paw = manner.bow.paw * b;
        solve(leg, wx * cs - wy * sn, wx * sn + wy * cs);
        u.rotation.z += ik.u * (1 - ik0);
        l.rotation.z += ik.l * (1 - ik0);
        f.rotation.z += (paw - parentPitch - ik.u - ik.l) * (1 - ik0);
      }
      if (pad) pad.rotation.z = -tilt * (inStance ? 0.8 : 0.8 - 0.55 * Math.sin(Math.PI * (c - legDuty) / (1 - legDuty))) * ik0 - paw * (1 - ik0);
    }

    // Head: counter the bob, look around, up when carrying or bowing, down to pick up. Walking,
    // she nods as each front paw takes her weight (less at a trot), extends forward/lowers
    // slightly at a gallop, and holds her gaze steady against the trunk's side-to-side snake.
    const headPitchRun = -0.1 * run * moving; // nose stretches forward when running hard
    const nod = s.still ? 0 : -0.72 * (pitch + 0.3 * bowOld + (manner?.bow.pitch ?? 0) * bowNew) + 0.55 * flexChest * run + headPitchRun
      - moving * (0.065 * mix.walk * at2pi(2 * (cycle - 0.28)) + 0.028 * mix.trot * at2pi(2 * (cycle - 0.08))
        + 0.045 * run * at2pi(cycle - 0.3));
    const lookTarget = THREE.MathUtils.clamp(lookS + turnBend * 0.7, -0.75, 0.75);
    head.rotation.set(
      petS * (0.32 + 0.06 * Math.sin(time * 2.2)) + 0.55 * roll - 0.25 * leanS,
      headYaw + lookTarget + petS * 0.25 + (s.still ? 0 : 0.75 * yaw),
      nod + 0.22 * carryS + bowOld * 0.45 - (manner ? 0 : dipS * 0.75) + petS * 0.18,
    );

    if (manner) {
      // She presses her cheek into the hand and rubs along it, chin up.
      head.rotation.x += petS * (0.3 * hand + 0.05 * Math.sin(time * 2.1) - 0.32 - 0.06 * Math.sin(time * 2.2));
      head.rotation.y -= petS * (0.25 + 0.2 * hand + 0.05 * Math.sin(time * 1.6 + 1));
      head.rotation.z += petS * (0.04 + 0.05 * Math.sin(time * 2.7));
    }

    // Tail: a wave travelling from root to tip, the tip whipping widest. Happier = higher,
    // faster and wider, with the tip curling up: the sass.
    // Galloping, the tail streams out behind as a counterbalance, pumping opposite the spine flex.
    const w = wagS;
    const wagFreq = manner ? manner.wag.rate * (0.6 + 0.8 * w) : 9 + 9 * w;
    // Advance the wag by its current speed; time * freq would jump whenever the speed changes.
    wagPhase += dt * wagFreq;
    const amp = s.still ? 0 : (0.18 + 0.32 * w) * (1 - 0.65 * run) * (manner ? manner.wag.still + (manner.wag.moving - manner.wag.still) * moving : 1);
    const tailPump = moving * (0.28 * flexSpine + 0.05 * mix.trot * at2pi(2 * (cycle - 0.15)));
    const runTail = v2 ? run : 0;
    const tl = [
      -(0.15 + 0.75 * w) * (1 - run) - 1.0 * runTail + tailPump,
      -0.3 * w * (1 - run) - 0.55 * runTail + 0.18 * tailPump,
      -0.45 * w * (1 - run) - 0.3 * runTail + 0.12 * tailPump,
    ];
    const spread = [0.55, 0.9, 1.25];
    if (manner && soft) {
      const n = tail.length, m = manner.tail, sway = 0.8 + 0.2 * Math.sin(time * 0.83) * Math.sin(time * 0.37 + 1); // no two swings alike
      const rump = body.position.y - 0.3 * Math.sin(body.rotation.z), carried = [0, 1].map((e) => m.calm[e] + m.happy[e] * w + m.run[e] * run * moving);
      const turns = soft(dt, (u) => 2.7 / n * amp * sway * Math.sin(wagPhase - 1.7 * u), rump, body.rotation.y, turnS * 0.5 * moving, s.still ? 0 : 1);
      tail.forEach((b, i) => {
        const [y, z] = turns[i];
        b.quaternion.setFromAxisAngle(Z, (i ? carried[1] / (n - 1) : carried[0]) + z).multiply(q.setFromAxisAngle(wagAxis[i], y));
      });
    } else tail.forEach((b, i) => {
      // Turn counterbalance: tail trails slightly to the outside of a turn.
      const trail = -turnBend * (0.35 + 0.25 * i) * moving;
      q.setFromAxisAngle(wagAxis[i], amp * spread[i] * Math.sin(wagPhase - i * 0.95) + trail);
      qz.setFromAxisAngle(Z, tl[i] + tailTurn[i]);
      b.quaternion.copy(qz).multiply(q);
    });
    if (neck) secondary(dt, neck, head, ears, manner ? [] : tail, moving, run * moving, turnS, accel, bob, pitch, flexSpine, s.still ? 0 : 1 - (s.sleep ?? 0));
    if (manner && neck) {
      const low = blend((g) => manner.reach[g]) * moving * (1 - 0.6 * carryS);
      neck.rotation.z += manner.bow.neck * bowNew - low - manner.pick.neck * reachDown;
      head.rotation.z += low * 0.85 + manner.bow.head * bowNew - manner.pick.head * reachDown;
      head.rotation.x += 0.13 * bowNew * Math.sin(time * 2.7); // and cocks her head
    }
    // Keep bones that only rotate at their bind positions.
    for (const b of bones) if (b !== body && !b.name.endsWith('Blade')) b.position.copy(rest.get(b)!);

    // Asleep: every joint eases to the nap pose. She doesn't breathe (Kevan, KEV-562).
    const sl = s.sleep ?? 0;
    if (sl > 0) {
      const e = sl * sl * (3 - 2 * sl);
      const to = (b: THREE.Bone, x: number, y: number, z: number) => b.quaternion.slerp(qn.setFromEuler(eu.set(x, y, z)), e);
      if (manner) {
        body.position.lerp(tmp.set(...manner.nap.at), e);
        for (const b of bones) to(b, ...(manner.nap.turns[b.name] ?? [0, 0, 0]));
        // Her body comes down only as fast as her legs fold, or her paws would go through the floor.
        let low = 0;
        for (const leg of LEGS) for (const b of [legs[leg][1], legs[leg][2], pads.get(leg)!]) {
          b.updateWorldMatrix(true, false);
          low = Math.min(low, root.worldToLocal(tmp.setFromMatrixPosition(b.matrixWorld)).y - (b === legs[leg][1] ? 0.005 : 0.02));
        }
        body.position.y -= low;
        return;
      }
      to(body, NAP.roll, 0, 0);
      body.position.lerp(tmp.set(0, NAP.lift, 0), e);
      to(spine, NAP.spine[0], NAP.spine[1], NAP.spine[2]);
      to(chest, NAP.chest[0], NAP.chest[1], NAP.chest[2]);
      to(head, NAP.head[0], NAP.head[1] + headYaw, NAP.head[2]);
      for (const leg of LEGS) {
        const p = leg.startsWith('front') ? NAP.front : NAP.hind, turn = leg.startsWith('front') ? legTurn.front : legTurn.hind;
        const k2 = leg.endsWith('R') ? 1.08 : 0.94; // a little asymmetry reads as relaxed
        legs[leg].forEach((b, i) => to(b, 0, 0, p[i] * k2 + turn[i]));
      }
      tail.forEach((b, i) => to(b, NAP.tail[i][0], NAP.tail[i][1], NAP.tail[i][2] + tailTurn[i]));
      tail[0].position.addScaledVector(tmp.set(NAP.tailAt[0], NAP.tailAt[1], NAP.tailAt[2]), e);
    }
  }

  return animate;
}

export function createZoeRig(fillTemplate: THREE.MeshToonMaterial, inkTemplate: THREE.MeshBasicMaterial, outline = 0.012, asleep = false, version: 'v1' | 'v2' = 'v1'): ZoeRig {
  const v2 = version === 'v2';
  const kind = zoe(outline, asleep, v2);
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
  const neck = v2 ? bone('neck', new THREE.Vector3(0.215, 0.465, 0), chest) : null;
  const head = bone('head', new THREE.Vector3(...pivots.head), neck ?? chest);
  const ears = v2 ? ['earL', 'earR'].map(name => bone(name, new THREE.Vector3(...pivots[name]), head)) : [];
  const blades = new Map<Leg, THREE.Bone>();
  const pads = new Map<Leg, THREE.Bone>();

  const legs = {} as ZoeRig['legs'];
  for (const leg of LEGS) {
    const [y1, y2] = JOINT_Y[leg.startsWith('front') ? 'front' : 'hind'];
    const vs = vertsOf(leg);
    const top = new THREE.Vector3(...pivots[leg]);
    const near = (y: number) => {
      const c = centroid(vs.filter((v) => Math.abs(v.y - y) < 0.015), new THREE.Vector3(top.x, y, top.z));
      return c.setY(y);
    };
    const front = leg.startsWith('front');
    if (v2 && front) blades.set(leg, bone(leg + 'Blade', top.clone().add(new THREE.Vector3(-0.05, 0.09, 0)), chest));
    const upper = bone(leg, top, blades.get(leg) ?? (front ? chest : body));
    const lower = bone(leg + '2', near(y1), upper);
    const foot = bone(leg + '3', near(y2), lower);
    legs[leg] = [upper, lower, foot];
    if (v2) {
      const pad = at.get(foot)!.clone().setY(0.035);
      pad.x += front ? 0.018 : 0.055;
      pads.set(leg, bone(leg + 'Pad', pad, foot));
    }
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
      const wn = neck ? wc * smooth(0.455, 0.58, v.y) * smooth(0.12, 0.28, v.x) : 0;
      return [[I('body'), 1 - ws], [I('spine'), ws - wc], [I('chest'), wc - wn], [I('neck'), wn]];
    }
    if (group === 'head' || group.startsWith('ear')) return [[I(group), 1]];
    if (group === 'tail') {
      const u = along(v);
      const w1 = smooth(1 / 3 - TAIL_BLEND, 1 / 3 + TAIL_BLEND, u);
      const w2 = smooth(2 / 3 - TAIL_BLEND, 2 / 3 + TAIL_BLEND, u);
      return [[I('tail'), 1 - w1], [I('tail2'), w1 - w2], [I('tail3'), w2]];
    }
    const [y1, y2] = JOINT_Y[group.startsWith('front') ? 'front' : 'hind'];
    const lw = smooth(y1 + LEG_BLEND, y1 - LEG_BLEND, v.y);
    const fw = Math.min(lw, smooth(y2 + LEG_BLEND, y2 - LEG_BLEND, v.y));
    const pad = v2 ? fw * smooth(0.072, 0.042, v.y) : 0;
    return [[I(group), 1 - lw], [I(group + '2'), lw - fw], [I(group + '3'), fw - pad], [I(group + 'Pad'), pad]];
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

  const animate = createMotion({ root, bones, at, wagAxis, legs, tail, v2, ears, blades, pads, neck, body, spine, chest, head });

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
