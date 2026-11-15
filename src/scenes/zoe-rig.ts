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
const HEAD_STRAIGHT = (25 * Math.PI) / 180;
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
  /** Being petted, 0..1: leans in, tilts her head, wiggles her rear. */
  pet?: number;
  /** Head down to pick up or drop, 0..1. */
  dip?: number;
  /** Reduced motion: hold a calm standing pose. */
  still: boolean;
}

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
  let phase = 0, wagPhase = 0, time = 0, bowS = 0, dipS = 0, petS = 0, wagS = 0.5, speedS = 0;
  const q = new THREE.Quaternion(), qz = new THREE.Quaternion(), Z = new THREE.Vector3(0, 0, 1);

  // Phase offset of each leg in the trot (diagonal pairs) and the gallop (a rotary gallop:
  // front pair close together, hind pair close together, half a stride apart).
  const TROT: Record<Leg, number> = { frontR: 0, hindL: 0, frontL: Math.PI, hindR: Math.PI };
  const GALLOP: Record<Leg, number> = { frontL: 0, frontR: 0.55, hindR: Math.PI, hindL: Math.PI + 0.55 };

  function animate(dt: number, s: Motion) {
    time += dt;
    // Ease the inputs so state changes don't snap.
    const k = 1 - Math.exp(-dt * 8);
    bowS += ((s.still ? 0 : s.bow) - bowS) * k;
    dipS += ((s.dip ?? 0) - dipS) * (1 - Math.exp(-dt * 14));
    petS += ((s.still ? 0 : s.pet ?? 0) - petS) * (1 - Math.exp(-dt * 5));
    wagS += ((s.still ? 0.2 : s.wag) - wagS) * (1 - Math.exp(-dt * 3));
    speedS += ((s.still ? 0 : s.speed) - speedS) * k;
    const gait = Math.min(1, speedS / 2.2); // 0 standing .. 1 full trot
    const run = smooth(2.6, 3.8, speedS); // 0 trot .. 1 gallop
    // Stride rate rises with speed, then levels off: a galloping dog lengthens its stride.
    phase += dt * (3 + Math.min(speedS, 3) * 3.4 + Math.max(0, speedS - 3) * 0.8);

    // Body: the trot bobs twice a stride; the gallop rocks once a stride, nose down as the
    // front feet land, with a moment of flight. Lean into turns, bow about the hips.
    const bob = gait * ((1 - run) * 0.018 * Math.abs(Math.sin(phase)) + run * 0.05 * Math.max(0, Math.sin(phase + 0.6)));
    const pitch = gait * ((1 - run) * 0.035 * Math.sin(phase * 2) + run * 0.09 * Math.sin(phase - 0.4)) - 0.3 * bowS;
    // Petted: the whole rear wiggles side to side and she leans into your hand.
    body.rotation.set((s.still ? 0 : s.lean) + petS * 0.06, petS * 0.12 * Math.sin(time * 9), pitch + petS * 0.05);
    const turned = hip.clone().applyEuler(body.rotation);
    body.position.copy(hip).sub(turned).setY(hip.y - turned.y + bob - 0.035 * bowS);

    // Legs. Each joint folds while its foot swings forward. Trot ranges follow published trot
    // kinematics of healthy dogs (swing-phase flexion): elbow about 55°, carpus the most (the
    // front paw flips up behind the wrist), hip about 30°, stifle and hock about 40°. Elbow and
    // hock fold the foot forward; carpus and stifle fold it back. The gallop reaches further.
    for (const leg of LEGS) {
      const [u, l, f] = legs[leg];
      const front = leg.startsWith('front');
      const ph = phase + TROT[leg] * (1 - run) + GALLOP[leg] * run;
      const reach = 1 + 0.6 * run;
      const swing = gait * reach * Math.sin(ph);
      const lift = gait * (1 + 0.2 * run) * Math.pow(Math.max(0, Math.cos(ph)), 0.8); // 0 in stance, 1 mid-swing
      const give = gait * 0.08 * Math.max(0, -Math.cos(ph)); // a little flex taking the weight
      if (front) {
        u.rotation.z = 0.4 * swing + bowS * 1.05;
        l.rotation.z = 0.95 * lift + give + bowS * 0.25;
        f.rotation.z = -1.5 * lift - give + bowS * 0.2;
      } else {
        u.rotation.z = 0.3 * swing + bowS * 0.3; // stay upright while the body tips forward
        l.rotation.z = -0.75 * lift - give;
        f.rotation.z = 0.7 * lift + give;
      }
    }

    // Head: counter the bob, look around, up when carrying or bowing, down to pick up.
    const nod = s.still ? 0 : gait * ((1 - run) * -0.06 * Math.sin(phase * 2) - run * 0.08 * Math.sin(phase - 0.4)) + (1 - gait) * 0.025 * Math.sin(time * 1.7);
    head.rotation.set(petS * (0.32 + 0.06 * Math.sin(time * 2.2)), HEAD_STRAIGHT + THREE.MathUtils.clamp(s.look, -0.7, 0.7) + petS * 0.25,
      nod + (s.carry ? 0.22 : 0) + bowS * 0.45 - dipS * 0.75 + petS * 0.18);

    // Tail: a wave travelling from root to tip, the tip whipping widest. Happier = higher,
    // faster and wider, with the tip curling up: the sass.
    // Galloping, the tail streams out behind and the wag calms.
    const w = wagS;
    const freq = 9 + 9 * w;
    // Advance the wag by its current speed; time * freq would jump whenever the speed changes.
    wagPhase += dt * freq;
    const amp = s.still ? 0 : (0.18 + 0.32 * w) * (1 - 0.6 * run);
    const lift = [-(0.15 + 0.75 * w) * (1 - run) - 0.55 * run, -0.3 * w * (1 - run), -0.45 * w * (1 - run) + 0.1 * run];
    const spread = [0.55, 0.9, 1.25];
    tail.forEach((b, i) => {
      q.setFromAxisAngle(wagAxis[i], amp * spread[i] * Math.sin(wagPhase - i * 0.95));
      qz.setFromAxisAngle(Z, lift[i]);
      b.quaternion.copy(qz).multiply(q);
    });
    // Keep bones that only rotate at their bind positions.
    for (const b of bones) if (b !== body) b.position.copy(rest.get(b)!);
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
