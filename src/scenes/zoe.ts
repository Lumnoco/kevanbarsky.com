// Zoë (easter egg, KEV-424): Kevan's blue merle Australian Shepherd, in the pile's toy style
// (toon fill + ink shell per piece). Square like the other objects but soft: well-rounded boxes,
// with fur as short tapered tufts. Body merle is painted on as thin flat plates; face markings
// are decals projected onto the head so they follow its curves.
// Markings follow Kevan's photos: dark merle head with a white blaze running from between the
// eyes over the crown, white muzzle, copper brows (a dark stripe across the right one) and
// cheeks, brown eyes, dark drop ears, big white ruff and front legs, copper hind legs and
// breeches, white feet, full grey plume of a tail.
// Body runs along x (nose at +x), head turned toward the viewer (+z); paws rest on y = 0.
// Review with ?gallery=zoe on the landing page, or /dev/zoe/ (and ?view=face).
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { DecalGeometry } from 'three/addons/geometries/DecalGeometry.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { type ColliderDef, type Kind, type Part } from './pile-parts';

type V = [number, number, number];
type Face = '+z' | '-z' | '+y';
interface Piece { geo: THREE.BufferGeometry; local: THREE.Matrix4; world: THREE.Matrix4; size: V }

const SILVER = 0xaeb6c2; // blue merle base: blue-grey
const SLATE = 0x6a7381; // grey marbling
const MERLE = 0x2b2c34; // black patches
const HEAD = 0x454a55; // the darker merle of her head and ears
const WHITE = 0xf4f3ef;
const COPPER = 0xc8743a;
const NOSE = 0x1b1c21;
const EYE = 0x5a321c; // brown
const PLATE = 0.006; // painted-on marking thickness
const DROP = 0.08; // how much shorter her legs are than a plain toy dog's

const deg = (d: number) => (d * Math.PI) / 180;

/** Small seeded RNG so the merle pattern is the same on every load. */
function rng(seed: number) {
  return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
}

/** Narrows a box toward its +x end (height by ky, depth by kz), keeping smooth normals. */
function wedge(g: THREE.BufferGeometry, [ky, kz]: [number, number]) {
  if (ky === 1 && kz === 1) return g;
  g.deleteAttribute('normal');
  g.deleteAttribute('uv');
  const m = mergeVertices(g);
  m.computeBoundingBox();
  const { min, max } = m.boundingBox!;
  const pos = m.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const f = (pos.getX(i) - min.x) / (max.x - min.x);
    pos.setY(i, pos.getY(i) * (1 + (ky - 1) * f));
    pos.setZ(i, pos.getZ(i) * (1 + (kz - 1) * f));
  }
  m.computeVertexNormals();
  return m;
}

export function zoe(t: number): Kind {
  const parts: Part[] = [];
  const colliders: ColliderDef[] = [];
  let frame = new THREE.Matrix4();
  const at = (p: V, rot: V = [0, 0, 0]) =>
    new THREE.Matrix4().compose(
      new THREE.Vector3(...p),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(deg(rot[0]), deg(rot[1]), deg(rot[2]))),
      new THREE.Vector3(1, 1, 1),
    );

  /** A rounded box of size s, placed by local matrix m inside the current frame. */
  function piece(s: V, m: THREE.Matrix4, color: number, round = 0.03, outline = true, taper: [number, number] = [1, 1]): Piece {
    const r = Math.min(round, Math.min(...s) / 2 - 0.001);
    const world = frame.clone().multiply(m);
    const geo = wedge(new RoundedBoxGeometry(s[0], s[1], s[2], 3, r), taper);
    parts.push({
      geo,
      shell: outline ? wedge(new RoundedBoxGeometry(s[0] + 2 * t, s[1] + 2 * t, s[2] + 2 * t, 3, r + t), taper) : null,
      matrix: world,
      color,
    });
    return { geo, local: m, world, size: s };
  }
  const box = (s: V, p: V, color: number, round = 0.03, taper: [number, number] = [1, 1], outline = true, rot: V = [0, 0, 0]) =>
    piece(s, at(p, rot), color, round, outline, taper);

  /** A square limb or neck from a to b; w across the body (x-ish), d through it (z). */
  function seg(a: V, b: V, w: number, d: number, color: number, round = 0.03) {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
    const m = new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(0.5), q, new THREE.Vector3(1, 1, 1));
    return piece([w, A.distanceTo(B), d], m, color, round);
  }

  /**
   * A smooth neck-like sweep from a to b with a soft-square cross-section whose size eases from
   * (wb, db) at a to (wt, dt) at b along (1-u)^p: it narrows fast near a and then runs slim,
   * so where a is buried in the body the surface curves *in* (concave) to meet it.
   */
  function loft(a: V, b: V, wb: number, wt: number, db: number, dt: number, color: number, p = 2.6): Piece {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    const ax = B.clone().sub(A), len = ax.length();
    ax.normalize();
    const side = new THREE.Vector3(-ax.y, ax.x, 0).normalize(), Z = new THREE.Vector3(0, 0, 1);
    const RING = 28, ROWS = 14;
    const make = (grow: number) => {
      const pos: number[] = [], idx: number[] = [];
      for (let r = 0; r <= ROWS; r++) {
        const u = r / ROWS, k = Math.pow(1 - u, p);
        const w = wt + (wb - wt) * k + 2 * grow, d = dt + (db - dt) * k + 2 * grow;
        const c = A.clone().addScaledVector(ax, len * u);
        for (let i = 0; i < RING; i++) {
          const th = (i / RING) * Math.PI * 2, cs = Math.cos(th), sn = Math.sin(th);
          const e = (v: number) => Math.sign(v) * Math.pow(Math.abs(v), 0.5); // superellipse, n = 4
          const q = c.clone().addScaledVector(side, (e(cs) * w) / 2).addScaledVector(Z, (e(sn) * d) / 2);
          pos.push(q.x, q.y, q.z);
        }
      }
      for (let r = 0; r < ROWS; r++) {
        for (let i = 0; i < RING; i++) {
          const a0 = r * RING + i, a1 = r * RING + ((i + 1) % RING), b0 = a0 + RING, b1 = a1 + RING;
          idx.push(a0, a1, b0, a1, b1, b0);
        }
      }
      // Caps (both ends end up buried in the body and head, but keep it closed).
      for (const [r, flip] of [[0, true], [ROWS, false]] as const) {
        const ci = pos.length / 3;
        const c = A.clone().addScaledVector(ax, (len * r) / ROWS);
        pos.push(c.x, c.y, c.z);
        for (let i = 0; i < RING; i++) {
          const v0 = r * RING + i, v1 = r * RING + ((i + 1) % RING);
          if (flip) idx.push(ci, v1, v0);
          else idx.push(ci, v0, v1);
        }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      g.setIndex(idx);
      g.computeVertexNormals();
      return g;
    };
    const geo = make(0);
    parts.push({ geo, shell: make(t), matrix: frame.clone(), color });
    return { geo, local: new THREE.Matrix4(), world: frame.clone(), size: [len, wb, db] };
  }

  /**
   * A fur tuft: a soft rounded lump of fur growing from p, barely narrowing (pointed tufts read
   * as spines). a is its direction in the side view (degrees, 0 = toward the nose, -90 = down),
   * yaw splays it out to the side.
   */
  function tuft(p: V, a: number, len: number, w: number, color: number, yaw = 0, d = w * 0.85) {
    const m = at(p, [0, yaw, a]).multiply(new THREE.Matrix4().makeTranslation(len * 0.35, 0, 0));
    return piece([len, w, d], m, color, Math.min(len, w, d) * 0.48, true, [0.8, 0.85]);
  }

  /**
   * A marking projected onto a piece along dir (from outside), w x h across, lifted just off
   * the surface so it follows the curves. `lift` stacks markings (eye, then pupil, then glint).
   */
  function decal(target: Piece, p: V, dir: V, w: number, h: number, color: number, lift = 0.0015, roll = 0, depth = 0.1) {
    const mesh = new THREE.Mesh(target.geo);
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(target.local);
    mesh.matrixWorld.copy(target.local);
    const q = new THREE.Quaternion()
      .setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...dir).normalize())
      .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), deg(roll)));
    const geo = new DecalGeometry(mesh, new THREE.Vector3(...p), new THREE.Euler().setFromQuaternion(q), new THREE.Vector3(w, h, depth));
    const pos = geo.attributes.position, nrm = geo.attributes.normal;
    for (let i = 0; i < pos.count; i++) {
      pos.setXYZ(i, pos.getX(i) + nrm.getX(i) * lift, pos.getY(i) + nrm.getY(i) * lift, pos.getZ(i) + nrm.getZ(i) * lift);
    }
    parts.push({ geo, shell: null, matrix: frame.clone(), color });
  }

  /**
   * Merle marbling: n streaky plates painted flat on one face of a piece, kept inside the
   * face's flat area. Mostly long and lying along the piece's x.
   */
  function merle(pc: Piece, face: Face, n: number, seed: number, big = 0.1, round = 0.03) {
    const rand = rng(seed);
    const s = pc.size;
    const [u, v, nrm, hu, hv, off] =
      face === '+y' ? [new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 1, 0), s[2] / 2, s[0] / 2, s[1] / 2]
      : face === '+z' ? [new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), s[0] / 2, s[1] / 2, s[2] / 2]
      : [new THREE.Vector3(-1, 0, 0), new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, -1), s[0] / 2, s[1] / 2, s[2] / 2];
    for (let i = 0; i < n; i++) {
      const long = big * (0.4 + rand() * 0.6), short = long * (0.4 + rand() * 0.35);
      const ang = (face === '+y' ? Math.PI / 2 : 0) + (rand() - 0.5) * 0.7;
      const reach = Math.max(long, short) / 2 + round;
      if (hu - reach <= 0 || hv - reach <= 0) continue;
      const pu = (rand() * 2 - 1) * (hu - reach), pv = (rand() * 2 - 1) * (hv - reach);
      const du = u.clone().multiplyScalar(Math.cos(ang)).addScaledVector(v, Math.sin(ang));
      const dv = nrm.clone().cross(du);
      const local = new THREE.Matrix4().makeBasis(du, dv, nrm)
        .setPosition(u.clone().multiplyScalar(pu).addScaledVector(v, pv).addScaledVector(nrm, off + PLATE / 2));
      parts.push({
        geo: new RoundedBoxGeometry(long, short, PLATE, 1, 0.002),
        shell: null,
        matrix: pc.world.clone().multiply(local),
        color: rand() < 0.45 ? MERLE : SLATE,
      });
    }
  }

  // ------------------------------------------------------------ body (lowered by DROP)
  frame = at([0, -DROP, 0]);
  const torso = box([0.6, 0.28, 0.28], [-0.02, 0.48, 0], SILVER, 0.085);
  merle(torso, '+z', 6, 11, 0.15, 0.085);
  merle(torso, '-z', 6, 13, 0.15, 0.085);
  merle(torso, '+y', 5, 17, 0.15, 0.085);
  box([0.14, 0.3, 0.26], [0.28, 0.47, 0], WHITE, 0.08); // white chest

  // Hind thighs with copper breeches behind them.
  const HX = [-0.2, -0.24];
  for (const [i, z] of [1, -1].entries()) {
    const hx = HX[i];
    const th = seg([hx + 0.02, 0.5, z * 0.1], [hx - 0.05, 0.26, z * 0.1], 0.15, 0.09, SILVER, 0.045);
    merle(th, z > 0 ? '+z' : '-z', 2, z > 0 ? 41 : 43, 0.08, 0.045);
    // Copper breeches: one soft panel of fur down the back of the thigh.
    box([0.06, 0.22, 0.075], [hx - 0.08, 0.39, z * 0.1], COPPER, 0.028, [1, 1], true, [0, 0, -16]);
  }

  // A full natural plume of a tail, hanging low, fur fanning off its underside.
  seg([-0.28, 0.58, 0], [-0.42, 0.49, 0], 0.11, 0.1, SILVER, 0.045);
  const plume = seg([-0.39, 0.53, 0], [-0.48, 0.26, 0], 0.19, 0.14, SILVER, 0.07);
  merle(plume, '+z', 2, 61, 0.08, 0.06);
  merle(plume, '-z', 2, 67, 0.08, 0.06);

  // Neck and a trim white ruff.
  // Neck rises out of the shoulders with a concave sweep (back dips into it, throat curves in
  // above the chest); the white throat is a second, slimmer sweep in front.
  const NECK_A: V = [0.15, 0.47, 0], NECK_B: V = [0.35, 0.75, 0];
  const neck = loft(NECK_A, NECK_B, 0.44, 0.17, 0.235, 0.2, SILVER);
  // White throat painted onto the front of the neck, so it stays flush with it.
  const ax = new THREE.Vector3(NECK_B[0] - NECK_A[0], NECK_B[1] - NECK_A[1], 0).normalize();
  const fwd: V = [ax.y, -ax.x, 0]; // the neck's front, facing forward and down
  decal(neck, [0.33, 0.56, 0], fwd, 0.3, 0.42, WHITE, 0.0015, 90 - Math.atan2(ax.y, ax.x) * (180 / Math.PI), 0.2);

  // ------------------------------------------------------------ legs (full height, shorter)
  frame = new THREE.Matrix4();
  for (const [i, z] of [1, -1].entries()) {
    const fx = z > 0 ? 0.28 : 0.25, hx = HX[i], zz = z * 0.08;
    // Front: white, feathered behind, round paw.
    seg([fx, 0.34, zz], [fx, 0.05, zz], 0.078, 0.078, WHITE, 0.03);
    box([0.045, 0.17, 0.06], [fx - 0.04, 0.2, zz], WHITE, 0.022, [1, 1], true, [0, 0, -8]); // feathering behind the forearm
    box([0.1, 0.05, 0.09], [fx + 0.015, 0.025, zz], WHITE, 0.024);
    // Hind: angled copper hock down to a white paw.
    seg([hx - 0.05, 0.19, zz], [hx - 0.03, 0.05, zz], 0.068, 0.068, COPPER, 0.028);
    box([0.1, 0.05, 0.09], [hx, 0.025, zz], WHITE, 0.024);
  }

  // ------------------------------------------------------------ head
  // Small and soft: a rounded wedge narrowing to a short slim muzzle, set just under big eyes.
  const head = at([0.36, 0.72 - DROP, 0], [0, -25, 8]).multiply(new THREE.Matrix4().makeScale(1.15, 1.15, 1.15));
  frame = head;
  const SKULL: V = [0.19, 0.17, 0.18], FX = 0.03 + SKULL[0] / 2, TOP = 0.04 + SKULL[1] / 2;
  const skull = box(SKULL, [0.03, 0.04, 0], HEAD, 0.06, [0.94, 0.85]);
  box([0.115, 0.07, 0.088], [0.163, 0.0, 0], WHITE, 0.034, [0.74, 0.7]); // muzzle
  box([0.08, 0.02, 0.055], [0.162, -0.036, 0], WHITE, 0.009); // chin
  box([0.03, 0.026, 0.04], [0.222, 0.014, 0], NOSE, 0.013, [1, 1], false);
  // Blaze: one white stripe from between the eyes, over the brow and back across the crown.
  decal(skull, [FX, 0.065, 0], [1, 0, 0], 0.05, 0.13, WHITE, 0.0015, 0, 0.06);
  decal(skull, [0.07, TOP, 0], [0, 1, 0], 0.15, 0.045, WHITE, 0.0015, 0, 0.14);
  for (const z of [1, -1]) {
    // Copper brows over big brown eyes; her right brow (z+) has a dark stripe across its top.
    decal(skull, [FX, 0.102, z * 0.047], [1, 0, 0], 0.044, 0.022, COPPER, 0.0015, 0, 0.03);
    if (z > 0) decal(skull, [FX, 0.11, 0.05], [1, 0, 0], 0.05, 0.01, MERLE, 0.003, -8, 0.03);
    decal(skull, [FX, 0.058, z * 0.046], [1, 0, 0], 0.042, 0.05, EYE, 0.0015, 0, 0.03);
    decal(skull, [FX, 0.056, z * 0.046], [1, 0, 0], 0.025, 0.03, NOSE, 0.003, 0, 0.03);
    decal(skull, [FX, 0.067, z * 0.04], [1, 0, 0], 0.011, 0.011, WHITE, 0.0045, 0, 0.03);
    // Copper under the eyes and on the cheeks, with copper fluff at the back of the jaw.
    decal(skull, [FX, 0.014, z * 0.05], [1, 0, 0], 0.028, 0.03, COPPER, 0.0015, 0, 0.03);
    decal(skull, [0.07, -0.02, z * 0.09], [0, 0, z], 0.08, 0.045, COPPER, 0.0015, 0, 0.04);
    tuft([0.0, -0.025, z * 0.075], -155, 0.07, 0.055, COPPER, z * 25);
    // Drop ears: soft dark flaps set high, flaring out, with a copper fringe.
    frame = head.clone().multiply(at([0.035, 0.115, z * 0.08], [-z * 38, 0, -14]));
    const ear = box([0.074, 0.09, 0.022], [0, -0.036, z * 0.01], HEAD, 0.02);
    decal(ear, [0, -0.07, z * (0.01 - 0.011)], [0, 0, -z], 0.06, 0.022, COPPER);
    frame = head;
  }
  frame = new THREE.Matrix4();

  colliders.push({ kind: 'box', half: [0.5, 0.41, 0.16], pos: [0, 0.41, 0] });
  return { name: 'zoe', parts, colliders, variants: {} };
}
