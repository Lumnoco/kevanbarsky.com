// Zoë (easter egg, KEV-424): Kevan's blue merle Australian Shepherd, in the pile's toy style
// (toon fill + ink shell per piece). Square like the other objects but soft: well-rounded boxes,
// body, neck and tail as smooth sweeps. All markings (merle, copper, white) are painted flush
// as decals that follow the surface; merle smudges are clusters of overlapping rounded spots.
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
interface Piece { geo: THREE.BufferGeometry; local: THREE.Matrix4; world: THREE.Matrix4; size: V }

const SILVER = 0xaeb6c2; // blue merle base: blue-grey
const SLATE = 0x6a7381; // grey marbling
const MERLE = 0x2b2c34; // black patches
const HEAD = 0x454a55; // the darker merle of her head and ears
const WHITE = 0xf4f3ef;
const COPPER = 0xc8743a;
const NOSE = 0x1b1c21;
const EYE = 0x5a321c; // brown
const DROP = 0.08; // how much shorter her legs are than a plain toy dog's

const deg = (d: number) => (d * Math.PI) / 180;

/** Small seeded RNG so the merle pattern is the same on every load. */
function rng(seed: number) {
  // Scramble small seeds and skip the first draws: a plain Lehmer generator seeded with 19 starts
  // with several near-zero values, which skewed every pattern toward one side.
  seed = (Math.imul(seed, 2654435761) >>> 0) % 2147483646 + 1;
  const next = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
  for (let i = 0; i < 8; i++) next();
  return next;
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

  /**
   * A smooth sweep from a to b with a soft-square (superellipse) cross-section. profile(u) gives
   * its size [w across in the side view, d through the body] at u = 0..1 along the way.
   */
  function loft(a: V, b: V, profile: (u: number) => [number, number], color: number, ROWS = 14, buried = 0): Piece {
    return sweep([a, b], profile, color, ROWS, buried);
  }

  /** loft along a smooth curve through several points (for bent limbs). */
  /**
   * `buried`: the fraction of the way (from the start) that sits inside the body. The ink shell
   * fades in over it, so the outline doesn't poke out through the body's surface there.
   */
  function sweep(pts: V[], profile: (u: number) => [number, number], color: number, ROWS = 14, buried = 0): Piece {
    const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), false, 'centripetal');
    const len = curve.getLength(), Z = new THREE.Vector3(0, 0, 1);
    const RING = 28;
    const make = (grow: number) => {
      const pos: number[] = [], idx: number[] = [];
      for (let r = 0; r <= ROWS; r++) {
        const [pw, pd] = profile(r / ROWS), u = r / ROWS;
        const g = grow * (buried ? Math.min(1, Math.max(0, (u - buried * 0.5) / (buried * 0.5))) : 1);
        const w = pw + 2 * g, d = pd + 2 * g;
        const c = curve.getPointAt(u), tg = curve.getTangentAt(u);
        const side = new THREE.Vector3(-tg.y, tg.x, 0).normalize();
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
        const c = curve.getPointAt(r / ROWS);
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
    return { geo, local: new THREE.Matrix4(), world: frame.clone(), size: [len, 0, 0] };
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

  /** Where a ray from `from` (pushed out along dir) back along -dir meets the piece: point and outward normal. */
  function hitOn(target: Piece, from: THREE.Vector3, dir: THREE.Vector3) {
    const mesh = new THREE.Mesh(target.geo);
    mesh.matrixAutoUpdate = false;
    mesh.matrix.copy(target.local);
    mesh.matrixWorld.copy(target.local);
    const d = dir.clone().normalize();
    const h = new THREE.Raycaster(from.clone().addScaledVector(d, 1), d.clone().negate()).intersectObject(mesh)[0];
    if (!h?.face) return null;
    return { p: h.point, n: h.face.normal.clone().applyMatrix3(new THREE.Matrix3().getNormalMatrix(target.local)).normalize() };
  }

  /**
   * A flush painted round spot of radius r: six square decals turned 15 degrees apart, which
   * overlap into a 24-sided disc following the surface. Clusters of these make the smudges.
   */
  function spot(target: Piece, p: THREE.Vector3, n: THREE.Vector3, r: number, color: number, lift = 0.002) {
    for (const a of [0, 15, 30, 45, 60, 75]) decal(target, [p.x, p.y, p.z], [n.x, n.y, n.z], 1.8 * r, 1.8 * r, color, lift, a, r);
  }

  /**
   * Merle: irregular painted smudges on a piece, each a cluster of 2-3 overlapping spots. Spots
   * are found by casting rays at the piece from around its axis a→b, avoiding the `avoid` side.
   */
  function patches(target: Piece, a: V, b: V, n: number, seed: number, size: number, span: [number, number] = [0.1, 0.9], avoid?: V) {
    const rand = rng(seed);
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    const away = avoid ? new THREE.Vector3(...avoid).normalize() : null;
    for (let i = 0, tries = 0; i < n && tries < n * 20; tries++) {
      const d = new THREE.Vector3(rand() * 2 - 1, rand() * 1.1 - 0.35, rand() * 2 - 1);
      if (d.lengthSq() < 0.1 || (away && d.clone().normalize().dot(away) > 0.3)) continue;
      d.normalize();
      const c = A.clone().lerp(B, span[0] + rand() * (span[1] - span[0]));
      if (!hitOn(target, c, d)) continue;
      i++;
      const black = rand() < 0.68, k = size * (0.5 + rand() * 0.9), blobs = 3 + Math.floor(rand() * 3);
      for (let j = 0; j < blobs; j++) {
        const dj = d.clone().add(new THREE.Vector3(rand() - 0.5, rand() - 0.5, rand() - 0.5).multiplyScalar(j ? k * 4 : 0));
        const h = hitOn(target, c, dj);
        if (!h) continue;
        // Black sits over grey, both over the base coat.
        spot(target, h.p, h.n, k * (0.5 + rand() * 0.5), black ? MERLE : SLATE, black ? 0.0026 : 0.0022);
      }
    }
  }

  // ------------------------------------------------------------ body (lowered by DROP)
  // Compact and deep-chested: one smooth sweep from rump to chest with rounded ends.
  frame = at([0, -DROP, 0]);
  const cap = (u: number) => Math.pow(1 - Math.pow(Math.abs(2 * u - 1), 4), 0.25);
  const TA: V = [-0.25, 0.49, 0], TB: V = [0.29, 0.47, 0];
  const torso = loft(TA, TB, (u) => [(0.26 + 0.05 * u) * cap(u), (0.25 + 0.02 * u) * cap(u)], SILVER, 24);
  // Merle the way it grows: big marbled areas over the back on both sides, a few medium
  // smudges lower down, never on the white chest.
  patches(torso, TA, TB, 3, 19, 0.075, [0.2, 0.62], [0.3, -0.6, -1]); // near side (+z)
  patches(torso, TA, TB, 3, 29, 0.075, [0.2, 0.62], [0.3, -0.6, 1]); // far side
  patches(torso, TA, TB, 6, 11, 0.04, [0.18, 0.64], [1, -0.3, 0]);
  decal(torso, [0.29, 0.43, 0], [1, 0, 0], 0.22, 0.36, WHITE, 0.0015, 0, 0.1); // pure white chest, grey comes forward on the sides

  const HX = [-0.13, -0.17];

  // A smooth tail hanging low, tapering to a rounded tip.
  const TL: V = [-0.21, 0.52, 0], TT: V = [-0.39, 0.24, 0];
  const tail = loft(TL, TT, (u) => {
    const w = (0.12 - 0.045 * u) * (u > 0.7 ? Math.pow(1 - Math.pow((u - 0.7) / 0.3, 3), 1 / 3) : 1);
    return [w, w * 0.78];
  }, SILVER, 18, 0.2);
  patches(tail, TL, TT, 4, 61, 0.028, [0.3, 0.8]);

  // Neck rises out of the shoulders with a concave sweep: it narrows fast near the body, then
  // runs slim, so the back dips into it and the throat curves in above the chest.
  const NECK_A: V = [0.13, 0.5, 0], NECK_B: V = [0.32, 0.69, 0];
  const neck = loft(NECK_A, NECK_B, (u) => [0.17 + 0.17 * Math.pow(1 - u, 2.2), 0.2 + 0.03 * Math.pow(1 - u, 2.2)], SILVER, 14, 0.45);
  const ax = new THREE.Vector3(NECK_B[0] - NECK_A[0], NECK_B[1] - NECK_A[1], 0).normalize();
  const fwd: V = [ax.y, -ax.x, 0]; // the neck's front, facing forward and down
  const along = 90 - Math.atan2(ax.y, ax.x) * (180 / Math.PI); // the decal's roll to run along the neck
  patches(neck, NECK_A, NECK_B, 3, 83, 0.035, [0.35, 0.8], fwd);
  // White throat painted on so it stays flush with the neck.
  decal(neck, [0.31, 0.52, 0], fwd, 0.2, 0.44, WHITE, 0.0015, along, 0.14);

  // ------------------------------------------------------------ legs (full height, shorter)
  frame = new THREE.Matrix4();
  for (const [i, z] of [1, -1].entries()) {
    const fx = z > 0 ? 0.22 : 0.19, hx = HX[i], zz = z * 0.08;
    // Front: white, round paw.
    // Like the hind legs: one smooth sweep from the shoulder (inside the body) past the elbow,
    // tapering to the wrist and easing forward into the round paw.
    sweep([[fx - 0.01, 0.4, zz], [fx - 0.008, 0.26, zz], [fx, 0.1, zz], [fx + 0.01, 0.035, zz]],
      (u) => [0.068 + 0.06 * Math.pow(1 - u, 2.2), 0.068 + 0.016 * (1 - u)], WHITE, 20, 0.25);
    box([0.105, 0.06, 0.092], [fx + 0.018, 0.03, zz], WHITE, 0.028);
    // One smooth sweep from the hip (inside the body) through knee and hock down into the paw:
    // broad thigh tapering to a slim hock, copper painted on below the knee.
    const hz = z * 0.092;
    const leg = sweep([[hx + 0.03, 0.42, hz], [hx - 0.02, 0.27, hz], [hx - 0.07, 0.14, zz], [hx - 0.035, 0.035, zz]],
      (u) => [0.068 + 0.11 * Math.pow(1 - u, 2.2), 0.068 + 0.022 * (1 - u)], SILVER, 22, 0.25);
    patches(leg, [hx + 0.03, 0.42, z * 0.02], [hx - 0.02, 0.27, z * 0.02], 1, z > 0 ? 41 : 43, 0.035, [0.1, 0.7], [0, 0, -z]);
    decal(leg, [hx - 0.05, 0.13, zz], [0, 0, z], 0.18, 0.16, COPPER, 0.0015, 0, 0.26);
    box([0.1, 0.06, 0.09], [hx - 0.015, 0.03, zz], WHITE, 0.028);
  }

  // ------------------------------------------------------------ head
  // Small and soft: a rounded wedge narrowing to a short slim muzzle, set just under big eyes.
  const head = at([0.33, 0.675 - DROP, 0], [0, -25, 8]).multiply(new THREE.Matrix4().makeScale(1.26, 1.26, 1.26));
  frame = head;
  const SKULL: V = [0.19, 0.17, 0.18], FX = 0.03 + SKULL[0] / 2, TOP = 0.04 + SKULL[1] / 2;
  const skull = box(SKULL, [0.03, 0.04, 0], HEAD, 0.072, [0.94, 0.85]);
  // Muzzle and jaw are one tapered piece, so the chin is part of the snout, not under it.
  box([0.095, 0.082, 0.09], [0.15, -0.008, 0], WHITE, 0.036, [0.72, 0.68]);
  box([0.03, 0.026, 0.04], [0.196, 0.012, 0], NOSE, 0.013, [1, 1], false);
  // Blaze: one white stripe from between the eyes, over the brow and back across the crown.
  decal(skull, [FX, 0.065, 0], [1, 0, 0], 0.032, 0.13, WHITE, 0.0015, 0, 0.07);
  decal(skull, [0.07, TOP, 0], [0, 1, 0], 0.15, 0.045, WHITE, 0.0015, 0, 0.14);
  for (const z of [1, -1]) {
    // Copper brows over big brown eyes; her right brow (z+) has a dark stripe across its top.
    decal(skull, [FX, 0.102, z * 0.047], [1, 0, 0], 0.044, 0.022, COPPER, 0.0015, 0, 0.07);
    if (z > 0) decal(skull, [FX, 0.11, 0.05], [1, 0, 0], 0.05, 0.01, MERLE, 0.003, -8, 0.07);
    decal(skull, [FX, 0.058, z * 0.046], [1, 0, 0], 0.042, 0.05, EYE, 0.0015, 0, 0.07);
    decal(skull, [FX, 0.056, z * 0.046], [1, 0, 0], 0.025, 0.03, NOSE, 0.003, 0, 0.07);
    decal(skull, [FX, 0.067, z * 0.04], [1, 0, 0], 0.011, 0.011, WHITE, 0.0045, 0, 0.07);
    // Copper under the eyes and on the cheeks.
    decal(skull, [FX, 0.014, z * 0.05], [1, 0, 0], 0.028, 0.03, COPPER, 0.0015, 0, 0.07);
    const ck = hitOn(skull, new THREE.Vector3(0.08, -0.02, 0), new THREE.Vector3(0.2, -0.1, z));
    if (ck) spot(skull, ck.p, ck.n, 0.034, COPPER);
    // Drop ears: soft dark flaps set high, flaring out, gold underneath.
    // Thick at the base where it grows out of the skull, thinning and narrowing to the tip.
    frame = head.clone().multiply(at([0.035, 0.11, z * 0.075], [-z * 38, 0, -14]));
    const ear = piece([0.11, 0.075, 0.032], at([0, -0.04, z * 0.006], [0, 0, -90]), HEAD, 0.014, true, [0.8, 0.45]);
    // Gold (copper) on the whole underside: a thin projection box that catches only the inner face.
    decal(ear, [0, -0.04, z * -0.006], [0, 0, -z], 0.09, 0.13, COPPER, 0.0015, 0, 0.012);
    frame = head;
  }
  frame = new THREE.Matrix4();

  colliders.push({ kind: 'box', half: [0.5, 0.41, 0.16], pos: [0, 0.41, 0] });
  return { name: 'zoe', parts, colliders, variants: {} };
}
