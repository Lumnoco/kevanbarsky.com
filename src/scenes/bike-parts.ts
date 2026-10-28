// The hero bike, part by part: Kevan's gravel bike built from three.js geometry (no downloaded
// models, no logos). Frame geometry follows the maker's size chart (LG); parts and paint follow
// his photo. Units are metres; the origin is the ground midway between the axles, +x is forward,
// +y up and +z the drive side.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { cyl, mesh } from './kit';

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

// Drivetrain: 1x, 46T aero chainring, 10–46 cassette with the chain on the 24T cog.
const pitchR = (teeth: number) => 0.0127 / (2 * Math.sin(Math.PI / teeth));
const COGS = [10, 11, 12, 14, 16, 18, 21, 24, 28, 32, 38, 46];
const cogZ = (i: number) => 0.0594 - i * 0.0034;
const RING_R = pitchR(46);
const RING_Z = 0.047;
const COG_R = pitchR(24);
const CHAIN_Z = cogZ(COGS.indexOf(24));
const PULLEY_R = pitchR(12);
const UPPER = v(REAR.x + 0.02, REAR.y - 0.11, CHAIN_Z);
const LOWER = v(REAR.x + 0.074, REAR.y - 0.225, CHAIN_Z);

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

// ---------------------------------------------------------------------------------------------
// Parts.

function buildFrame(B: BikeMats) {
  const g = new THREE.Group();
  const ttRear = along(BB, SEAT_DIR, 0.47);
  const ttFront = along(HEAD_TOP, HEAD_DIR, -0.022);
  const dtFront = along(HEAD_BOT, HEAD_DIR, 0.032);
  const ssTop = along(BB, SEAT_DIR, 0.38);

  // Head tube: tapered 1.5" to 1 1/8", slightly waisted.
  g.add(mesh(sweep(line(along(HEAD_BOT, HEAD_DIR, -0.014), along(HEAD_TOP, HEAD_DIR, 0.004)), {
    r: (t) => (0.0305 + (0.0235 - 0.0305) * t) * (1 - 0.05 * Math.sin(Math.PI * t)), caps: true, seg: 24,
  }), B.paint));
  // Main triangle, flared into each junction.
  g.add(mesh(sweep(line(ttRear, ttFront), { r: flare(0.0165, 0.019, ttRear.distanceTo(ttFront), 0.35, 0.45), aspect: () => 1.3 }), B.paint));
  g.add(mesh(sweep(line(BB, dtFront), { r: flare(0.031, 0.0295, BB.distanceTo(dtFront), 0.25, 0.4), aspect: () => 1.15 }), B.paint));
  g.add(mesh(sweep(line(along(BB, SEAT_DIR, -0.01), SEAT), { r: flare(0.0175, 0.0165, 0.525, 0.6, 0.12), seg: 32 }), B.paint));
  // Bottom bracket: a smooth junction around a 68 mm shell with black cups.
  const blob = mesh(new THREE.SphereGeometry(0.036, 40, 24), B.paint, BB.x + 0.004, BB.y + 0.004, 0);
  blob.scale.set(1.15, 1, 1.15);
  const shell = cyl(0.0235, 0.084, B.paint, 'z', 40);
  shell.position.copy(BB);
  g.add(blob, shell);
  for (const s of [-1, 1]) {
    const cup = cyl(0.0225, 0.006, B.satin, 'z', 40);
    cup.position.set(BB.x, BB.y, s * 0.045);
    g.add(cup);
  }

  // Stays: black carbon chainstays (tucked inside the chainring), painted dropped seatstays.
  for (const s of [-1, 1]) {
    const drop = v(REAR.x + 0.006, REAR.y, s * 0.066);
    const cs = spline([v(BB.x - 0.005, BB.y - 0.002, s * 0.028), v(BB.x - 0.12, BB.y + 0.01, s * 0.036), v(REAR.x + 0.12, REAR.y - 0.008, s * 0.058), drop]);
    g.add(mesh(sweep(cs, { r: flare(0.0145, 0.0085, cs.getLength(), 0.25, 0), aspect: () => 0.75, tile: 0.008 }), B.carbon));
    const ss = spline([v(ssTop.x + 0.004, ssTop.y, s * 0.012), v(ssTop.x - 0.1, ssTop.y - 0.09, s * 0.045), v(REAR.x + 0.06, REAR.y + 0.06, s * 0.063), v(REAR.x + 0.008, REAR.y + 0.01, s * 0.066)]);
    g.add(mesh(sweep(ss, { r: flare(0.0105, 0.0072, ss.getLength(), 0.55, 0) , aspect: () => 0.85 }), B.paint));
    const dropout = mesh(new RoundedBoxGeometry(0.042, 0.04, 0.009, 3, 0.004), B.carbon, REAR.x + 0.012, REAR.y + 0.006, s * 0.066);
    dropout.rotation.z = 0.35;
    g.add(dropout);
  }
  // UDH hanger on the drive side.
  g.add(mesh(new RoundedBoxGeometry(0.024, 0.034, 0.006, 2, 0.003), B.graphite, REAR.x + 0.002, REAR.y - 0.016, 0.075));

  // Fork: curved aero blades, paint above, the darker band below.
  const crown = along(HEAD_BOT, HEAD_DIR, -0.026);
  const crownMesh = mesh(new THREE.SphereGeometry(1, 40, 24), B.paint, crown.x, crown.y, 0);
  crownMesh.scale.set(0.036, 0.026, 0.062);
  crownMesh.rotation.z = Math.atan2(-HEAD_DIR.x, HEAD_DIR.y);
  g.add(crownMesh);
  const forkLeg = (s: number) => {
    const top = v(crown.x + 0.004, crown.y - 0.004, s * 0.04);
    const end = v(FRONT.x + 0.002, FRONT.y + 0.004, s * 0.054);
    const fwd = v(HEAD_FWD.x, HEAD_FWD.y);
    return spline([top, top.clone().lerp(end, 0.35).addScaledVector(fwd, 0.003).setZ(s * 0.05), top.clone().lerp(end, 0.75).addScaledVector(fwd, 0.01).setZ(s * 0.053), end]);
  };
  for (const s of [-1, 1]) {
    const leg = forkLeg(s);
    const r = flare(0.0175, 0.0105, leg.getLength(), 0.25, 0);
    g.add(mesh(sweep(leg, { r, aspect: () => 0.7, to: 0.5, seg: 32 }), B.paint));
    g.add(mesh(sweep(leg, { r, aspect: () => 0.7, from: 0.5, seg: 32, caps: true }), B.paintDark));
    g.add(mesh(new RoundedBoxGeometry(0.03, 0.032, 0.01, 2, 0.004), B.paintDark, FRONT.x + 0.004, FRONT.y + 0.004, s * 0.055));
  }
  // Hose ports on the head tube.
  for (const s of [-1, 1]) {
    const port = mesh(new THREE.SphereGeometry(1, 16, 12), B.satin, ...along(HEAD_TOP, HEAD_DIR, -0.045).add(v(0.008, 0, s * 0.024)).toArray() as [number, number, number]);
    port.scale.set(0.007, 0.011, 0.006);
    g.add(port);
  }
  return { group: g, crownLeft: forkLeg(-1) };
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

    // SRAM-style hood on the bend, a brushed lever blade, a small shift paddle behind it.
    const hood = spline([v(c.x + 0.035, c.y + 0.002, s * 0.206), v(c.x + 0.062, c.y + 0.006, s * 0.211), v(c.x + 0.086, c.y + 0.013, s * 0.214),
      v(c.x + 0.103, c.y + 0.024, s * 0.215), v(c.x + 0.112, c.y + 0.033, s * 0.215)]);
    const hoodR = (t: number) => (t < 0.45 ? 0.0135 + 0.0022 * smooth(t, 0, 0.45) : 0.0157 - 0.0085 * smooth(t, 0.45, 1));
    g.add(mesh(sweep(hood, { r: hoodR, aspect: () => 0.85, seg: 32, caps: true, tile: 0.012 }), B.hood));
    const blade = spline([v(c.x + 0.106, c.y + 0.018, s * 0.214), v(c.x + 0.116, c.y - 0.02, s * 0.217), v(c.x + 0.114, c.y - 0.065, s * 0.222),
      v(c.x + 0.102, c.y - 0.1, s * 0.228), v(c.x + 0.092, c.y - 0.118, s * 0.231)]);
    g.add(mesh(sweep(blade, { r: (t) => 0.0042 - 0.0008 * t, aspect: () => 0.42, seg: 32, caps: true }), B.alloy));
    const paddle = mesh(new RoundedBoxGeometry(0.008, 0.03, 0.004, 2, 0.0015), B.satin, c.x + 0.104, c.y - 0.05, s * 0.219);
    paddle.rotation.z = 0.1;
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

function buildBrakes(B: BikeMats, forkLeft: THREE.Curve<THREE.Vector3>) {
  const g = new THREE.Group();
  const front = caliper(B, FRONT, deg(145), -0.038);
  const rear = caliper(B, REAR, deg(22), -0.059);
  g.add(front.group, rear.group);
  const c = CLAMP;
  // Front (left lever): out of the tape, loops forward, down the back of the left fork leg.
  const leg = (t: number) => forkLeft.getPointAt(t).add(v(-0.017, 0, -0.011));
  g.add(hose(B, [v(c.x + 0.01, c.y - 0.013, -0.055), v(c.x + 0.06, c.y - 0.075, -0.05), v(HEAD_TOP.x + 0.06, HEAD_TOP.y - 0.11, -0.046),
    v(HEAD_BOT.x + 0.03, HEAD_BOT.y - 0.04, -0.055), leg(0.25), leg(0.6), leg(0.82), front.fitting]));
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
    const pedal = new THREE.Group();
    pedal.position.copy(end);
    pedal.position.z += 0.042 * s;
    pedal.add(mesh(new RoundedBoxGeometry(0.066, 0.013, 0.056, 3, 0.005), B.graphite));
    for (const dx of [-0.026, 0.026]) pedal.add(mesh(new RoundedBoxGeometry(0.008, 0.006, 0.042, 2, 0.002), B.steel, dx, 0.008, 0));
    const spindle = cyl(0.005, 0.03, B.steel, 'z', 12);
    spindle.position.z = -0.03 * s;
    pedal.add(spindle);
    crank.add(pedal);
    pedals.push(pedal);
  }
  g.add(crank);

  // Rear derailleur: hanger knuckle, parallelogram with its battery, long cage, toothed pulleys.
  const knuckle = mesh(new RoundedBoxGeometry(0.03, 0.03, 0.022, 3, 0.008), B.satin, REAR.x + 0.002, REAR.y - 0.028, 0.082);
  const pk = v(UPPER.x + 0.012, UPPER.y + 0.024, 0.07);
  g.add(knuckle);
  for (const dy of [-0.008, 0.008]) g.add(bar(v(REAR.x + 0.008, REAR.y - 0.028 + dy, 0.082), v(pk.x, pk.y + dy, 0.074), 0.01, 0.018, B.graphite));
  g.add(mesh(new RoundedBoxGeometry(0.04, 0.017, 0.022, 3, 0.005), B.satin, (REAR.x + pk.x) / 2 + 0.004, (REAR.y - 0.028 + pk.y) / 2 + 0.018, 0.08));
  const pivot = cyl(0.012, 0.03, B.satin, 'z', 24);
  pivot.position.copy(pk).setZ(0.058);
  g.add(pivot);
  const cage = capsule(new THREE.Vector2(UPPER.x, UPPER.y), new THREE.Vector2(LOWER.x, LOWER.y), 0.019);
  for (const [dz, mat] of [[0.0078, B.alloy], [-0.0078, B.satin]] as const) {
    const plate = mesh(extrude(cage, 0.0018, 0.0006, 16), mat);
    plate.position.z = CHAIN_Z + dz;
    g.add(plate);
  }
  for (const p of [UPPER, LOWER]) {
    const pulley = mesh(extrude(gear(12, PULLEY_R, 0.005), 0.005, 0, 4), B.satin);
    pulley.position.copy(p);
    const cap = cyl(0.0075, 0.018, B.steel, 'z', 16);
    cap.position.copy(p);
    g.add(pulley, cap);
  }

  // Chain: ~116 links following the ring, cassette and both pulleys.
  const zr = RING_Z;
  const zc = CHAIN_Z;
  const path = spline([
    v(BB.x - 0.012, BB.y + RING_R, zr), v(REAR.x + 0.006, REAR.y + COG_R, zc), v(REAR.x - COG_R * 0.7, REAR.y + COG_R * 0.7, zc),
    v(REAR.x - COG_R, REAR.y, zc), v(REAR.x - COG_R * 0.6, REAR.y - COG_R * 0.8, zc), v(REAR.x + 0.008, REAR.y - COG_R, zc),
    v(UPPER.x - 0.004, UPPER.y + PULLEY_R, zc), v(UPPER.x + PULLEY_R * 0.75, UPPER.y + PULLEY_R * 0.65, zc), v(UPPER.x + PULLEY_R, UPPER.y - 0.004, zc),
    v(LOWER.x - PULLEY_R, LOWER.y + 0.004, zc), v(LOWER.x - PULLEY_R * 0.7, LOWER.y - PULLEY_R * 0.7, zc), v(LOWER.x + 0.004, LOWER.y - PULLEY_R, zc),
    v(BB.x - 0.02, BB.y - RING_R, zr), v(BB.x + RING_R * 0.7, BB.y - RING_R * 0.7, zr), v(BB.x + RING_R, BB.y, zr), v(BB.x + RING_R * 0.7, BB.y + RING_R * 0.7, zr),
  ], true);
  const links = Math.round(path.getLength() / 0.0127);
  const plates: THREE.Matrix4[] = [];
  const rollers: THREE.Matrix4[] = [];
  const pins: THREE.Matrix4[] = [];
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  const zAxis = new THREE.Quaternion().setFromUnitVectors(v(0, 1), v(0, 0, 1));
  for (let k = 0; k < links; k++) {
    path.getPointAt(k / links, a);
    path.getPointAt((k + 1) / links, b);
    const mid = a.clone().add(b).multiplyScalar(0.5);
    const rot = new THREE.Quaternion().setFromAxisAngle(v(0, 0, 1), Math.atan2(b.y - a.y, b.x - a.x));
    const outer = k % 2 === 1;
    for (const side of [-1, 1]) {
      plates.push(new THREE.Matrix4().compose(mid.clone().setZ(mid.z + side * (outer ? 0.0043 : 0.003)), rot, v(1, 1, 1)));
    }
    rollers.push(new THREE.Matrix4().compose(a, zAxis, v(1, 1, 1)));
    if (outer) for (const p of [a, b]) pins.push(new THREE.Matrix4().compose(p, zAxis, v(1, 1, 1)));
  }
  const plateShape = capsule(new THREE.Vector2(-0.00635, 0), new THREE.Vector2(0.00635, 0), 0.0042);
  const chain = new THREE.Group();
  chain.add(scatter(extrude(plateShape, 0.0009, 0, 4), plates, B.steel));
  chain.add(scatter(new THREE.CylinderGeometry(0.0038, 0.0038, 0.0052, 10), rollers, B.graphite));
  chain.add(scatter(new THREE.CylinderGeometry(0.0019, 0.0019, 0.0102, 8), pins, B.steel));
  chain.traverse((o) => { o.userData.noEdges = true; });
  g.add(chain);
  return { group: g, crank, pedals };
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
  g.add(...wheels, frame.group, buildCockpit(B), buildSeatpost(B), buildBrakes(B, frame.crownLeft), drive.group);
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
  return { group: g, wheels, crank: drive.crank, pedals: drive.pedals, shadowMats };
}
