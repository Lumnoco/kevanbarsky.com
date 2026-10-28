// The hero bike, part by part: Kevan's gravel bike built from three.js geometry (no downloaded
// models, no logos). Frame geometry follows the maker's size chart (LG); parts and paint follow
// his photo. Units are metres; the origin is the ground midway between the axles, +x is forward,
// +y up and +z the drive side.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { cyl, mesh } from './kit';
import { cappedCone, cut, cylinderZ, ellipsoid, polygonize, roundCone, type Prim } from './sdf';

export const v = (x: number, y: number, z = 0) => new THREE.Vector3(x, y, z);
const along = (p: THREE.Vector3, dir: THREE.Vector3, t: number) => p.clone().addScaledVector(dir, t);
const deg = THREE.MathUtils.degToRad;
const smooth = THREE.MathUtils.smoothstep;
const TAU = Math.PI * 2;

// Size LG, from the chart (mm there, metres here): reach 420, stack 600, head angle 69.5°, head
// tube 145, rear centre 423, BB drop 76, wheelbase 1087, seat angle 74°, seat tube 515. A 700×50c
// tyre puts the axles 356 mm up.
const WHEEL_R = 0.356;
const RIM_R = 0.311;
const REAR = v(-1.087 / 2, WHEEL_R);
const FRONT = v(1.087 / 2, WHEEL_R);
const BB = v(REAR.x + Math.sqrt(0.423 ** 2 - 0.076 ** 2), WHEEL_R - 0.076);
const SEAT_DIR = v(-Math.cos(deg(74)), Math.sin(deg(74)));
const HEAD_DIR = v(-Math.cos(deg(69.5)), Math.sin(deg(69.5))); // up the steerer
const HEAD_FWD = v(HEAD_DIR.y, -HEAD_DIR.x); // square to the steerer, pointing forward
const HEAD_TOP = v(BB.x + 0.42, BB.y + 0.6);
const HEAD_BOT = along(HEAD_TOP, HEAD_DIR, -0.145);
const SEAT = along(BB, SEAT_DIR, 0.515);
const STEM = along(HEAD_TOP, HEAD_DIR, 0.05);
export const CLAMP = along(STEM, v(0.995, 0.1).normalize(), 0.09);
const CROWN = along(HEAD_BOT, HEAD_DIR, -0.026);
const CROWN_TILT = Math.atan2(-HEAD_DIR.x, HEAD_DIR.y);

// Drivetrain: 1x, 46T aero chainring, 10–46 cassette with the chain on the 24T cog.
const pitchR = (teeth: number) => 0.0127 / (2 * Math.sin(Math.PI / teeth));
const COGS = [10, 11, 12, 14, 16, 18, 21, 24, 28, 32, 38, 46];
const cogZ = (i: number) => 0.0594 - i * 0.0034;
const RING_R = pitchR(46);
const RING_Z = 0.047;
const COG_R = pitchR(24);
const CHAIN_Z = cogZ(COGS.indexOf(24));
const PULLEY_R = pitchR(12);
// Rear derailleur: the upper pulley just clears the 46T cog; chain tension tips the cage forward.
const UPPER = v(REAR.x - 0.012, REAR.y - 0.124, CHAIN_Z);
const CAGE = v(Math.sin(deg(32)), -Math.cos(deg(32)));
const LOWER = along(UPPER, CAGE, 0.082);
const PIVOT = along(UPPER, CAGE, -0.034);

// ---------------------------------------------------------------------------------------------
// Textures, drawn on canvases at load: no image files.

function grayTexture(size: number, f: (x: number, y: number) => number) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const ctx = c.getContext('2d')!;
  const img = ctx.createImageData(size, size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const g = Math.max(0, Math.min(255, f(x, y) * 255));
      const i = (y * size + x) * 4;
      img.data[i] = img.data[i + 1] = img.data[i + 2] = g;
      img.data[i + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}

/** The bottle print: an abstract dark band, no logos. */
function bottleTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const x = c.getContext('2d')!;
  x.fillStyle = '#eef0f3';
  x.fillRect(0, 0, 256, 256);
  const top = (1 - 0.7) * 256;
  const h = (0.7 - 0.4) * 256;
  x.fillStyle = '#2b2f38';
  x.fillRect(0, top, 256, h);
  x.fillStyle = '#9aa1ad';
  for (let i = 0; i < 8; i++) {
    x.beginPath();
    x.moveTo(i * 32, top + h);
    x.lineTo(i * 32 + 18, top);
    x.lineTo(i * 32 + 25, top);
    x.lineTo(i * 32 + 7, top + h);
    x.fill();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}

export function bikeMaterials() {
  // Bar tape: overlapping diagonal wraps with a perforated surface.
  const tape = grayTexture(128, (x, y) => {
    const f = ((x + y) % 64) / 64;
    const hole = ((x % 8) - 3.5) ** 2 + ((y % 8) - 3.5) ** 2 < 2.5 ? -0.12 : 0;
    return (f < 0.86 ? 0.3 + 0.55 * f : 0.15) + hole;
  });
  // 2×2 twill carbon weave.
  const weave = grayTexture(64, (x, y) => {
    const warp = (Math.floor(x / 8) + Math.floor(y / 8)) % 4 < 2;
    return 0.35 + 0.4 * Math.sin(Math.PI * ((warp ? y : x) % 8) / 8);
  });
  const grip = grayTexture(64, (x, y) => {
    const d = Math.abs(((x + y) % 16) - 8) + Math.abs(((x - y + 64) % 16) - 8);
    return d < 6 ? 0.7 : 0.4;
  });
  const noise = grayTexture(128, () => 0.4 + Math.random() * 0.2);

  const coat = { clearcoat: 1, clearcoatRoughness: 0.035 };
  return {
    paint: new THREE.MeshPhysicalMaterial({ color: 0xcdb7b4, roughness: 0.42, metalness: 0.12, sheen: 0.25, sheenColor: 0xfff0ec, sheenRoughness: 0.5, ...coat }),
    paintDark: new THREE.MeshPhysicalMaterial({ color: 0x806574, roughness: 0.42, metalness: 0.15, ...coat }),
    carbon: new THREE.MeshPhysicalMaterial({ color: 0x141518, roughness: 0.42, metalness: 0.05, bumpMap: weave, bumpScale: 0.6, clearcoat: 0.9, clearcoatRoughness: 0.08 }),
    satin: new THREE.MeshStandardMaterial({ color: 0x131417, roughness: 0.5, metalness: 0.25 }),
    anodized: new THREE.MeshStandardMaterial({ color: 0x1c1d21, roughness: 0.35, metalness: 0.7 }),
    tape: new THREE.MeshStandardMaterial({ color: 0x17181b, roughness: 0.8, bumpMap: tape, bumpScale: 1.2 }),
    hood: new THREE.MeshStandardMaterial({ color: 0x141518, roughness: 0.62, bumpMap: grip, bumpScale: 0.6 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x1c1c1e, roughness: 0.9, bumpMap: noise, bumpScale: 0.8 }),
    hose: new THREE.MeshPhysicalMaterial({ color: 0x0e0f11, roughness: 0.25, clearcoat: 0.6 }),
    steel: new THREE.MeshStandardMaterial({ color: 0xd2d5da, roughness: 0.28, metalness: 1 }),
    alloy: new THREE.MeshStandardMaterial({ color: 0xbfc3c9, roughness: 0.38, metalness: 1 }),
    graphite: new THREE.MeshStandardMaterial({ color: 0x3b3e45, roughness: 0.4, metalness: 0.8 }),
    saddle: new THREE.MeshPhysicalMaterial({ color: 0x141518, roughness: 0.6, bumpMap: noise, bumpScale: 0.4, clearcoat: 0.15 }),
    bottle: new THREE.MeshPhysicalMaterial({ map: bottleTexture(), roughness: 0.45, clearcoat: 0.35 }),
    cap: new THREE.MeshPhysicalMaterial({ color: 0xf4f5f6, roughness: 0.35, clearcoat: 0.4 }),
    red: new THREE.MeshStandardMaterial({ color: 0xd8262b, roughness: 0.4 }),
  };
}
export type BikeMats = ReturnType<typeof bikeMaterials>;

// ---------------------------------------------------------------------------------------------
// Geometry helpers.

interface SweepOptions {
  /** Radius along the length, t = 0..1 over the whole curve. */
  r: (t: number) => number;
  /** Width ÷ height of the cross-section (1 = round). Width points along +z ("lateral"). */
  aspect?: (t: number) => number;
  /** Build only part of the curve. */
  from?: number;
  to?: number;
  /** 'plane' orients the section by +z (frame tubes); 'frenet' follows the curve (bars, hoses). */
  frame?: 'plane' | 'frenet';
  seg?: number;
  radial?: number;
  caps?: boolean;
  /** Metres per texture tile along the length. */
  tile?: number;
}

/** A tube swept along a curve, with an elliptical cross-section whose size can vary. */
function sweep(curve: THREE.Curve<THREE.Vector3>, o: SweepOptions) {
  const seg = o.seg ?? 48;
  const radial = o.radial ?? 24;
  const t0 = o.from ?? 0;
  const t1 = o.to ?? 1;
  const tile = o.tile ?? 0.02;
  const len = curve.getLength() * (t1 - t0);
  const frenetSeg = Math.max(8, Math.round(seg / (t1 - t0)));
  const frames = o.frame === 'frenet' ? curve.computeFrenetFrames(frenetSeg, false) : null;
  const pos: number[] = [];
  const nor: number[] = [];
  const uv: number[] = [];
  const idx: number[] = [];
  const P = new THREE.Vector3();
  const T = new THREE.Vector3();
  const N1 = new THREE.Vector3();
  const N2 = new THREE.Vector3();
  const q = new THREE.Vector3();
  const n = new THREE.Vector3();
  const Z = new THREE.Vector3(0, 0, 1);
  const ends: { P: THREE.Vector3; T: THREE.Vector3; ring: number }[] = [];
  let around = 1;
  for (let i = 0; i <= seg; i++) {
    const t = t0 + (t1 - t0) * (i / seg);
    curve.getPointAt(t, P);
    curve.getTangentAt(t, T);
    if (frames) {
      const k = Math.round(t * frenetSeg);
      N1.copy(frames.normals[k]);
      N2.copy(frames.binormals[k]);
    } else {
      N1.copy(Z).addScaledVector(T, -T.z);
      if (N1.lengthSq() < 1e-6) N1.set(0, 1, 0).addScaledVector(T, -T.y);
      N1.normalize();
      N2.crossVectors(T, N1).normalize();
    }
    const r = o.r(t);
    const k = o.aspect ? o.aspect(t) : 1;
    const a = r * Math.sqrt(k);
    const b = r / Math.sqrt(k);
    if (i === 0) around = Math.max(1, Math.round((Math.PI * (a + b)) / tile));
    if (i === 0 || i === seg) ends.push({ P: P.clone(), T: T.clone(), ring: pos.length / 3 });
    for (let j = 0; j <= radial; j++) {
      const th = (j / radial) * TAU;
      const c = Math.cos(th);
      const s = Math.sin(th);
      q.copy(P).addScaledVector(N1, c * a).addScaledVector(N2, s * b);
      n.copy(N1).multiplyScalar(c / a).addScaledVector(N2, s / b).normalize();
      pos.push(q.x, q.y, q.z);
      nor.push(n.x, n.y, n.z);
      uv.push((len * i) / seg / tile, (j / radial) * around);
    }
  }
  for (let i = 0; i < seg; i++) {
    for (let j = 0; j < radial; j++) {
      const a = i * (radial + 1) + j;
      const b = a + radial + 1;
      idx.push(a, a + 1, b, a + 1, b + 1, b);
    }
  }
  if (o.caps) {
    ends.forEach(({ P: c, T: t, ring }, e) => {
      const centre = pos.length / 3;
      const sign = e === 0 ? -1 : 1;
      pos.push(c.x, c.y, c.z);
      nor.push(t.x * sign, t.y * sign, t.z * sign);
      uv.push(0, 0);
      for (let j = 0; j <= radial; j++) {
        pos.push(pos[(ring + j) * 3], pos[(ring + j) * 3 + 1], pos[(ring + j) * 3 + 2]);
        nor.push(t.x * sign, t.y * sign, t.z * sign);
        uv.push(0, 0);
      }
      for (let j = 0; j < radial; j++) {
        if (sign > 0) idx.push(centre, centre + 1 + j, centre + 2 + j);
        else idx.push(centre, centre + 2 + j, centre + 1 + j);
      }
    });
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  return g;
}

/** Radius that runs r0 → r1 and swells by k0/k1 near each end, like a carbon tube junction. */
const flare = (r0: number, r1: number, len: number, k0 = 0, k1 = 0, reach = 0.035) => (t: number) =>
  (r0 + (r1 - r0) * t) * (1 + k0 * Math.exp(-(t * len) / reach) + k1 * Math.exp(-((1 - t) * len) / reach));

const line = (a: THREE.Vector3, b: THREE.Vector3) => new THREE.LineCurve3(a, b);
const spline = (pts: THREE.Vector3[], closed = false) => new THREE.CatmullRomCurve3(pts, closed, 'centripetal');

/** A profile (radius, height) spun around the wheel axis (z). */
function lathe(points: [number, number][], seg = 96) {
  return new THREE.LatheGeometry(points.map(([r, h]) => new THREE.Vector2(r, h)), seg).rotateX(Math.PI / 2);
}

/** A flat shape extruded along z, centred on z = 0. */
function extrude(shape: THREE.Shape, depth: number, bevel = 0, curveSegments = 24) {
  return new THREE.ExtrudeGeometry(shape, {
    depth, curveSegments, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 2,
  }).translate(0, 0, -depth / 2);
}

/** A sprocket outline: trapezoid teeth around the pitch circle, with an optional centre hole. */
function gear(teeth: number, r: number, hole = 0) {
  const s = new THREE.Shape();
  const tip = r + 0.0032;
  const root = r - 0.0035;
  const step = TAU / teeth;
  for (let i = 0; i < teeth; i++) {
    const a = i * step;
    ([[root, a - step * 0.32], [tip, a - step * 0.12], [tip, a + step * 0.12], [root, a + step * 0.32]] as const).forEach(([rr, ang], k) => {
      if (i === 0 && k === 0) s.moveTo(Math.cos(ang) * rr, Math.sin(ang) * rr);
      else s.lineTo(Math.cos(ang) * rr, Math.sin(ang) * rr);
    });
  }
  s.closePath();
  if (hole) s.holes.push(new THREE.Path().absarc(0, 0, Math.min(hole, root - 0.002), 0, TAU, true));
  return s;
}

/** A stadium shape around two circle centres (derailleur cage plates). */
function capsule(a: THREE.Vector2, b: THREE.Vector2, r: number) {
  const th = Math.atan2(b.y - a.y, b.x - a.x);
  const s = new THREE.Shape();
  s.moveTo(a.x + Math.cos(th + Math.PI / 2) * r, a.y + Math.sin(th + Math.PI / 2) * r);
  s.lineTo(b.x + Math.cos(th + Math.PI / 2) * r, b.y + Math.sin(th + Math.PI / 2) * r);
  s.absarc(b.x, b.y, r, th + Math.PI / 2, th - Math.PI / 2, true);
  s.lineTo(a.x + Math.cos(th - Math.PI / 2) * r, a.y + Math.sin(th - Math.PI / 2) * r);
  s.absarc(a.x, a.y, r, th - Math.PI / 2, th + Math.PI / 2 - TAU, true);
  return s;
}

/** Copies of one geometry placed by a list of matrices, merged into a single mesh. */
function scatter(base: THREE.BufferGeometry, mats: THREE.Matrix4[], mat: THREE.Material) {
  const parts = mats.map((m) => base.clone().applyMatrix4(m));
  const out = mesh(mergeGeometries(parts), mat);
  parts.forEach((p) => p.dispose());
  base.dispose();
  return out;
}

/** A cylinder between two points, as a mesh. */
function rod(a: THREE.Vector3, b: THREE.Vector3, r: number, mat: THREE.Material, seg = 16) {
  const dir = b.clone().sub(a);
  const m = mesh(new THREE.CylinderGeometry(r, r, dir.length(), seg), mat);
  m.position.copy(a).addScaledVector(dir, 0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  return m;
}

/** A rounded box between two points, its long side along a → b. */
function bar(a: THREE.Vector3, b: THREE.Vector3, w: number, d: number, mat: THREE.Material, round = 0.003) {
  const dir = b.clone().sub(a);
  const m = mesh(new RoundedBoxGeometry(dir.length(), w, d, 2, round), mat);
  m.position.copy(a).addScaledVector(dir, 0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(1, 0, 0), dir.normalize());
  return m;
}

/**
 * A body lofted through side-view stations [x, bottom y, top y, half width], with rounded-box
 * sections and smooth curves between stations (lever hoods). The rear end is capped.
 */
function loft(st: number[][], seg = 72, radial = 36, tile = 0.012) {
  const m = st.length - 1;
  const at = (u: number, c: number) => {
    const i = Math.min(Math.floor(u), m - 1);
    const t = u - i;
    const p0 = st[Math.max(i - 1, 0)][c], p1 = st[i][c], p2 = st[i + 1][c], p3 = st[Math.min(i + 2, m)][c];
    return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t * t * t);
  };
  const e = 0.75; // superellipse exponent: between a box (0) and an ellipse (1)
  const pos: number[] = [];
  const uv: number[] = [];
  const idx: number[] = [];
  let len = 0;
  let last: [number, number] | null = null;
  for (let i = 0; i <= seg; i++) {
    const u = (i / seg) * m;
    const x = at(u, 0), lo = at(u, 1), hi = at(u, 2), w = Math.max(at(u, 3), 1e-4);
    const cy = (lo + hi) / 2, h = Math.max((hi - lo) / 2, 1e-4);
    if (last) len += Math.hypot(x - last[0], cy - last[1]);
    last = [x, cy];
    for (let j = 0; j <= radial; j++) {
      const th = -Math.PI / 2 + (j / radial) * TAU; // seam along the underside
      const c = Math.cos(th), s = Math.sin(th);
      pos.push(x, cy + h * Math.sign(s) * Math.abs(s) ** e, w * Math.sign(c) * Math.abs(c) ** e);
      uv.push(len / tile, (j / radial) * Math.round((Math.PI * (w + h)) / tile));
    }
  }
  for (let i = 0; i < seg; i++) {
    for (let j = 0; j < radial; j++) {
      const a = i * (radial + 1) + j;
      const b = a + radial + 1;
      idx.push(a, b, a + 1, a + 1, b, b + 1);
    }
  }
  const centre = pos.length / 3;
  pos.push(st[0][0], (st[0][1] + st[0][2]) / 2, 0);
  uv.push(0, 0);
  for (let j = 0; j < radial; j++) idx.push(centre, j, j + 1);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  // Close the shading seam where each ring meets itself.
  const n = g.attributes.normal;
  const a = new THREE.Vector3();
  for (let i = 0; i <= seg; i++) {
    const j0 = i * (radial + 1), j1 = j0 + radial;
    a.fromBufferAttribute(n, j0).add(new THREE.Vector3().fromBufferAttribute(n, j1)).normalize();
    n.setXYZ(j0, a.x, a.y, a.z);
    n.setXYZ(j1, a.x, a.y, a.z);
  }
  return g;
}

// Molded carbon: tubes become distance-field shapes, blended at the joints, meshed every 3 mm.
const MOLD_STEP = 0.003;
const MOLD_BLEND = 0.005;

/** Tapered capsules following a curve between t0 and t1, for a curved tube in a molded part. */
function conesAlong(curve: THREE.Curve<THREE.Vector3>, r: (t: number) => number, t0: number, t1: number, n: number, aspect = 1): Prim[] {
  const out: Prim[] = [];
  for (let i = 0; i < n; i++) {
    const a = t0 + ((t1 - t0) * i) / n, b = t0 + ((t1 - t0) * (i + 1)) / n;
    out.push(roundCone(curve.getPointAt(a), curve.getPointAt(b), r(a), r(b), aspect));
  }
  return out;
}

/** A molded part's mesh. Its triangles are irregular, so the wireframe look uses stand-ins instead. */
function molded(prims: Prim[], mat: THREE.Material) {
  const m = mesh(polygonize(prims, MOLD_STEP, MOLD_BLEND), mat);
  m.userData.noEdges = true;
  return m;
}

/** A hidden swept-tube version of a molded part, drawn only by the wireframe look. */
function standIn(m: THREE.Mesh) {
  m.visible = false;
  m.castShadow = m.receiveShadow = false;
  m.userData.noSample = true;
  return m;
}

// ---------------------------------------------------------------------------------------------
// Parts.

function buildFrame(B: BikeMats) {
  const g = new THREE.Group();
  const ttRear = along(BB, SEAT_DIR, 0.47);
  const ttFront = along(HEAD_TOP, HEAD_DIR, -0.022);
  const dtFront = along(HEAD_BOT, HEAD_DIR, 0.032);
  const ssTop = along(BB, SEAT_DIR, 0.38);

  const htBot = along(HEAD_BOT, HEAD_DIR, -0.014);
  const htTop = along(HEAD_TOP, HEAD_DIR, 0.004);
  const seatBot = along(BB, SEAT_DIR, -0.01);
  const ttR = flare(0.0165, 0.019, ttRear.distanceTo(ttFront), 0.35, 0.45);
  const dtR = flare(0.031, 0.0295, BB.distanceTo(dtFront), 0.25, 0.4);
  const stR = flare(0.0175, 0.0165, 0.525, 0.6, 0.12);
  const seatstays = [-1, 1].map((s) => spline([v(ssTop.x + 0.004, ssTop.y, s * 0.012), v(ssTop.x - 0.1, ssTop.y - 0.09, s * 0.045),
    v(REAR.x + 0.06, REAR.y + 0.06, s * 0.063), v(REAR.x + 0.008, REAR.y + 0.01, s * 0.066)]));
  const ssR = (len: number) => flare(0.0105, 0.0072, len, 0.2, 0);

  // Painted front triangle, seatstays and bottom bracket as one molded piece, so each tube flows
  // into the next the way a carbon frame does. The head tube tapers 1.5" to 1 1/8".
  g.add(molded([
    cappedCone(htBot, htTop, 0.0305, 0.0235),
    roundCone(ttRear, ttFront, 0.0165, 0.019, 1.3),
    roundCone(BB, dtFront, 0.031, 0.0295, 1.15),
    cut(roundCone(seatBot, SEAT, 0.0175, 0.0165), SEAT, SEAT_DIR),
    cylinderZ(BB, 0.0235, 0.042),
    ellipsoid(v(BB.x + 0.004, BB.y + 0.004), 0.04, 0.034, 0.04),
    ...seatstays.flatMap((ss) => conesAlong(ss, ssR(ss.getLength()), 0, 1, 5, 0.85)),
  ], B.paint));
  // Stand-ins for the wireframe look.
  g.add(standIn(mesh(sweep(line(htBot, htTop), { r: (t) => 0.0305 + (0.0235 - 0.0305) * t, caps: true, seg: 8 }), B.paint)));
  g.add(standIn(mesh(sweep(line(ttRear, ttFront), { r: ttR, aspect: () => 1.3 }), B.paint)));
  g.add(standIn(mesh(sweep(line(BB, dtFront), { r: dtR, aspect: () => 1.15 }), B.paint)));
  g.add(standIn(mesh(sweep(line(seatBot, SEAT), { r: stR, seg: 32 }), B.paint)));
  for (const ss of seatstays) g.add(standIn(mesh(sweep(ss, { r: ssR(ss.getLength()), aspect: () => 0.85 }), B.paint)));
  // Black bottom bracket cups.
  for (const s of [-1, 1]) {
    const cup = cyl(0.0225, 0.006, B.satin, 'z', 40);
    cup.position.set(BB.x, BB.y, s * 0.045);
    g.add(cup);
  }

  // Black carbon chainstays, tucked inside the chainring, and the dropouts.
  for (const s of [-1, 1]) {
    const drop = v(REAR.x + 0.006, REAR.y, s * 0.066);
    const cs = spline([v(BB.x - 0.005, BB.y - 0.002, s * 0.028), v(BB.x - 0.12, BB.y + 0.01, s * 0.036), v(REAR.x + 0.12, REAR.y - 0.008, s * 0.058), drop]);
    g.add(mesh(sweep(cs, { r: flare(0.0145, 0.0085, cs.getLength(), 0.25, 0), aspect: () => 0.75, tile: 0.008 }), B.carbon));
    const dropout = mesh(new RoundedBoxGeometry(0.042, 0.04, 0.009, 3, 0.004), B.carbon, REAR.x + 0.012, REAR.y + 0.006, s * 0.066);
    dropout.rotation.z = 0.35;
    g.add(dropout);
  }
  // UDH hanger on the drive side.
  g.add(mesh(new RoundedBoxGeometry(0.024, 0.034, 0.006, 2, 0.003), B.graphite, REAR.x + 0.002, REAR.y - 0.016, 0.075));

  // Fork: the crown and painted upper blades are molded together; the darker band below.
  const crown = CROWN;
  const crownTilt = CROWN_TILT;
  const forkLeg = (s: number) => {
    const top = v(crown.x + 0.004, crown.y - 0.004, s * 0.04);
    const end = v(FRONT.x + 0.002, FRONT.y + 0.004, s * 0.054);
    const fwd = v(HEAD_FWD.x, HEAD_FWD.y);
    return spline([top, top.clone().lerp(end, 0.35).addScaledVector(fwd, 0.003).setZ(s * 0.05), top.clone().lerp(end, 0.75).addScaledVector(fwd, 0.01).setZ(s * 0.053), end]);
  };
  const legs = [-1, 1].map(forkLeg);
  const legR = flare(0.0175, 0.0105, legs[0].getLength(), 0.25, 0);
  g.add(molded([ellipsoid(crown, 0.036, 0.026, 0.062, crownTilt), ...legs.flatMap((leg) => conesAlong(leg, legR, 0, 0.53, 4, 0.7))], B.paint));
  const crownStandIn = standIn(mesh(new THREE.SphereGeometry(1, 24, 12), B.paint, crown.x, crown.y, 0));
  crownStandIn.scale.set(0.036, 0.026, 0.062);
  crownStandIn.rotation.z = crownTilt;
  g.add(crownStandIn);
  legs.forEach((leg, i) => {
    g.add(standIn(mesh(sweep(leg, { r: legR, aspect: () => 0.7, to: 0.5, seg: 16 }), B.paint)));
    // A hair wider than the paint above, so the colour change is a clean edge.
    g.add(mesh(sweep(leg, { r: (t) => legR(t) * 1.015, aspect: () => 0.7, from: 0.5, seg: 32, caps: true }), B.paintDark));
    g.add(mesh(new RoundedBoxGeometry(0.03, 0.032, 0.01, 2, 0.004), B.paintDark, FRONT.x + 0.004, FRONT.y + 0.004, (i * 2 - 1) * 0.055));
  });
  // Hose ports on the head tube.
  for (const s of [-1, 1]) {
    const port = mesh(new THREE.SphereGeometry(1, 16, 12), B.satin, ...along(HEAD_TOP, HEAD_DIR, -0.045).add(v(0.008, 0, s * 0.024)).toArray() as [number, number, number]);
    port.scale.set(0.007, 0.011, 0.006);
    g.add(port);
  }
  return g;
}

function buildWheel(B: BikeMats, rear: boolean) {
  const g = new THREE.Group();
  g.position.copy(rear ? REAR : FRONT);
  const R = (WHEEL_R + RIM_R) / 2;
  const ra = (WHEEL_R - RIM_R) / 2;
  const rb = 0.0245;

  // Tyre casing: an elliptical section from bead to bead, 49 mm wide.
  const prof: [number, number][] = [];
  for (let k = 0; k <= 48; k++) {
    const f = -2.35 + (4.7 * k) / 48;
    prof.push([R + ra * Math.cos(f), rb * Math.sin(f)]);
  }
  prof.push([RIM_R + 0.001, 0.0135], [RIM_R + 0.001, -0.0135], prof[0]);
  g.add(mesh(lathe(prof, 180), B.rubber));
  // Knobby gravel tread: tight centre rows, bigger shoulder knobs.
  const knobs: THREE.Matrix4[] = [];
  const n = new THREE.Vector3();
  const t = new THREE.Vector3();
  const b = new THREE.Vector3();
  const p = new THREE.Vector3();
  const rows = [[0.17, 0.0065, 0.0045, 0], [-0.17, 0.0065, 0.0045, 0.5], [0.62, 0.0072, 0.0055, 0.25], [-0.62, 0.0072, 0.0055, 0.75], [1.08, 0.0082, 0.0062, 0], [-1.08, 0.0082, 0.0062, 0.5]];
  for (const [phi, len, wid, phase] of rows) {
    const nr = Math.cos(phi) / ra;
    const nz = Math.sin(phi) / rb;
    const nl = Math.hypot(nr, nz);
    for (let i = 0; i < 120; i++) {
      const a = ((i + phase) / 120) * TAU;
      n.set((Math.cos(a) * nr) / nl, (Math.sin(a) * nr) / nl, nz / nl);
      p.set(Math.cos(a) * (R + ra * Math.cos(phi)), Math.sin(a) * (R + ra * Math.cos(phi)), rb * Math.sin(phi)).addScaledVector(n, 0.0012);
      t.set(-Math.sin(a), Math.cos(a), 0);
      b.crossVectors(t, n);
      knobs.push(new THREE.Matrix4().makeBasis(t, n, b).scale(v(len, 0.003, wid)).setPosition(p));
    }
  }
  const tread = scatter(new THREE.BoxGeometry(1, 1, 1), knobs, B.rubber);
  tread.userData.noEdges = true;
  g.add(tread);

  // Hookless carbon rim, 32 mm deep, with spoke nipples, a valve and small red decals.
  g.add(mesh(lathe([[RIM_R + 0.003, 0.0152], [RIM_R - 0.004, 0.0158], [RIM_R - 0.016, 0.0145], [RIM_R - 0.026, 0.0105], [RIM_R - 0.031, 0.004],
    [RIM_R - 0.032, 0], [RIM_R - 0.031, -0.004], [RIM_R - 0.026, -0.0105], [RIM_R - 0.016, -0.0145], [RIM_R - 0.004, -0.0158], [RIM_R + 0.003, -0.0152],
    [RIM_R + 0.003, 0.0152]], 160), B.carbon));
  const radial = (a: number, r: number, z = 0) => new THREE.Matrix4().compose(v(Math.cos(a) * r, Math.sin(a) * r, z),
    new THREE.Quaternion().setFromUnitVectors(v(0, 1), v(Math.cos(a), Math.sin(a))), v(1, 1, 1));
  g.add(scatter(new THREE.CylinderGeometry(0.0016, 0.0019, 0.009, 8), Array.from({ length: 24 }, (_, i) => radial((i / 24) * TAU, RIM_R - 0.034)), B.anodized));
  const valve = new THREE.Group();
  valve.add(mesh(new THREE.CylinderGeometry(0.0028, 0.0028, 0.018, 12), B.steel, 0, -0.004, 0), mesh(new THREE.CylinderGeometry(0.0045, 0.0045, 0.003, 12), B.anodized, 0, 0.004, 0));
  valve.position.set(Math.cos(1.1) * (RIM_R - 0.036), Math.sin(1.1) * (RIM_R - 0.036), 0);
  valve.rotation.z = 1.1 - Math.PI / 2;
  g.add(valve);
  for (const z of [-0.0159, 0.0159]) g.add(mesh(new THREE.BoxGeometry(0.03, 0.008, 0.0004), B.red, 0, -(RIM_R - 0.01), z));

  // Hub with straight-pull flanges, thru-axle and lever.
  const half = rear ? 0.071 : 0.05;
  const [f0, f1] = rear ? [-0.034, 0.02] : [-0.032, 0.032];
  g.add(mesh(lathe([[0.009, -half], [0.016, -half], [0.017, -half + 0.008], [0.016, f0 - 0.006], [0.0265, f0 - 0.002], [0.0265, f0 + 0.002],
    [0.017, f0 + 0.006], [0.0155, (f0 + f1) / 2], [0.017, f1 - 0.006], [0.0265, f1 - 0.002], [0.0265, f1 + 0.002], [0.016, f1 + 0.006],
    [0.017, half - 0.008], [0.016, half], [0.009, half]], 48), B.anodized));
  g.add(cyl(0.0085, half * 2 + 0.03, B.satin, 'z', 16));
  g.add(mesh(new RoundedBoxGeometry(0.052, 0.009, 0.006, 2, 0.003), B.satin, 0.02, 0, -(half + 0.017)));

  // 24 bladed black spokes, two-cross.
  const spokes: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * TAU;
    const lead = (i % 4 < 2 ? 1 : -1) * 0.42;
    const z = i % 2 ? f1 : f0;
    const hub = v(Math.cos(a + lead) * 0.0255, Math.sin(a + lead) * 0.0255, z);
    const rimPt = v(Math.cos(a) * (RIM_R - 0.033), Math.sin(a) * (RIM_R - 0.033), z * 0.06);
    spokes.push(sweep(line(hub, rimPt), { r: () => 0.0011, aspect: () => 0.45, seg: 1, radial: 6, frame: 'frenet' }));
  }
  g.add(mesh(mergeGeometries(spokes), B.satin));
  spokes.forEach((sp) => sp.dispose());

  // Disc rotor (non-drive side): drilled braking ring on a six-arm spider.
  const rz = -(half - 0.012);
  const ring = new THREE.Shape().absarc(0, 0, 0.08, 0, TAU, false);
  ring.holes.push(new THREE.Path().absarc(0, 0, 0.061, 0, TAU, true));
  for (let k = 0; k < 30; k++) {
    const a = (k / 30) * TAU;
    const r = k % 2 ? 0.0735 : 0.0675;
    ring.holes.push(new THREE.Path().absarc(Math.cos(a) * r, Math.sin(a) * r, 0.0024, 0, TAU, true));
  }
  const disc = mesh(extrude(ring, 0.0018, 0, 12), B.steel);
  disc.position.z = rz;
  const spider = new THREE.Shape();
  for (let k = 0; k < 6; k++) {
    const a = (k / 6) * TAU;
    ([[0.024, a - 0.42], [0.058, a - 0.1], [0.064, a - 0.06], [0.064, a + 0.06], [0.058, a + 0.1], [0.024, a + 0.42]] as const).forEach(([r, ang], i) => {
      if (k === 0 && i === 0) spider.moveTo(Math.cos(ang) * r, Math.sin(ang) * r);
      else spider.lineTo(Math.cos(ang) * r, Math.sin(ang) * r);
    });
  }
  spider.closePath();
  spider.holes.push(new THREE.Path().absarc(0, 0, 0.0135, 0, TAU, true));
  const arms = mesh(extrude(spider, 0.0028), B.anodized);
  arms.position.z = rz;
  g.add(disc, arms);

  // 12-speed 10–46 cassette on the freehub.
  if (rear) {
    const body = cyl(0.0155, 0.042, B.graphite, 'z', 24);
    body.position.z = 0.041;
    g.add(body);
    COGS.forEach((teeth, i) => {
      const cog = mesh(extrude(gear(teeth, pitchR(teeth), 0.016), 0.0016, 0, 6), B.steel);
      cog.position.z = cogZ(i);
      g.add(cog);
    });
    const lockring = cyl(0.017, 0.004, B.graphite, 'z', 24);
    lockring.position.z = 0.062;
    g.add(lockring);
  }
  return g;
}

function buildCockpit(B: BikeMats) {
  const g = new THREE.Group();
  const c = CLAMP;
  // Headset cover, spacers, stem with bolts, top cap.
  const cover = mesh(new THREE.CylinderGeometry(0.0195, 0.0262, 0.01, 40), B.satin);
  cover.position.copy(along(HEAD_TOP, HEAD_DIR, 0.009));
  cover.quaternion.setFromUnitVectors(v(0, 1), HEAD_DIR);
  g.add(cover);
  for (const [a, b] of [[0.014, 0.0235], [0.0245, 0.0275]]) g.add(rod(along(HEAD_TOP, HEAD_DIR, a), along(HEAD_TOP, HEAD_DIR, b), 0.0185, B.satin, 40));
  g.add(rod(along(STEM, HEAD_DIR, -0.021), along(STEM, HEAD_DIR, 0.021), 0.0205, B.satin, 40));
  g.add(rod(along(STEM, HEAD_DIR, 0.021), along(STEM, HEAD_DIR, 0.025), 0.0175, B.satin, 40));
  for (const k of [-0.009, 0.009]) {
    const bolt = cyl(0.0034, 0.043, B.steel, 'z', 12);
    bolt.position.copy(along(STEM, HEAD_DIR, k)).addScaledVector(HEAD_FWD, -0.019);
    g.add(bolt);
  }
  g.add(mesh(sweep(line(STEM, c), { r: flare(0.0165, 0.0155, STEM.distanceTo(c), 0.15, 0.12), aspect: () => 0.8, seg: 12 }), B.satin));
  const face = mesh(lathe([[0.0, -0.022], [0.0212, -0.022], [0.0212, 0.022], [0.0, 0.022]], 32), B.satin, c.x, c.y, 0);
  g.add(face);
  for (const [dy, dz] of [[0.012, -0.016], [0.012, 0.016], [-0.012, -0.016], [-0.012, 0.016]]) {
    const bolt = cyl(0.003, 0.008, B.steel, 'x', 12);
    bolt.position.set(c.x + 0.021, c.y + dy, dz);
    g.add(bolt);
  }

  // Flared drop bars: bare carbon by the stem, black tape out to the ends.
  g.add(mesh(sweep(line(v(c.x, c.y, -0.045), v(c.x, c.y, 0.045)), { r: () => 0.0159, frame: 'frenet', seg: 4 }), B.carbon));
  for (const s of [-1, 1]) {
    const curve = spline([
      v(c.x, c.y, s * 0.04), v(c.x + 0.002, c.y, s * 0.12), v(c.x + 0.012, c.y - 0.001, s * 0.19), v(c.x + 0.045, c.y - 0.004, s * 0.205),
      v(c.x + 0.075, c.y - 0.012, s * 0.212), v(c.x + 0.092, c.y - 0.04, s * 0.217), v(c.x + 0.088, c.y - 0.08, s * 0.224),
      v(c.x + 0.062, c.y - 0.115, s * 0.233), v(c.x + 0.02, c.y - 0.13, s * 0.242), v(c.x - 0.035, c.y - 0.133, s * 0.25),
    ]);
    g.add(mesh(sweep(curve, { r: (t) => 0.0159 - 0.0035 * smooth(t, 0, 0.1), to: 0.12, frame: 'frenet', seg: 12 }), B.carbon));
    g.add(mesh(sweep(curve, { r: () => 0.0146, from: 0.12, frame: 'frenet', seg: 120, caps: true, tile: 0.025 }), B.tape));
    g.add(mesh(sweep(curve, { r: () => 0.0151, from: 0.115, to: 0.13, frame: 'frenet', seg: 4 }), B.hose));

    // SRAM-style hood: clamped on the bend, a deep lever body under the grip, rising to a rounded
    // peak out front. Stations are [x, bottom, top, half width] from the stem clamp.
    g.add(mesh(loft([
      [0.042, -0.02, 0.0115, 0.016], [0.058, -0.025, 0.014, 0.0165], [0.075, -0.031, 0.016, 0.0163], [0.092, -0.03, 0.0185, 0.0157],
      [0.106, -0.024, 0.022, 0.0148], [0.118, -0.013, 0.0265, 0.0136], [0.127, -0.001, 0.0315, 0.0122], [0.133, 0.011, 0.035, 0.0104],
      [0.137, 0.022, 0.0358, 0.0082], [0.139, 0.029, 0.0335, 0.004],
    ]), B.hood, c.x, c.y, s * 0.211));
    // Brushed brake lever, wider than it is deep, hanging in front of the drop; shift paddle behind.
    const blade = spline([v(c.x + 0.113, c.y - 0.008, s * 0.211), v(c.x + 0.122, c.y - 0.03, s * 0.212), v(c.x + 0.122, c.y - 0.062, s * 0.215),
      v(c.x + 0.113, c.y - 0.095, s * 0.219), v(c.x + 0.099, c.y - 0.12, s * 0.223), v(c.x + 0.086, c.y - 0.132, s * 0.225)]);
    g.add(mesh(sweep(blade, { r: (t) => 0.0058 - 0.0016 * t, aspect: () => 1.45, seg: 40, caps: true }), B.alloy));
    const paddle = mesh(new RoundedBoxGeometry(0.005, 0.03, 0.009, 2, 0.002), B.satin, c.x + 0.112, c.y - 0.05, s * 0.205);
    paddle.rotation.z = -0.15;
    g.add(paddle);
  }
  return g;
}

function buildSaddle(B: BikeMats) {
  const g = new THREE.Group();
  // Top-view outline, nose at +x: a short-nose saddle like the photo.
  const s = new THREE.Shape();
  s.moveTo(-0.115, 0);
  s.bezierCurveTo(-0.118, 0.045, -0.105, 0.072, -0.07, 0.072);
  s.bezierCurveTo(-0.03, 0.072, 0.0, 0.05, 0.04, 0.03);
  s.bezierCurveTo(0.08, 0.02, 0.125, 0.022, 0.13, 0.0);
  s.bezierCurveTo(0.125, -0.022, 0.08, -0.02, 0.04, -0.03);
  s.bezierCurveTo(0.0, -0.05, -0.03, -0.072, -0.07, -0.072);
  s.bezierCurveTo(-0.105, -0.072, -0.118, -0.045, -0.115, 0);
  let geo: THREE.BufferGeometry = new THREE.ExtrudeGeometry(s, { depth: 0.012, bevelEnabled: true, bevelThickness: 0.007, bevelSize: 0.006, bevelSegments: 4, curveSegments: 24 });
  geo.rotateX(-Math.PI / 2);
  geo.deleteAttribute('normal');
  geo.deleteAttribute('uv');
  geo = mergeVertices(geo);
  // Tail kicks up, nose dips, sides roll off, and a relief channel down the middle.
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i);
    const y = p.getY(i);
    const z = p.getZ(i);
    const t = (x + 0.12) / 0.25;
    const top = y > 0.008 ? 1 : 0.6;
    let dy = 0.012 * (1 - t) ** 2 - 0.006 * t * t - 0.01 * (z / 0.072) ** 2 * top;
    if (y > 0.008) dy -= 0.0045 * Math.exp(-((z / 0.01) ** 2)) * smooth(t, 0.15, 0.4) * (1 - smooth(t, 0.75, 0.95));
    p.setY(i, y + dy);
  }
  geo.computeVertexNormals();
  g.add(mesh(geo, B.saddle));
  // Rails and the clamp they sit in.
  for (const w of [-1, 1]) {
    const rail = spline([v(-0.085, -0.004, w * 0.036), v(-0.06, -0.018, w * 0.03), v(0.0, -0.022, w * 0.022), v(0.06, -0.016, w * 0.016), v(0.1, -0.002, w * 0.01)]);
    g.add(mesh(sweep(rail, { r: () => 0.0035, frame: 'frenet', seg: 32, radial: 10 }), B.steel));
  }
  return g;
}

function buildSeatpost(B: BikeMats) {
  const g = new THREE.Group();
  const top = along(BB, SEAT_DIR, 0.73);
  g.add(mesh(sweep(line(along(SEAT, SEAT_DIR, -0.03), top), { r: () => 0.0136, caps: true, seg: 4, tile: 0.006 }), B.carbon));
  g.add(rod(along(SEAT, SEAT_DIR, -0.014), along(SEAT, SEAT_DIR, 0.008), 0.0188, B.satin, 40));
  const bolt = cyl(0.003, 0.045, B.steel, 'z', 12);
  bolt.position.copy(along(SEAT, SEAT_DIR, -0.003)).add(v(-0.018, -0.005));
  g.add(bolt);
  g.add(mesh(new RoundedBoxGeometry(0.055, 0.016, 0.038, 2, 0.005), B.satin, top.x + 0.004, top.y + 0.006, 0));
  for (const dx of [-0.017, 0.017]) g.add(rod(v(top.x + dx, top.y - 0.004), v(top.x + dx, top.y + 0.024), 0.0028, B.steel, 10));
  const saddle = buildSaddle(B);
  saddle.position.set(top.x, top.y + 0.034, 0);
  g.add(saddle);
  return g;
}

/** A flat-mount caliper straddling the rotor, built in a frame where +x runs along the rotor. */
function caliper(B: BikeMats, hub: THREE.Vector3, angle: number, z: number) {
  const g = new THREE.Group();
  const rc = 0.069;
  g.position.set(hub.x + Math.cos(angle) * rc, hub.y + Math.sin(angle) * rc, z);
  g.rotation.z = angle - Math.PI / 2;
  for (const side of [-1, 1]) g.add(mesh(new RoundedBoxGeometry(0.058, 0.03, 0.016, 3, 0.006), B.anodized, 0, 0, side * 0.0105));
  g.add(mesh(new RoundedBoxGeometry(0.05, 0.009, 0.038, 2, 0.004), B.anodized, 0, 0.017, 0));
  const piston = cyl(0.011, 0.006, B.graphite, 'z', 24);
  piston.position.set(0, 0, -0.021);
  g.add(piston);
  g.add(mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.012, 12), B.steel, 0.022, 0.024, 0));
  g.add(mesh(new RoundedBoxGeometry(0.044, 0.012, 0.012, 2, 0.003), B.anodized, -0.004, 0.028, 0.012));
  g.updateMatrix();
  return { group: g, fitting: v(0.022, 0.03, 0).applyMatrix4(g.matrix) };
}

/** A brake hose: glossy black, following a few points. */
const hose = (B: BikeMats, pts: THREE.Vector3[]) => mesh(sweep(spline(pts), { r: () => 0.0025, frame: 'frenet', seg: 64, radial: 8 }), B.hose);

function buildBrakes(B: BikeMats) {
  const g = new THREE.Group();
  const front = caliper(B, FRONT, deg(145), -0.038);
  const rear = caliper(B, REAR, deg(22), -0.059);
  g.add(front.group, rear.group);
  const c = CLAMP;
  // Front (left lever): out of the tape, loops forward and down into a port on top of the fork
  // crown; it runs inside the fork from there.
  const port = CROWN.clone().addScaledVector(HEAD_DIR, 0.017).addScaledVector(HEAD_FWD, 0.01).setZ(-0.038);
  g.add(hose(B, [v(c.x + 0.01, c.y - 0.013, -0.055), v(c.x + 0.06, c.y - 0.075, -0.05), v(HEAD_TOP.x + 0.07, HEAD_TOP.y - 0.1, -0.045),
    port.clone().addScaledVector(HEAD_DIR, 0.04).addScaledVector(HEAD_FWD, 0.012), port, along(port, HEAD_DIR, -0.008)]));
  const grommet = mesh(new THREE.SphereGeometry(1, 16, 10), B.satin, port.x, port.y, port.z);
  grommet.scale.set(0.0065, 0.0032, 0.0055);
  grommet.rotation.z = CROWN_TILT;
  g.add(grommet);
  // Rear (right lever): loops forward into the head tube port, reappears at the left chainstay.
  g.add(hose(B, [v(c.x + 0.01, c.y - 0.013, 0.055), v(c.x + 0.06, c.y - 0.08, 0.05), v(HEAD_TOP.x + 0.04, HEAD_TOP.y - 0.06, 0.036),
    along(HEAD_TOP, HEAD_DIR, -0.045).add(v(0.008, 0, 0.026))]));
  g.add(hose(B, [v(REAR.x + 0.13, REAR.y - 0.004, -0.05), v(REAR.x + 0.1, REAR.y + 0.01, -0.062), rear.fitting]));
  return g;
}

/** A bottle in a wire cage. The bottle stands on +y; `side` is the local x side facing the frame. */
function buildBottle(B: BikeMats, side: 1 | -1) {
  const g = new THREE.Group();
  const body: [number, number][] = [[0, 0], [0.03, 0.001], [0.0355, 0.005], [0.037, 0.014], [0.037, 0.06], [0.0345, 0.085], [0.0345, 0.115],
    [0.037, 0.14], [0.037, 0.172], [0.034, 0.188], [0.026, 0.198], [0.02, 0.2]];
  g.add(mesh(new THREE.LatheGeometry(body.map(([x, y]) => new THREE.Vector2(x, y)), 48), B.bottle));
  const cap: [number, number][] = [[0, 0.197], [0.0205, 0.197], [0.021, 0.213], [0.019, 0.217], [0.011, 0.219], [0.0105, 0.231], [0.008, 0.235], [0, 0.235]];
  g.add(mesh(new THREE.LatheGeometry(cap.map(([x, y]) => new THREE.Vector2(x, y)), 32), B.cap));
  // Cage: two rails bolted to the frame, two arms that wrap the bottle, a cup at the bottom.
  const at = (phi: number, y: number, r = 0.0395) => v(side * Math.cos(phi) * r, y, Math.sin(phi) * r);
  for (const z of [-0.011, 0.011]) g.add(mesh(sweep(line(v(side * 0.042, 0.004, z), v(side * 0.042, 0.158, z)), { r: () => 0.0022, frame: 'frenet', seg: 2, radial: 8 }), B.alloy));
  for (const w of [-1, 1]) {
    const arm = spline([at(0.3 * w, 0.157), at(1.2 * w, 0.142), at(1.9 * w, 0.112), at(1.95 * w, 0.065), at(1.25 * w, 0.032), at(0.3 * w, 0.008)]);
    g.add(mesh(sweep(arm, { r: () => 0.0022, frame: 'frenet', seg: 40, radial: 8 }), B.alloy));
  }
  const cup = mesh(new THREE.TorusGeometry(0.031, 0.0022, 8, 40), B.alloy, 0, 0.004, 0);
  cup.rotation.x = Math.PI / 2;
  g.add(cup);
  return g;
}

/** A double-sided clipless pedal (SPD style), built for the drive side: +z points outboard. */
function buildPedal(B: BikeMats) {
  const p = new THREE.Group();
  // Steel spindle out of the crank, then the body's barrel around it.
  p.add(mesh(lathe([[0, -0.042], [0.0062, -0.042], [0.0062, -0.022], [0, -0.022]], 20), B.steel));
  p.add(mesh(lathe([[0, -0.025], [0.0088, -0.025], [0.0106, -0.021], [0.0108, 0.022], [0.0092, 0.027], [0, 0.028]], 24), B.graphite));
  // Open body: a rounded frame around the barrel (top view, then stood on edge).
  const rect = (path: THREE.Path, x0: number, y0: number, x1: number, y1: number, r: number) => {
    path.moveTo(x0 + r, y0);
    path.lineTo(x1 - r, y0);
    path.quadraticCurveTo(x1, y0, x1, y0 + r);
    path.lineTo(x1, y1 - r);
    path.quadraticCurveTo(x1, y1, x1 - r, y1);
    path.lineTo(x0 + r, y1);
    path.quadraticCurveTo(x0, y1, x0, y1 - r);
    path.lineTo(x0, y0 + r);
    path.quadraticCurveTo(x0, y0, x0 + r, y0);
    return path;
  };
  const body = rect(new THREE.Shape(), -0.035, -0.02, 0.035, 0.031, 0.01) as THREE.Shape;
  body.holes.push(rect(new THREE.Path(), -0.019, -0.012, 0.019, 0.023, 0.004));
  p.add(mesh(extrude(body, 0.011, 0.0025, 8).rotateX(Math.PI / 2), B.graphite));
  // Cleat retention on both faces: a wire loop at the front, a spring claw at the back.
  for (const y of [-0.0088, 0.0088]) {
    const loop = spline([v(0.024, y, -0.016), v(0.034, y, -0.013), v(0.037, y, 0.005), v(0.034, y, 0.023), v(0.024, y, 0.026)]);
    p.add(mesh(sweep(loop, { r: () => 0.0016, frame: 'frenet', seg: 24, radial: 8, caps: true }), B.steel));
    p.add(mesh(new RoundedBoxGeometry(0.007, 0.005, 0.03, 2, 0.0015), B.steel, -0.03, y, 0.005));
  }
  const bolt = cyl(0.0026, 0.022, B.steel, 'y', 10);
  bolt.position.set(-0.037, 0, 0.005);
  p.add(bolt);
  return p;
}

interface Wrap { c: THREE.Vector3; r: number; z: number; wrap: 1 | -1 }

/**
 * A closed chain line around circles given in the order the chain travels (wrap 1 = anticlockwise
 * seen from the drive side, −1 = clockwise): arcs on each circle joined by tangent lines.
 */
function beltPath(circles: Wrap[]) {
  const n = circles.length;
  // The line from one circle to the next keeps each centre on its own wrap side.
  const tangents = circles.map((A, i) => {
    const C = circles[(i + 1) % n];
    const dx = C.c.x - A.c.x, dy = C.c.y - A.c.y;
    const th = Math.atan2(dy, dx) - Math.asin((C.wrap * C.r - A.wrap * A.r) / Math.hypot(dx, dy));
    const nx = -Math.sin(th), ny = Math.cos(th);
    return [v(A.c.x - A.wrap * A.r * nx, A.c.y - A.wrap * A.r * ny, A.z), v(C.c.x - C.wrap * C.r * nx, C.c.y - C.wrap * C.r * ny, C.z)];
  });
  const segs: { len: number; at: (f: number, out: THREE.Vector3) => THREE.Vector3 }[] = [];
  circles.forEach((C, i) => {
    const arrive = tangents[(i + n - 1) % n][1];
    const [leave, next] = tangents[i];
    const a0 = Math.atan2(arrive.y - C.c.y, arrive.x - C.c.x);
    const a1 = Math.atan2(leave.y - C.c.y, leave.x - C.c.x);
    const turn = C.wrap * (((((a1 - a0) * C.wrap) % TAU) + TAU) % TAU);
    segs.push({ len: Math.abs(turn) * C.r, at: (f, out) => out.set(C.c.x + Math.cos(a0 + turn * f) * C.r, C.c.y + Math.sin(a0 + turn * f) * C.r, C.z) });
    segs.push({ len: leave.distanceTo(next), at: (f, out) => out.lerpVectors(leave, next, f) });
  });
  const length = segs.reduce((s, x) => s + x.len, 0);
  return {
    length,
    /** The point `s` metres along the path (wraps around). */
    at(s: number, out: THREE.Vector3) {
      s = ((s % length) + length) % length;
      for (const seg of segs) {
        if (s <= seg.len) return seg.at(seg.len ? s / seg.len : 0, out);
        s -= seg.len;
      }
      return segs[segs.length - 1].at(1, out);
    },
  };
}

function buildDrivetrain(B: BikeMats) {
  const g = new THREE.Group();
  // Crankset: steel teeth around a graphite aero disc, carbon arms, clipless pedals kept level.
  const crank = new THREE.Group();
  crank.position.copy(BB);
  const teeth = mesh(extrude(gear(46, RING_R, RING_R - 0.012), 0.0022, 0, 4), B.steel);
  teeth.position.z = RING_Z;
  const disc = mesh(lathe([[0, -0.002], [RING_R - 0.009, -0.002], [RING_R - 0.009, 0.0015], [RING_R - 0.02, 0.0045], [0, 0.0045]], 96), B.graphite);
  disc.position.z = RING_Z + 0.0005;
  crank.add(teeth, disc, cyl(0.0145, 0.15, B.graphite, 'z', 24));
  const boss = cyl(0.03, 0.006, B.satin, 'z', 40);
  boss.position.z = RING_Z + 0.006;
  const bolt = cyl(0.012, 0.004, B.steel, 'z', 24);
  bolt.position.z = 0.08;
  crank.add(boss, bolt);
  const pedals: THREE.Group[] = [];
  for (const s of [1, -1]) {
    const end = v(Math.cos(0.6) * 0.1725 * s, Math.sin(0.6) * 0.1725 * s, 0.078 * s);
    crank.add(mesh(sweep(line(v(0, 0, 0.07 * s), end), { r: flare(0.011, 0.008, 0.1725, 0.15, 0.35, 0.02), aspect: () => 0.47, caps: true, seg: 24, tile: 0.01 }), B.carbon));
    const pedal = buildPedal(B);
    pedal.position.copy(end);
    pedal.position.z += 0.042 * s;
    pedal.scale.z = s;
    crank.add(pedal);
    pedals.push(pedal);
  }
  g.add(crank);

  // Rear derailleur (wireless, so no cable): knuckle on the UDH hanger, a parallelogram carrying
  // the motor and battery, a waisted cage, and toothed pulleys that turn with the chain.
  const bk = v(REAR.x - 0.004, REAR.y - 0.03, 0.08);
  const pk = v(PIVOT.x, PIVOT.y, CHAIN_Z + 0.02);
  g.add(mesh(new RoundedBoxGeometry(0.026, 0.03, 0.02, 3, 0.007), B.satin, bk.x, bk.y, bk.z));
  const bBolt = cyl(0.0065, 0.004, B.alloy, 'z', 20);
  bBolt.position.copy(bk).setZ(bk.z + 0.011);
  g.add(bBolt);
  g.add(mesh(sweep(line(bk.clone().add(v(-0.006, -0.004, 0.006)), pk.clone().add(v(-0.003, 0, 0.012))), { r: () => 0.0085, aspect: () => 0.4, caps: true, seg: 4 }), B.satin));
  g.add(mesh(sweep(line(bk.clone().add(v(0.008, 0.004, -0.004)), pk.clone().add(v(0.01, 0.008, 0.002))), { r: () => 0.0065, aspect: () => 0.5, caps: true, seg: 4 }), B.graphite));
  const linkAngle = Math.atan2(pk.y - bk.y, pk.x - bk.x);
  const rearUp = v(Math.sin(linkAngle), -Math.cos(linkAngle)); // square to the links, toward the back
  const motor = mesh(new RoundedBoxGeometry(0.04, 0.03, 0.028, 3, 0.009), B.satin, ...bk.clone().lerp(pk, 0.35).toArray() as [number, number, number]);
  motor.rotation.z = linkAngle;
  const battery = mesh(new RoundedBoxGeometry(0.044, 0.022, 0.014, 3, 0.005), B.hose, ...bk.clone().lerp(pk, 0.45).addScaledVector(rearUp, 0.017).setZ(0.077).toArray() as [number, number, number]);
  battery.rotation.z = linkAngle;
  g.add(motor, battery);
  const knuckle = cyl(0.0125, 0.02, B.satin, 'z', 32);
  knuckle.position.copy(pk).setZ(CHAIN_Z + 0.019);
  const knuckleCap = cyl(0.008, 0.003, B.alloy, 'z', 24);
  knuckleCap.position.copy(pk).setZ(CHAIN_Z + 0.03);
  g.add(knuckle, knuckleCap);
  // Cage: a waisted outer plate that reaches up to the pivot, a plain inner plate.
  const perp = v(-CAGE.y, CAGE.x);
  const cagePt = ([s, q]: number[]) => along(along(UPPER, CAGE, s), perp, q).setZ(0);
  const outline = spline([[-0.047, 0], [-0.038, 0.012], [-0.012, 0.0175], [0, 0.019], [0.02, 0.0175], [0.042, 0.0155], [0.064, 0.018], [0.082, 0.0195],
    [0.1, 0.006], [0.098, -0.009], [0.082, -0.0195], [0.064, -0.018], [0.042, -0.0155], [0.02, -0.0165], [0, -0.019], [-0.012, -0.0175], [-0.038, -0.012]].map(cagePt), true);
  const outerPlate = mesh(extrude(new THREE.Shape(outline.getSpacedPoints(120).slice(0, -1).map((p) => new THREE.Vector2(p.x, p.y))), 0.0018, 0.0006, 16), B.alloy);
  outerPlate.position.z = CHAIN_Z + 0.0078;
  const innerPlate = mesh(extrude(capsule(new THREE.Vector2(UPPER.x, UPPER.y), new THREE.Vector2(LOWER.x, LOWER.y), 0.0175), 0.0018, 0.0006, 16), B.satin);
  innerPlate.position.z = CHAIN_Z - 0.0078;
  g.add(outerPlate, innerPlate);
  const pulleys = [UPPER, LOWER].map((p) => {
    const shape = gear(12, PULLEY_R, 0.0045);
    for (let i = 0; i < 5; i++) shape.holes.push(new THREE.Path().absarc(Math.cos((i / 5) * TAU) * 0.0125, Math.sin((i / 5) * TAU) * 0.0125, 0.0035, 0, TAU, true));
    const pulley = mesh(extrude(shape, 0.005, 0, 4), B.satin, p.x, p.y, p.z);
    const cap = cyl(0.0068, 0.017, B.steel, 'z', 16);
    cap.position.copy(p);
    g.add(pulley, cap);
    return pulley;
  });

  // Chain: links ride a belt path around the ring, the lower and upper pulleys and the cog, in the
  // direction the chain travels, and move along it as the cranks turn.
  const path = beltPath([
    { c: BB, r: RING_R, z: RING_Z, wrap: -1 },
    { c: LOWER, r: PULLEY_R, z: CHAIN_Z, wrap: -1 },
    { c: UPPER, r: PULLEY_R, z: CHAIN_Z, wrap: 1 },
    { c: REAR, r: COG_R, z: CHAIN_Z, wrap: -1 },
  ]);
  const links = 2 * Math.round(path.length / 0.0254);
  const pitch = path.length / links;
  const plateShape = capsule(new THREE.Vector2(-0.00635, 0), new THREE.Vector2(0.00635, 0), 0.0042);
  const plates = new THREE.InstancedMesh(extrude(plateShape, 0.0009, 0, 4), B.steel, 2 * links);
  const rollers = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.0038, 0.0038, 0.0052, 10).rotateX(Math.PI / 2), B.graphite, links);
  const pins = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.0019, 0.0019, 0.0102, 8).rotateX(Math.PI / 2), B.steel, links);
  for (const m of [plates, rollers, pins]) {
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false; // instances move, so the stored bounds go stale
    m.userData.noEdges = m.userData.noSample = true; // the scene samples the chain from its path
    g.add(m);
  }
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const mid = new THREE.Vector3();
  const q = new THREE.Quaternion();
  const still = new THREE.Quaternion();
  const one = new THREE.Vector3(1, 1, 1);
  const m4 = new THREE.Matrix4();
  const Z = v(0, 0, 1);
  let travel = 0;
  const place = () => {
    for (let k = 0; k < links; k++) {
      path.at(k * pitch + travel, a);
      path.at((k + 1) * pitch + travel, b);
      q.setFromAxisAngle(Z, Math.atan2(b.y - a.y, b.x - a.x));
      const off = k % 2 ? 0.0043 : 0.003; // outer links sit outside the inner ones
      mid.addVectors(a, b).multiplyScalar(0.5);
      const z = mid.z;
      plates.setMatrixAt(2 * k, m4.compose(mid.setZ(z - off), q, one));
      plates.setMatrixAt(2 * k + 1, m4.compose(mid.setZ(z + off), q, one));
      rollers.setMatrixAt(k, m4.compose(a, still, one));
      pins.setMatrixAt(k, m4.compose(a, still, one));
    }
    plates.instanceMatrix.needsUpdate = rollers.instanceMatrix.needsUpdate = pins.instanceMatrix.needsUpdate = true;
  };
  place();
  /** Moves the chain `ds` metres along its path; the pulleys turn with it (the upper one the other way). */
  const advance = (ds: number) => {
    travel = (travel + ds) % path.length;
    pulleys[0].rotation.z += ds / PULLEY_R;
    pulleys[1].rotation.z -= ds / PULLEY_R;
    place();
  };
  return { group: g, crank, pedals, pulleys, advance, chain: { length: path.length, at: path.at, travel: () => travel } };
}

/** Soft contact shadows under the tyres and the bike, to sit it on the ground. */
function buildContactShadows() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const x = c.getContext('2d')!;
  const grad = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  grad.addColorStop(0, '#fff');
  grad.addColorStop(1, '#000');
  x.fillStyle = grad;
  x.fillRect(0, 0, 64, 64);
  const mat = new THREE.MeshBasicMaterial({ color: 0x0b0c10, alphaMap: new THREE.CanvasTexture(c), transparent: true, opacity: 0.5, depthWrite: false });
  const g = new THREE.Group();
  for (const [px, sx, sz, op] of [[REAR.x, 0.2, 0.08, 1], [FRONT.x, 0.2, 0.08, 1], [0, 1.7, 0.4, 0.35]] as const) {
    const m = mesh(new THREE.PlaneGeometry(1, 1), op < 1 ? mat.clone() : mat, px, 0.0015, 0);
    (m.material as THREE.MeshBasicMaterial).opacity *= op;
    m.scale.set(sx, sz, 1);
    m.rotation.x = -Math.PI / 2;
    m.castShadow = m.receiveShadow = false;
    m.userData.noSample = m.userData.noEdges = true;
    g.add(m);
  }
  return g;
}

export function buildBike(B: BikeMats) {
  const g = new THREE.Group();
  g.name = 'bike';
  const wheels = [buildWheel(B, true), buildWheel(B, false)];
  const frame = buildFrame(B);
  const drive = buildDrivetrain(B);
  g.add(...wheels, frame, buildCockpit(B), buildSeatpost(B), buildBrakes(B), drive.group);
  // Bottles on the down tube and the seat tube.
  const dt = along(HEAD_BOT, HEAD_DIR, 0.032).sub(BB).normalize();
  const b1 = buildBottle(B, 1);
  b1.position.copy(along(BB, dt, 0.27)).addScaledVector(v(-dt.y, dt.x), 0.071);
  b1.quaternion.setFromUnitVectors(v(0, 1), dt);
  const b2 = buildBottle(B, -1);
  b2.position.copy(along(BB, SEAT_DIR, 0.1)).addScaledVector(v(SEAT_DIR.y, -SEAT_DIR.x), 0.062);
  b2.quaternion.setFromUnitVectors(v(0, 1), SEAT_DIR);
  g.add(b1, b2);
  const shadows = buildContactShadows();
  g.add(shadows);
  const shadowMats = shadows.children.map((m) => (m as THREE.Mesh).material as THREE.MeshBasicMaterial);
  /** Rolls the bike forward: the wheels turn by `angle`, and the chain, cranks and pulleys follow through the gearing. */
  const roll = (angle: number) => {
    for (const w of wheels) w.rotation.z -= angle;
    const ds = angle * COG_R;
    drive.crank.rotation.z -= ds / RING_R;
    for (const p of drive.pedals) p.rotation.z = -drive.crank.rotation.z;
    drive.advance(ds);
  };
  // Parts that turn on their own, and the chain's path, so other looks (points, blocks) can follow them.
  const movers: THREE.Object3D[] = [...wheels, drive.crank, ...drive.pedals, ...drive.pulleys];
  return { group: g, roll, shadowMats, movers, chain: drive.chain };
}
