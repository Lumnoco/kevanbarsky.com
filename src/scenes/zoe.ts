// Zoë (easter egg, KEV-424): Kevan's blue merle Australian Shepherd, in the pile's toy style
// (toon fill + ink shell per piece). Square like the other objects: softly rounded boxes,
// with the merle coat, blaze and copper points painted on as thin flat plates (no outline).
// Markings follow Kevan's photos: dark merle head with a white blaze and muzzle, copper brows
// and cheeks, brown eyes, dark drop ears, big white ruff and front legs, copper hind legs,
// white feet, full grey plume of a tail.
// Body runs along x (nose at +x), head turned toward the viewer (+z); paws rest on y = 0.
// Review with ?gallery=zoe on the landing page, or the four views at /dev/zoe/.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { type ColliderDef, type Kind, type Part } from './pile-parts';

type V = [number, number, number];
type Face = '+z' | '-z' | '+y';

const SILVER = 0xaeb6c2; // blue merle base: blue-grey
const SLATE = 0x6a7381; // grey marbling
const MERLE = 0x2b2c34; // black patches
const HEAD = 0x454a55; // the darker merle of her head and ears
const WHITE = 0xf4f3ef;
const COPPER = 0xc8743a;
const NOSE = 0x1b1c21;
const EYE = 0x5a321c; // brown
const PLATE = 0.006; // painted-on marking thickness

const deg = (d: number) => (d * Math.PI) / 180;

/** Small seeded RNG so the merle pattern is the same on every load. */
function rng(seed: number) {
  return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
}

/** Narrows a box toward its +x end: height by ky and depth by kz at the front face. */
function wedge(g: THREE.BufferGeometry, [ky, kz]: [number, number]) {
  if (ky === 1 && kz === 1) return g;
  g.computeBoundingBox();
  const { min, max } = g.boundingBox!;
  const pos = g.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const f = (pos.getX(i) - min.x) / (max.x - min.x);
    pos.setY(i, pos.getY(i) * (1 + (ky - 1) * f));
    pos.setZ(i, pos.getZ(i) * (1 + (kz - 1) * f));
  }
  g.computeVertexNormals();
  return g;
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

  /** A softly rounded box of size s, placed by local matrix m (inside the current frame). Returns its world matrix. */
  function piece(s: V, m: THREE.Matrix4, color: number, round = 0.025, outline = true, taper: [number, number] = [1, 1]) {
    const r = Math.min(round, Math.min(...s) / 2 - 0.001);
    const matrix = frame.clone().multiply(m);
    parts.push({
      geo: wedge(new RoundedBoxGeometry(s[0], s[1], s[2], 2, r), taper),
      shell: outline ? wedge(new RoundedBoxGeometry(s[0] + 2 * t, s[1] + 2 * t, s[2] + 2 * t, 2, r + t), taper) : null,
      matrix,
      color,
    });
    return matrix;
  }
  const box = (s: V, p: V, color: number, rot: V = [0, 0, 0], round = 0.025, taper: [number, number] = [1, 1]) =>
    piece(s, at(p, rot), color, round, true, taper);
  /** A painted marking: a thin plate with no outline. */
  const paint = (s: V, p: V, color: number, rot: V = [0, 0, 0]) => piece(s, at(p, rot), color, 0.002, false);

  /** A square limb or neck from a to b; w across the body (x-ish), d through it (z). */
  function seg(a: V, b: V, w: number, d: number, color: number, round = 0.022) {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
    const m = new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(0.5), q, new THREE.Vector3(1, 1, 1));
    const len = A.distanceTo(B);
    return { m: piece([w, len, d], m, color, round), size: [w, len, d] as V };
  }

  /**
   * Merle marbling: n streaky plates painted flat on one face of a piece (world matrix m, size s),
   * kept inside the face's flat area. Mostly long and lying along the piece's x.
   */
  function merle(m: THREE.Matrix4, s: V, face: Face, n: number, seed: number, big = 0.1, round = 0.025) {
    const rand = rng(seed);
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
        matrix: m.clone().multiply(local),
        color: rand() < 0.45 ? MERLE : SLATE,
      });
    }
  }

  // ------------------------------------------------------------ body
  const TORSO: V = [0.6, 0.27, 0.27];
  const torso = box(TORSO, [-0.02, 0.48, 0], SILVER, [0, 0, 0], 0.045);
  merle(torso, TORSO, '+z', 6, 11, 0.16, 0.045);
  merle(torso, TORSO, '-z', 6, 13, 0.16, 0.045);
  merle(torso, TORSO, '+y', 5, 17, 0.16, 0.045);
  box([0.14, 0.31, 0.26], [0.29, 0.46, 0], WHITE, [0, 0, 0], 0.045); // white chest
  paint([0.22, PLATE, 0.2], [0.14, 0.345 - PLATE / 2, 0], WHITE); // white under the chest

  // ------------------------------------------------------------ legs
  // Near-side legs (z+) a touch forward of the far side, so she isn't standing like a table.
  for (const z of [1, -1]) {
    const fx = z > 0 ? 0.28 : 0.25, hx = z > 0 ? -0.2 : -0.24, zz = z * 0.08;
    // Front: white, with a feathered back edge and a square paw.
    seg([fx, 0.4, zz], [fx, 0.05, zz], 0.075, 0.075, WHITE);
    seg([fx - 0.055, 0.32, zz], [fx - 0.06, 0.15, zz], 0.03, 0.055, WHITE, 0.012);
    box([0.1, 0.045, 0.085], [fx + 0.015, 0.0225, zz], WHITE, [0, 0, 0], 0.018);
    // Hind: grey thigh with copper breeches behind, angled copper hock, white paw.
    const th = seg([hx + 0.02, 0.5, z * 0.1], [hx - 0.05, 0.22, z * 0.1], 0.14, 0.08, SILVER);
    if (z > 0) merle(th.m, th.size, '+z', 3, 41, 0.08);
    else merle(th.m, th.size, '-z', 3, 43, 0.08);
    seg([hx - 0.1, 0.42, z * 0.1], [hx - 0.08, 0.22, z * 0.1], 0.045, 0.07, COPPER, 0.015);
    seg([hx - 0.05, 0.24, zz], [hx - 0.03, 0.05, zz], 0.065, 0.065, COPPER);
    box([0.1, 0.045, 0.085], [hx, 0.0225, zz], WHITE, [0, 0, 0], 0.018);
  }

  // ------------------------------------------------------------ tail
  // A full natural plume, hanging low and widening, grey with a little marbling.
  seg([-0.28, 0.58, 0], [-0.42, 0.49, 0], 0.1, 0.09, SILVER, 0.035);
  const plume = seg([-0.39, 0.53, 0], [-0.47, 0.25, 0], 0.15, 0.11, SILVER, 0.045);
  merle(plume.m, plume.size, '+z', 2, 61, 0.08, 0.045);
  merle(plume.m, plume.size, '-z', 2, 67, 0.08, 0.045);

  // ------------------------------------------------------------ neck and ruff
  const neck = seg([0.22, 0.54, 0], [0.31, 0.68, 0], 0.2, 0.22, SILVER, 0.04);
  merle(neck.m, neck.size, '-z', 3, 83, 0.08, 0.04);
  merle(neck.m, neck.size, '+z', 3, 89, 0.08, 0.04);
  seg([0.31, 0.45, 0], [0.37, 0.64, 0], 0.14, 0.25, WHITE, 0.05); // the big white ruff

  // ------------------------------------------------------------ head
  // Built around the top of the neck, then turned toward the viewer and tipped up a little.
  // Dainty: a smaller, softer head that narrows toward a short slim muzzle, with big eyes.
  const head = at([0.36, 0.72, 0], [0, -25, 8]).multiply(new THREE.Matrix4().makeScale(1.15, 1.15, 1.15));
  frame = head;
  const SKULL: V = [0.19, 0.17, 0.18], FX = 0.03 + SKULL[0] / 2, TAPER = 0.85; // FX: front face of the skull
  box(SKULL, [0.03, 0.04, 0], HEAD, [0, 0, 0], 0.03, [0.92, TAPER]);
  // White blaze up the face and over the crown.
  paint([PLATE, 0.13, 0.05], [FX + PLATE / 2, 0.035, 0], WHITE);
  paint([0.1, PLATE, 0.04], [0.07, 0.04 + (SKULL[1] / 2) * 0.96 + PLATE / 2, 0], WHITE, [0, 0, -1.5]);
  // Short slim white muzzle in two steps, fine chin, small nose set into the tip.
  box([0.115, 0.07, 0.088], [0.163, 0.0, 0], WHITE, [0, 0, 0], 0.026, [0.74, 0.7]);
  box([0.08, 0.018, 0.055], [0.162, -0.036, 0], WHITE, [0, 0, 0], 0.008);
  box([0.026, 0.024, 0.036], [0.222, 0.014, 0], NOSE, [0, 0, 0], 0.011);
  const side = (x: number) => (SKULL[2] / 2) * (1 + (TAPER - 1) * ((x - 0.03 + SKULL[0] / 2) / SKULL[0]));
  const lean = Math.atan(((1 - TAPER) * SKULL[2]) / 2 / SKULL[0]) * (180 / Math.PI);
  for (const z of [1, -1]) {
    // Copper brows over big brown eyes, copper under the eyes and low on the cheeks.
    paint([PLATE, 0.016, 0.03], [FX + PLATE / 2, 0.098, z * 0.046], COPPER);
    paint([PLATE, 0.048, 0.04], [FX + PLATE / 2, 0.058, z * 0.046], EYE);
    paint([PLATE, 0.028, 0.024], [FX + PLATE * 1.5, 0.056, z * 0.046], NOSE);
    paint([PLATE, 0.011, 0.011], [FX + PLATE * 2.5, 0.066, z * 0.04], WHITE);
    paint([PLATE, 0.03, 0.022], [FX + PLATE / 2, 0.012, z * 0.054], COPPER);
    paint([0.065, 0.036, PLATE], [0.085, -0.022, z * (side(0.08) + PLATE / 2)], COPPER, [0, z * lean, 0]);
    // Drop ears: soft dark flaps set high, flaring out, with a copper fringe.
    frame = head.clone().multiply(at([0.035, 0.115, z * 0.08], [-z * 38, 0, -14]));
    box([0.072, 0.088, 0.018], [0, -0.035, z * 0.01], HEAD, [0, 0, 0], 0.02);
    paint([0.055, 0.02, PLATE], [0, -0.064, z * (0.01 - 0.009 - PLATE / 2)], COPPER);
    frame = head;
  }
  frame = new THREE.Matrix4();

  colliders.push({ kind: 'box', half: [0.5, 0.45, 0.16], pos: [0, 0.45, 0] });
  return { name: 'zoe', parts, colliders, variants: {} };
}
