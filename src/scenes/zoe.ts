// Zoë (easter egg, draft): Kevan's blue merle Australian Shepherd, in the pile's toy style
// (toon fill + ink shell per primitive) but built from more, smaller pieces: ellipsoid blobs
// and tapered limbs. Merle marbling is patch blobs sunk into the coat with no outline.
// Body runs along x (nose at +x), head turned toward the viewer (+z); paws rest on y = 0.
// Review with ?gallery=zoe on the landing page.
import * as THREE from 'three';
import { type ColliderDef, type Kind, type Part } from './pile-parts';

type V = [number, number, number];
type Color = number;

const SILVER = 0xb4bcc8; // blue merle base: blue-grey
const SLATE = 0x6a7381; // darker marbling
const MERLE = 0x2b2c34; // black patches
const WHITE = 0xf4f3ef;
const COPPER = 0xc8743a; // tan points
const NOSE = 0x1b1c21;
const IRIS = 0x7cc0ec;
const TONGUE = 0xe9737c;

const deg = (d: number) => (d * Math.PI) / 180;

/** Small seeded RNG so the merle pattern is the same on every load. */
function rng(seed: number) {
  return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
}

export function zoe(t: number): Kind {
  const parts: Part[] = [];
  const colliders: ColliderDef[] = [];
  let frame = new THREE.Matrix4();
  const push = (geo: THREE.BufferGeometry, shell: THREE.BufferGeometry | null, local: THREE.Matrix4, color: Color) =>
    parts.push({ geo, shell, matrix: frame.clone().multiply(local), color });
  const at = (p: V, rot: V = [0, 0, 0]) =>
    new THREE.Matrix4().compose(
      new THREE.Vector3(...p),
      new THREE.Quaternion().setFromEuler(new THREE.Euler(deg(rot[0]), deg(rot[1]), deg(rot[2]))),
      new THREE.Vector3(1, 1, 1),
    );

  /** Ellipsoid with radii r at p, turned by rot (degrees). */
  function blob(r: V, p: V, color: Color, rot: V = [0, 0, 0], outline = true, seg = 22) {
    const rows = Math.round(seg * 0.75);
    const geo = new THREE.SphereGeometry(1, seg, rows).scale(...r);
    const shell = outline ? new THREE.SphereGeometry(1, seg, rows).scale(r[0] + t, r[1] + t, r[2] + t) : null;
    push(geo, shell, at(p, rot), color);
  }

  /** Tapered round limb from a (radius ra) to b (radius rb), with ball ends. */
  function limb(a: V, b: V, ra: number, rb: number, color: Color, outline = true) {
    const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    const len = A.distanceTo(B);
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize());
    const m = new THREE.Matrix4().compose(A.clone().add(B).multiplyScalar(0.5), q, new THREE.Vector3(1, 1, 1));
    push(new THREE.CylinderGeometry(rb, ra, len, 18, 1, true), outline ? new THREE.CylinderGeometry(rb + t, ra + t, len, 18, 1, true) : null, m, color);
    blob([ra, ra, ra], a, color, [0, 0, 0], outline, 16);
    blob([rb, rb, rb], b, color, [0, 0, 0], outline, 16);
  }

  /** Merle marbling: patches sunk into an ellipsoid (centre c, radii r) so only a low cap shows. */
  function merle(c: V, r: V, n: number, seed: number, size: number, upper = 0.15) {
    const rand = rng(seed);
    for (let i = 0; i < n; i++) {
      const th = rand() * Math.PI * 2;
      const y = upper + rand() * (1 - upper) * 0.95; // mostly on the top and sides
      const s = Math.sqrt(1 - y * y);
      const d = new THREE.Vector3(Math.cos(th) * s, y, Math.sin(th) * s);
      const surf = new THREE.Vector3(d.x * r[0], d.y * r[1], d.z * r[2]);
      const nrm = new THREE.Vector3(d.x / r[0], d.y / r[1], d.z / r[2]).normalize();
      const k = size * (0.6 + rand() * 0.8);
      const p = surf.addScaledVector(nrm, -0.62 * k).add(new THREE.Vector3(...c));
      const col = rand() < 0.55 ? MERLE : SLATE;
      blob([k * (1 + rand() * 0.6), k, k * (1 + rand() * 0.4)], [p.x, p.y, p.z], col, [0, rand() * 180, 0], false, 14);
    }
  }

  // ------------------------------------------------------------ body
  const TORSO: V = [0, 0.47, 0], TORSO_R: V = [0.27, 0.15, 0.14];
  const CHEST: V = [0.19, 0.46, 0], CHEST_R: V = [0.15, 0.185, 0.145];
  const RUMP: V = [-0.2, 0.49, 0], RUMP_R: V = [0.16, 0.16, 0.145];
  blob(TORSO_R, TORSO, SILVER, [0, 0, 3]);
  blob(CHEST_R, CHEST, SILVER);
  blob(RUMP_R, RUMP, SILVER);
  blob([0.09, 0.15, 0.11], [0.29, 0.43, 0], WHITE, [0, 0, -12]); // white chest bib
  blob([0.1, 0.035, 0.08], [0.08, 0.34, 0], WHITE, [0, 0, 4], false); // white under the belly
  merle(TORSO, TORSO_R, 9, 11, 0.05);
  merle(CHEST, CHEST_R, 4, 23, 0.045, 0.35);
  merle(RUMP, RUMP_R, 6, 37, 0.05);

  // Shoulders and thighs, both sides.
  for (const z of [1, -1]) {
    blob([0.085, 0.13, 0.05], [0.2, 0.45, z * 0.105], SILVER, [0, 0, -14]);
    blob([0.12, 0.15, 0.06], [-0.21, 0.4, z * 0.1], SILVER, [0, 0, 16]);
    merle([-0.21, 0.4, z * 0.1], [0.12, 0.15, 0.06], 3, z > 0 ? 51 : 53, 0.04, -0.4);
  }

  // ------------------------------------------------------------ legs
  // Near-side legs (z+) a touch forward of the far side, so she isn't standing like a table.
  for (const z of [1, -1]) {
    const fx = z > 0 ? 0.215 : 0.18, hx = z > 0 ? -0.21 : -0.25, zz = z * 0.075;
    // Front: grey upper arm, white forearm with feathering behind, white paw.
    limb([fx, 0.4, zz], [fx + 0.01, 0.22, zz], 0.05, 0.04, SILVER);
    limb([fx + 0.01, 0.22, zz], [fx + 0.015, 0.05, zz], 0.038, 0.031, WHITE);
    blob([0.028, 0.07, 0.024], [fx - 0.03, 0.27, zz], WHITE, [0, 0, 12]);
    blob([0.05, 0.028, 0.037], [fx + 0.035, 0.028, zz], WHITE);
    // Hind: thigh down to an angled hock, copper below it, white paw, fluffy breeches.
    limb([hx, 0.36, zz], [hx - 0.06, 0.18, zz], 0.055, 0.04, SILVER);
    limb([hx - 0.06, 0.18, zz], [hx - 0.035, 0.05, zz], 0.035, 0.031, COPPER);
    blob([0.05, 0.028, 0.037], [hx - 0.01, 0.028, zz], WHITE);
    blob([0.055, 0.085, 0.04], [hx - 0.08, 0.32, zz], SILVER, [0, 0, -20]);
  }

  // ------------------------------------------------------------ tail
  // A natural, plumed tail hanging low with a little lift at the tip.
  const tail: V[] = [[-0.33, 0.56, 0], [-0.42, 0.52, 0], [-0.48, 0.44, 0], [-0.51, 0.35, 0], [-0.5, 0.27, 0], [-0.47, 0.21, 0]];
  const tr = [0.045, 0.05, 0.05, 0.045, 0.038, 0.028];
  for (let i = 0; i < tail.length - 1; i++) limb(tail[i], tail[i + 1], tr[i], tr[i + 1], SILVER);
  // Feathering: one long plume of fur hanging under the tail.
  blob([0.06, 0.13, 0.042], [-0.5, 0.36, 0], SILVER, [0, 0, -18]);
  blob([0.03, 0.03, 0.025], [-0.465, 0.195, 0], WHITE); // white tip
  merle([-0.45, 0.42, 0], [0.06, 0.12, 0.05], 3, 71, 0.03, -0.6);

  // ------------------------------------------------------------ neck and ruff
  limb([0.25, 0.55, 0], [0.37, 0.73, 0], 0.11, 0.085, SILVER);
  blob([0.12, 0.17, 0.155], [0.29, 0.61, 0], SILVER, [0, 0, -30]); // the ruff
  blob([0.07, 0.13, 0.12], [0.36, 0.6, 0], WHITE, [0, 0, -25]); // white collar in front
  merle([0.29, 0.61, 0], [0.12, 0.17, 0.155], 5, 83, 0.045, -0.2);

  // ------------------------------------------------------------ head
  // Built around the top of the neck, then turned toward the viewer and tipped up a little.
  frame = at([0.38, 0.75, 0], [0, -28, 6]);
  blob([0.12, 0.1, 0.1], [0.05, 0.05, 0], SILVER); // skull
  blob([0.075, 0.065, 0.078], [0.13, 0.045, 0], SILVER); // stop / brow
  merle([0.04, 0.06, 0], [0.12, 0.1, 0.1], 4, 97, 0.035, 0.2);
  // Muzzle: white blaze down the middle, copper cheeks, black nose.
  blob([0.085, 0.05, 0.055], [0.2, 0.0, 0], WHITE);
  blob([0.11, 0.022, 0.024], [0.12, 0.09, 0], WHITE, [0, 0, -18], false); // blaze up the forehead
  for (const z of [1, -1]) blob([0.05, 0.04, 0.03], [0.14, -0.005, z * 0.055], COPPER, [0, 0, -10]);
  blob([0.026, 0.022, 0.032], [0.282, 0.012, 0], NOSE);
  // Open, happy mouth: lower jaw and a bit of tongue.
  blob([0.07, 0.022, 0.043], [0.18, -0.048, 0], WHITE, [0, 0, 6]);
  blob([0.04, 0.009, 0.026], [0.215, -0.066, 0], TONGUE, [0, 0, -22]);
  // Eyes (blue for now), copper brow dots.
  for (const z of [1, -1]) {
    blob([0.02, 0.019, 0.012], [0.155, 0.06, z * 0.068], IRIS, [0, z * 25, 0], true, 14);
    blob([0.009, 0.01, 0.006], [0.162, 0.06, z * 0.077], NOSE, [0, z * 25, 0], false, 10);
    blob([0.016, 0.009, 0.01], [0.135, 0.1, z * 0.055], COPPER, [0, 0, 0], false, 10);
  }
  // Semi-erect ears: a triangle-ish flap that rises, then breaks and tips forward at the top third.
  for (const z of [1, -1]) {
    blob([0.04, 0.055, 0.015], [0.01, 0.15, z * 0.068], MERLE, [z * -14, 0, -18]);
    blob([0.03, 0.022, 0.013], [0.04, 0.198, z * 0.074], MERLE, [z * -14, 0, -75]);
  }
  frame = new THREE.Matrix4();

  colliders.push({ kind: 'box', half: [0.5, 0.45, 0.16], pos: [0, 0.45, 0] });
  return { name: 'zoe', parts, colliders, variants: {} };
}
