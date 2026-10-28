// "Capture to stream": Kevan's gravel bike, built from three.js primitives (no downloaded models,
// no logos). Frame geometry comes from the maker's size chart (LG, Kevan's size); parts follow his photo: blush
// paint, black carbon stays and rims, 50 mm knobby tyres, a 1x drivetrain, flared drops, discs.
// Scrolling peels it back the way a 3D pipeline sees it: streaming in, next to a blocky heavy
// file, as a wireframe around a glowing bike computer, and finally as the point cloud a scanner
// captured. A seam plane (local clipping) splits solid from the rest.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildScanner, cyl, materials, mesh, pointCloud, strut } from './kit';
import type { FrameState, HeroScene, Pose, SceneOptions } from './types';

const ACCENT = 0x2a4bff;
const v = (x: number, y: number, z = 0) => new THREE.Vector3(x, y, z);
const along = (p: THREE.Vector3, dir: THREE.Vector3, t: number) => p.clone().addScaledVector(dir, t);
const deg = THREE.MathUtils.degToRad;

// Size LG, from the chart (mm there, metres here): reach 420, stack 600, head angle 69.5°, head
// tube 145, rear centre 423, BB drop 76, wheelbase 1087, seat angle 74°, seat tube 515. A 700×50c
// tyre puts the axles 356 mm up. Origin: the ground, midway between the axles; +x is forward and
// +z is the drive side.
const WHEEL_R = 0.356;
const RIM_R = 0.311;
const REAR = v(-1.087 / 2, WHEEL_R);
const FRONT = v(1.087 / 2, WHEEL_R);
const BB = v(REAR.x + Math.sqrt(0.423 ** 2 - 0.076 ** 2), WHEEL_R - 0.076);
const SEAT_DIR = v(-Math.cos(deg(74)), Math.sin(deg(74)));
const HEAD_DIR = v(-Math.cos(deg(69.5)), Math.sin(deg(69.5))); // up the steerer
const HEAD_TOP = v(BB.x + 0.42, BB.y + 0.6);
const HEAD_BOT = along(HEAD_TOP, HEAD_DIR, -0.145);
const SEAT = along(BB, SEAT_DIR, 0.515);
const STEM = along(HEAD_TOP, HEAD_DIR, 0.05);
const CLAMP = along(STEM, v(0.995, 0.1).normalize(), 0.09);

function bikeMaterials() {
  const gloss = { roughness: 0.3, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.06 };
  return {
    paint: new THREE.MeshPhysicalMaterial({ color: 0xcbb3b0, ...gloss }),
    paintDark: new THREE.MeshPhysicalMaterial({ color: 0x86697a, ...gloss }),
    carbon: new THREE.MeshPhysicalMaterial({ color: 0x17181c, roughness: 0.35, metalness: 0.1, clearcoat: 0.7, clearcoatRoughness: 0.2 }),
    black: new THREE.MeshStandardMaterial({ color: 0x101113, roughness: 0.55 }),
    tape: new THREE.MeshStandardMaterial({ color: 0x121315, roughness: 0.85 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x16171a, roughness: 0.95 }),
    silver: new THREE.MeshStandardMaterial({ color: 0xc9cdd3, roughness: 0.22, metalness: 1 }),
    graphite: new THREE.MeshStandardMaterial({ color: 0x4a4e57, roughness: 0.35, metalness: 0.85 }),
    bottle: new THREE.MeshPhysicalMaterial({ color: 0xe9ecef, roughness: 0.35, clearcoat: 0.3 }),
    ink: new THREE.MeshStandardMaterial({ color: 0x2c303a, roughness: 0.5 }),
    red: new THREE.MeshStandardMaterial({ color: 0xd8262b, roughness: 0.4 }),
  };
}
type BikeMats = ReturnType<typeof bikeMaterials>;

/** A tube from one point to another, radius r0 at the start and r1 at the end. */
function taper(from: THREE.Vector3, to: THREE.Vector3, r0: number, r1: number, mat: THREE.Material, seg = 24) {
  const dir = to.clone().sub(from);
  const m = mesh(new THREE.CylinderGeometry(r1, r0, dir.length(), seg), mat);
  m.position.copy(from).addScaledVector(dir, 0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  return m;
}

const ball = (p: THREE.Vector3, r: number, mat: THREE.Material) => mesh(new THREE.SphereGeometry(r, 24, 16), mat, p.x, p.y, p.z);

/** A thin cylinder between two points, as raw geometry (for merging spokes). */
function strutGeo(from: THREE.Vector3, to: THREE.Vector3, r: number, seg = 4) {
  const dir = to.clone().sub(from);
  const geo = new THREE.CylinderGeometry(r, r, dir.length(), seg, 1, true);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
  const p = from.clone().addScaledVector(dir, 0.5);
  return geo.applyMatrix4(new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1)));
}

/** A closed ring or disc profile spun around the wheel axis (z). */
function lathe(points: [number, number][], seg = 96) {
  return new THREE.LatheGeometry(points.map(([r, h]) => new THREE.Vector2(r, h)), seg).rotateX(Math.PI / 2);
}

/** Knobby gravel tread: staggered blocks on the tyre's crown and shoulders, merged into one mesh. */
function tread(R: number, r: number, widen: number, mat: THREE.Material) {
  const base = new THREE.BoxGeometry(0.009, 0.004, 0.007);
  const parts: THREE.BufferGeometry[] = [];
  const m = new THREE.Matrix4();
  const n = new THREE.Vector3();
  const t = new THREE.Vector3();
  const b = new THREE.Vector3();
  const p = new THREE.Vector3();
  const rows = [-1.05, -0.5, 0, 0.5, 1.05];
  for (let i = 0; i < 90; i++) {
    const a = (i / 90) * Math.PI * 2;
    t.set(-Math.sin(a), Math.cos(a), 0);
    rows.forEach((phi, k) => {
      if ((i + k) % 2) return;
      n.set(Math.cos(a) * Math.cos(phi), Math.sin(a) * Math.cos(phi), Math.sin(phi));
      p.set(Math.cos(a) * (R + r * Math.cos(phi)), Math.sin(a) * (R + r * Math.cos(phi)), r * widen * Math.sin(phi));
      p.addScaledVector(n, 0.0015);
      b.crossVectors(t, n);
      parts.push(base.clone().applyMatrix4(m.makeBasis(t, n, b).setPosition(p)));
    });
  }
  const knobs = mesh(mergeGeometries(parts), mat);
  parts.forEach((g) => g.dispose());
  base.dispose();
  knobs.userData.noEdges = true;
  return knobs;
}

function buildWheel(B: BikeMats, center: THREE.Vector3, rear: boolean) {
  const g = new THREE.Group();
  g.position.copy(center);
  const R = (WHEEL_R + RIM_R) / 2;
  const r = (WHEEL_R - RIM_R) / 2;
  const tyre = mesh(new THREE.TorusGeometry(R, r, 20, 160), B.rubber);
  tyre.scale.z = 1.1;
  g.add(tyre, tread(R, r, 1.1, B.rubber));
  // Black carbon rim, about 30 mm deep, with a small red decal on each side
  g.add(mesh(lathe([[RIM_R + 0.002, 0.0125], [RIM_R - 0.006, 0.0135], [RIM_R - 0.018, 0.0125], [RIM_R - 0.026, 0.008],
    [RIM_R - 0.029, 0], [RIM_R - 0.026, -0.008], [RIM_R - 0.018, -0.0125], [RIM_R - 0.006, -0.0135], [RIM_R + 0.002, -0.0125],
    [RIM_R + 0.002, 0.0125]], 120), B.carbon));
  for (const z of [-0.0138, 0.0138]) g.add(mesh(new THREE.BoxGeometry(0.03, 0.01, 0.001), B.red, 0, -(RIM_R - 0.01), z));
  // Hub, flanges, thru-axle and its lever
  const half = rear ? 0.071 : 0.05;
  g.add(cyl(0.017, half * 2 - 0.012, B.graphite, 'z', 24));
  g.add(cyl(0.008, half * 2 + 0.03, B.black, 'z', 12));
  g.add(mesh(new RoundedBoxGeometry(0.05, 0.008, 0.006, 2, 0.003), B.black, 0.02, 0, -(half + 0.017)));
  const flanges = rear ? [-0.034, 0.02] : [-0.032, 0.032];
  for (const z of flanges) {
    const f = cyl(0.024, 0.004, B.graphite, 'z', 32);
    f.position.z = z;
    g.add(f);
  }
  // 24 black straight-pull spokes, crossing
  const spokes: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2;
    const lead = (i % 4 < 2 ? 1 : -1) * 0.38;
    const hub = v(Math.cos(a + lead) * 0.024, Math.sin(a + lead) * 0.024, flanges[i % 2]);
    spokes.push(strutGeo(hub, v(Math.cos(a) * (RIM_R - 0.028), Math.sin(a) * (RIM_R - 0.028)), 0.0011));
  }
  g.add(mesh(mergeGeometries(spokes), B.black));
  spokes.forEach((sp) => sp.dispose());
  // Disc rotor (non-drive side): braking ring, carrier, five arms
  const rz = -(half - 0.012);
  const ring = mesh(lathe([[0.058, -0.0009], [0.08, -0.0009], [0.08, 0.0009], [0.058, 0.0009], [0.058, -0.0009]], 72), B.silver);
  ring.position.z = rz;
  g.add(ring);
  const carrier = cyl(0.03, 0.004, B.graphite, 'z', 32);
  carrier.position.z = rz;
  g.add(carrier);
  for (let k = 0; k < 5; k++) {
    const a = (k / 5) * Math.PI * 2;
    const arm = mesh(new THREE.BoxGeometry(0.032, 0.007, 0.002), B.graphite, Math.cos(a) * 0.045, Math.sin(a) * 0.045, rz);
    arm.rotation.z = a;
    g.add(arm);
  }
  // Wide-range 12-speed cassette (drive side)
  if (rear) {
    for (let k = 0; k < 12; k++) {
      const cog = cyl(0.088 - k * 0.0058, 0.0022, B.silver, 'z', 48);
      cog.position.z = 0.022 + k * 0.0034;
      g.add(cog);
    }
  }
  return g;
}

/** The bike computer's screen: speed, a route, two small fields. Illustration only. */
function screenTexture() {
  const c = document.createElement('canvas');
  c.width = 168;
  c.height = 248;
  const x = c.getContext('2d')!;
  x.fillStyle = '#0b0f1a';
  x.fillRect(0, 0, c.width, c.height);
  x.fillStyle = '#ffffff';
  x.font = '600 58px system-ui, sans-serif';
  x.textAlign = 'center';
  x.fillText('19.6', 84, 70);
  x.fillStyle = '#8ea0ff';
  x.font = '500 16px system-ui, sans-serif';
  x.fillText('MPH', 84, 92);
  x.strokeStyle = '#2a4bff';
  x.lineWidth = 6;
  x.lineCap = 'round';
  x.lineJoin = 'round';
  x.beginPath();
  x.moveTo(30, 200);
  x.bezierCurveTo(60, 190, 50, 140, 90, 132);
  x.bezierCurveTo(130, 124, 120, 110, 140, 104);
  x.stroke();
  x.fillStyle = '#ffffff';
  x.beginPath();
  x.arc(30, 200, 7, 0, Math.PI * 2);
  x.fill();
  x.fillStyle = '#c7cede';
  x.font = '500 18px system-ui, sans-serif';
  x.fillText('142 BPM   210 W', 84, 236);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

/** A saddle: a rounded slab that narrows to the nose, with the tail kicked up. */
function saddle(mat: THREE.Material) {
  const geo = new RoundedBoxGeometry(0.26, 0.032, 0.14, 4, 0.014);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const t = (p.getX(i) + 0.13) / 0.26; // 0 at the tail, 1 at the nose
    p.setZ(i, p.getZ(i) * (1 - 0.7 * THREE.MathUtils.smoothstep(t, 0.3, 0.95)));
    p.setY(i, p.getY(i) + 0.014 * (1 - t) ** 2 - 0.004 * t);
  }
  geo.computeVertexNormals();
  return mesh(geo, mat);
}

/** A bottle in a wire cage. The bottle stands on +y; `side` is the local x side facing the frame. */
function bottle(B: BikeMats, side: 1 | -1) {
  const g = new THREE.Group();
  g.add(mesh(new THREE.LatheGeometry([[0, 0], [0.034, 0.002], [0.037, 0.012], [0.037, 0.17], [0.032, 0.192], [0.02, 0.202],
    [0.017, 0.206], [0.017, 0.226], [0.009, 0.233], [0, 0.234]].map(([x, y]) => new THREE.Vector2(x, y)), 40), B.bottle));
  g.add(mesh(new THREE.CylinderGeometry(0.0374, 0.0374, 0.075, 40, 1, true), B.ink, 0, 0.1, 0));
  for (const z of [-0.02, 0.02]) g.add(taper(v(side * 0.041, 0.005, z), v(side * 0.041, 0.16, z), 0.002, 0.002, B.silver));
  for (const y of [0.05, 0.15]) {
    const hoop = mesh(new THREE.TorusGeometry(0.039, 0.002, 6, 40), B.silver, 0, y, 0);
    hoop.rotation.x = Math.PI / 2;
    g.add(hoop);
  }
  g.add(mesh(new THREE.BoxGeometry(0.03, 0.004, 0.03), B.silver, side * 0.025, 0, 0));
  return g;
}

function buildBike(B: BikeMats) {
  const g = new THREE.Group();
  g.name = 'bike';
  const wheels = [buildWheel(B, REAR, true), buildWheel(B, FRONT, false)];
  g.add(...wheels);

  // Frame: sloping top tube, dropped seatstays, black carbon chainstays, smooth joints
  const ttRear = along(BB, SEAT_DIR, 0.47);
  const ttFront = along(HEAD_TOP, HEAD_DIR, -0.018);
  const dtFront = along(HEAD_BOT, HEAD_DIR, 0.025);
  const ssTop = along(BB, SEAT_DIR, 0.38);
  g.add(taper(BB, SEAT, 0.018, 0.016, B.paint));
  g.add(taper(ttRear, ttFront, 0.016, 0.02, B.paint));
  g.add(taper(BB, dtFront, 0.028, 0.03, B.paint));
  g.add(taper(along(HEAD_BOT, HEAD_DIR, -0.012), along(HEAD_TOP, HEAD_DIR, 0.008), 0.029, 0.023, B.paint));
  const shell = cyl(0.024, 0.074, B.paint, 'z', 32);
  shell.position.copy(BB);
  g.add(shell, ball(BB, 0.03, B.paint), ball(ttRear, 0.019, B.paint), ball(ssTop, 0.018, B.paint));
  for (const s of [-1, 1]) {
    const drop = v(REAR.x, REAR.y, s * 0.068);
    g.add(taper(v(BB.x - 0.01, BB.y, s * 0.035), drop, 0.014, 0.008, B.carbon));
    g.add(taper(v(ssTop.x, ssTop.y, s * 0.016), drop, 0.0095, 0.007, B.paint));
    g.add(mesh(new RoundedBoxGeometry(0.035, 0.03, 0.008, 2, 0.003), B.carbon, drop.x + 0.005, drop.y - 0.002, drop.z));
  }

  // Fork: curved blades, painted, with the darker band on the lower legs
  const crown = along(HEAD_BOT, HEAD_DIR, -0.02);
  const crownBox = mesh(new RoundedBoxGeometry(0.05, 0.03, 0.115, 3, 0.012), B.paint, crown.x, crown.y, 0);
  crownBox.rotation.z = Math.atan2(-HEAD_DIR.x, HEAD_DIR.y);
  g.add(crownBox);
  for (const s of [-1, 1]) {
    const top = v(crown.x + 0.005, crown.y - 0.01, s * 0.046);
    const axle = v(FRONT.x, FRONT.y, s * 0.052);
    const mid = top.clone().lerp(axle, 0.55);
    mid.x += 0.008;
    g.add(taper(top, mid, 0.017, 0.013, B.paint), taper(mid, axle, 0.013, 0.009, B.paintDark), ball(mid, 0.013, B.paint));
  }

  // Seatpost, clamp, rails and saddle
  const postTop = along(BB, SEAT_DIR, 0.73);
  g.add(taper(along(SEAT, SEAT_DIR, -0.03), postTop, 0.0136, 0.0136, B.carbon));
  g.add(taper(along(SEAT, SEAT_DIR, -0.012), along(SEAT, SEAT_DIR, 0.006), 0.0185, 0.0185, B.black));
  g.add(mesh(new RoundedBoxGeometry(0.05, 0.02, 0.03, 2, 0.006), B.black, postTop.x + 0.005, postTop.y + 0.008, 0));
  for (const s of [-1, 1]) g.add(taper(v(postTop.x - 0.075, postTop.y + 0.026, s * 0.024), v(postTop.x + 0.07, postTop.y + 0.028, s * 0.016), 0.0035, 0.0035, B.silver));
  const seat = saddle(B.black);
  seat.position.set(postTop.x, postTop.y + 0.045, 0);
  g.add(seat);

  // Cockpit: spacers, stem, flared drop bars in black tape, hoods with silver blades, brake hoses
  g.add(taper(along(HEAD_TOP, HEAD_DIR, 0.005), along(HEAD_TOP, HEAD_DIR, 0.03), 0.019, 0.018, B.black));
  g.add(taper(along(STEM, HEAD_DIR, -0.02), along(STEM, HEAD_DIR, 0.022), 0.019, 0.019, B.black));
  g.add(taper(STEM, CLAMP, 0.017, 0.016, B.black));
  const face = cyl(0.021, 0.04, B.black, 'z', 24);
  face.position.copy(CLAMP);
  g.add(face);
  const c = CLAMP;
  for (const s of [-1, 1]) {
    const bar = new THREE.CatmullRomCurve3([
      v(c.x, c.y, s * 0.015), v(c.x + 0.004, c.y, s * 0.15), v(c.x + 0.03, c.y - 0.002, s * 0.2), v(c.x + 0.08, c.y - 0.006, s * 0.208),
      v(c.x + 0.11, c.y - 0.05, s * 0.214), v(c.x + 0.095, c.y - 0.105, s * 0.228), v(c.x + 0.04, c.y - 0.125, s * 0.24), v(c.x - 0.01, c.y - 0.13, s * 0.245),
    ]);
    g.add(mesh(new THREE.TubeGeometry(bar, 64, 0.0125, 12), B.tape));
    const hood = mesh(new RoundedBoxGeometry(0.075, 0.038, 0.03, 3, 0.012), B.black, c.x + 0.085, c.y + 0.012, s * 0.206);
    hood.rotation.z = -0.35;
    g.add(hood, ball(v(c.x + 0.118, c.y + 0.03, s * 0.206), 0.014, B.black));
    const blade = new THREE.CatmullRomCurve3([v(c.x + 0.115, c.y + 0.015, s * 0.206), v(c.x + 0.125, c.y - 0.03, s * 0.21),
      v(c.x + 0.115, c.y - 0.085, s * 0.218), v(c.x + 0.1, c.y - 0.11, s * 0.222)]);
    g.add(mesh(new THREE.TubeGeometry(blade, 24, 0.005, 8), B.silver));
    const hose = new THREE.CatmullRomCurve3([v(c.x + 0.01, c.y - 0.012, s * 0.06), v(c.x + 0.02, c.y - 0.07, s * 0.05),
      v(HEAD_TOP.x + 0.04, HEAD_TOP.y - 0.04, s * 0.02), v(HEAD_TOP.x + 0.025, HEAD_TOP.y - 0.075, s * 0.012)]);
    g.add(mesh(new THREE.TubeGeometry(hose, 24, 0.0025, 6), B.black));
  }

  // Brake calipers at the rotors (non-drive side)
  for (const [hub, angle, z] of [[FRONT, deg(145), -0.038], [REAR, deg(25), -0.059]] as const) {
    const cal = mesh(new RoundedBoxGeometry(0.05, 0.028, 0.024, 2, 0.006), B.black, hub.x + Math.cos(angle) * 0.075, hub.y + Math.sin(angle) * 0.075, z);
    cal.rotation.z = angle + Math.PI / 2;
    g.add(cal);
  }

  // Bottles in cages on the down tube and the seat tube
  const dt = dtFront.clone().sub(BB).normalize();
  const b1 = bottle(B, 1);
  b1.position.copy(along(BB, dt, 0.27)).addScaledVector(v(-dt.y, dt.x), 0.07);
  b1.quaternion.setFromUnitVectors(v(0, 1), dt);
  const b2 = bottle(B, -1);
  b2.position.copy(along(BB, SEAT_DIR, 0.1)).addScaledVector(v(SEAT_DIR.y, -SEAT_DIR.x), 0.062);
  b2.quaternion.setFromUnitVectors(v(0, 1), SEAT_DIR);
  g.add(b1, b2);

  // 1x drivetrain: a big aero chainring and carbon cranks (turning about the BB, pedals kept
  // level), a long-cage rear derailleur, and the chain
  const crank = new THREE.Group();
  crank.position.copy(BB);
  const ring = cyl(0.104, 0.006, B.graphite, 'z', 72);
  ring.position.z = 0.047;
  crank.add(ring, mesh(new THREE.TorusGeometry(0.106, 0.0028, 6, 96), B.silver, 0, 0, 0.047), cyl(0.012, 0.15, B.black, 'z', 16));
  const pedals: THREE.Group[] = [];
  for (const s of [1, -1]) {
    const end = v(Math.cos(0.6) * 0.1725 * s, Math.sin(0.6) * 0.1725 * s, 0.078 * s);
    crank.add(taper(v(0, 0, 0.07 * s), end, 0.014, 0.01, B.carbon));
    const pedal = new THREE.Group();
    pedal.position.copy(end);
    pedal.position.z += 0.04 * s;
    pedal.add(mesh(new RoundedBoxGeometry(0.075, 0.014, 0.06, 2, 0.005), B.graphite));
    const spindle = cyl(0.005, 0.03, B.silver, 'z', 12);
    spindle.position.z = -0.028 * s;
    pedal.add(spindle);
    crank.add(pedal);
    pedals.push(pedal);
  }
  g.add(crank);

  const upper = v(REAR.x - 0.004, REAR.y - 0.09, 0.05);
  const lower = v(REAR.x + 0.03, REAR.y - 0.205, 0.05);
  const body = mesh(new RoundedBoxGeometry(0.06, 0.04, 0.03, 2, 0.008), B.graphite, REAR.x + 0.006, REAR.y - 0.052, 0.07);
  body.rotation.z = 0.5;
  g.add(body, taper(v(REAR.x, REAR.y - 0.01, 0.072), v(REAR.x + 0.004, REAR.y - 0.035, 0.072), 0.008, 0.008, B.black));
  for (const p of [upper, lower]) {
    const pulley = cyl(0.016, 0.007, B.black, 'z', 24);
    pulley.position.copy(p);
    const boss = cyl(0.006, 0.02, B.silver, 'z', 12);
    boss.position.copy(p);
    g.add(pulley, boss);
  }
  for (const dz of [-0.009, 0.009]) {
    const plate = taper(v(upper.x, upper.y, 0.05 + dz), v(lower.x, lower.y, 0.05 + dz), 0.017, 0.018, B.graphite);
    plate.scale.z = 0.15;
    g.add(plate);
  }
  const chain = new THREE.CatmullRomCurve3([
    v(BB.x, BB.y + 0.108, 0.047), v(REAR.x, REAR.y + 0.052, 0.05), v(REAR.x - 0.052, REAR.y, 0.05), v(REAR.x, REAR.y - 0.052, 0.05),
    v(upper.x + 0.017, upper.y, 0.05), v(lower.x - 0.017, lower.y, 0.05), v(lower.x, lower.y - 0.017, 0.05),
    v(BB.x, BB.y - 0.108, 0.047), v(BB.x + 0.108, BB.y, 0.047),
  ], true);
  g.add(mesh(new THREE.TubeGeometry(chain, 240, 0.0035, 6, true), B.silver));
  return { group: g, wheels, crank, pedals };
}

/** Bike computer on an out-front mount. Its materials skip the seam so it stays whole. */
function buildComputer() {
  const body = new THREE.MeshPhysicalMaterial({ color: 0x1b1e25, roughness: 0.4, metalness: 0.3, clearcoat: 0.6, transparent: true });
  const screen = new THREE.MeshBasicMaterial({ map: screenTexture(), transparent: true, toneMapped: false });
  const g = new THREE.Group();
  g.add(strut(CLAMP, CLAMP.clone().add(v(0.09, 0.005, 0)), 0.008, body));
  const unit = new THREE.Group();
  unit.position.copy(CLAMP).add(v(0.1, 0.022, 0));
  unit.rotation.z = 0.35;
  unit.add(mesh(new RoundedBoxGeometry(0.078, 0.02, 0.054, 2, 0.007), body));
  const face = new THREE.Mesh(new THREE.PlaneGeometry(0.044, 0.066), screen);
  face.rotation.set(-Math.PI / 2, 0, -Math.PI / 2);
  face.position.y = 0.0105;
  unit.add(face);
  g.add(unit);
  return { group: g, mats: [body, screen] };
}

/** Quantize a point cloud into cubes: the "heavy, blocky file" look. */
function voxels(cloud: THREE.Points, grid: number, clip: THREE.Plane) {
  const pos = cloud.geometry.getAttribute('position') as THREE.BufferAttribute;
  const cells = new Map<string, THREE.Vector3>();
  for (let i = 0; i < pos.count; i++) {
    const x = Math.round(pos.getX(i) / grid), y = Math.round(pos.getY(i) / grid), z = Math.round(pos.getZ(i) / grid);
    const key = `${x},${y},${z}`;
    if (!cells.has(key)) cells.set(key, v(x * grid, y * grid, z * grid));
  }
  const mat = new THREE.MeshStandardMaterial({ color: 0x9aa4bf, roughness: 0.6, metalness: 0.1, transparent: true, opacity: 0, clippingPlanes: [clip] });
  const boxes = new THREE.InstancedMesh(new THREE.BoxGeometry(grid * 0.9, grid * 0.9, grid * 0.9), mat, cells.size);
  const m = new THREE.Matrix4();
  let i = 0;
  for (const p of cells.values()) boxes.setMatrixAt(i++, m.makeTranslation(p.x, p.y, p.z));
  boxes.visible = false;
  return boxes;
}

/** Every mesh's hard edges, merged into one line set: the wireframe look. */
function wireframe(group: THREE.Group, clip: THREE.Plane) {
  group.updateMatrixWorld(true);
  const inv = group.matrixWorld.clone().invert();
  const parts: THREE.BufferGeometry[] = [];
  group.traverse((o) => {
    const m = o as THREE.Mesh;
    if (!m.isMesh || m.userData.noSample || m.userData.noEdges) return;
    parts.push(new THREE.EdgesGeometry(m.geometry, 10).applyMatrix4(inv.clone().multiply(m.matrixWorld)));
  });
  const lines = new THREE.LineSegments(
    mergeGeometries(parts),
    new THREE.LineBasicMaterial({ color: ACCENT, transparent: true, opacity: 0, clippingPlanes: [clip] }),
  );
  parts.forEach((p) => p.dispose());
  lines.visible = false;
  return lines;
}

export default function createBike({ mobile }: SceneOptions): HeroScene {
  const scene = new THREE.Scene();
  scene.environmentIntensity = 0.85;

  // The seam: solid keeps x <= seam, every other look keeps x >= seam. Both planes are set in
  // the bike's own space each frame, so the seam turns with the bike when it's spun.
  const solidClip = new THREE.Plane(v(-1, 0, 0), 1);
  const otherClip = new THREE.Plane(v(1, 0, 0), -1);
  const toRear = v(-1, 0, 0);
  const toFront = v(1, 0, 0);

  const B = bikeMaterials();
  for (const m of Object.values(B) as THREE.Material[]) {
    m.clippingPlanes = [solidClip];
    m.clipShadows = true;
  }

  const key = new THREE.DirectionalLight(0xfff4e8, 2.2);
  key.position.set(-2.5, 5, 3);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -2.5, right: 2.5, top: 2.5, bottom: -2.5 });
  key.shadow.radius = 5;
  key.shadow.bias = -0.0005;
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x9fb2ff, 1.6);
  rim.position.set(3, 2, -4);
  scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xc9ced8, 0.6));
  const ground = new THREE.Mesh(new THREE.CircleGeometry(8, 64), new THREE.ShadowMaterial({ opacity: 0.12 }));
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  const { group: bike, wheels, crank, pedals } = buildBike(B);
  const computer = buildComputer();
  bike.add(computer.group);
  scene.add(bike);

  const cloud = pointCloud(bike, mobile ? 12000 : 30000);
  const cloudMat = cloud.material as THREE.PointsMaterial;
  cloudMat.size = 0.011;
  cloudMat.clippingPlanes = [otherClip];
  const blocks = voxels(cloud, 0.036, otherClip);
  const lines = wireframe(bike, otherClip);
  bike.add(cloud, blocks, lines);

  const seamGlow = new THREE.Mesh(
    new THREE.PlaneGeometry(0.7, 1.15),
    new THREE.MeshBasicMaterial({ color: ACCENT, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }),
  );
  seamGlow.rotation.y = Math.PI / 2;
  seamGlow.position.y = 0.55;
  bike.add(seamGlow);

  // The scanner that "captured" the bike, behind it, for the last chapter.
  const S = materials();
  const scanMats = Object.values(S) as THREE.Material[];
  scanMats.forEach((m) => { m.transparent = true; });
  const scanner = buildScanner(S);
  scanner.group.scale.setScalar(0.6);
  scanner.group.position.set(1.35, 0.96, -0.8);
  scene.add(scanner.group);

  const poses: Pose[] = [
    { pos: [1.5, 1.0, 3.3], target: [0.0, 0.5, 0] },     // 0 intro: the finished bike
    { pos: [1.1, 0.85, 3.6], target: [-0.2, 0.48, 0] },  // 1 streaming in
    { pos: [0.35, 0.65, 4.4], target: [-0.45, 0.5, 0] }, // 2 side by side with a blocky file
    { pos: [-0.25, 1.32, 0.5], target: [0.46, 0.86, -0.12] },// 3 rider's view: wireframe and computer
    { pos: [-1.9, 1.7, 4.2], target: [-0.2, 0.55, -0.4] },// 4 point cloud and scanner
  ];

  // Per chapter: seam x, points, voxels, wireframe, scanner, computer.
  const looks = [
    [1.0, 0, 0, 0, 0, 1],
    [0.18, 1, 0, 0, 0, 1],
    [0.0, 0, 1, 0, 0, 1],
    [-1.0, 0, 0, 1, 0, 1],
    [-1.0, 1, 0, 0.15, 1, 0],
  ];
  const now = looks[0].slice();
  let roll = 0; // wheel speed in rad/s, kicked by spinning the bike

  function update({ time, delta, chapter, blend, pointer, spin }: FrameState) {
    const from = looks[chapter];
    const to = looks[Math.min(chapter + 1, looks.length - 1)];
    for (let k = 0; k < now.length; k++) now[k] = from[k] + (to[k] - from[k]) * blend;
    const [seam, points, vox, wire, scan, comp] = now;

    bike.rotation.y = pointer.x * 0.12 + Math.sin(time * 0.25) * 0.04 + spin.angle;
    // Fidget: a hard spin also sets the wheels and cranks turning, and they coast down.
    roll = Math.max(roll * Math.exp(-delta * 0.7), Math.min(40, Math.abs(spin.velocity) * 3));
    for (const w of wheels) w.rotation.z -= roll * delta;
    crank.rotation.z -= roll * 0.35 * delta;
    for (const p of pedals) p.rotation.z = -crank.rotation.z;
    bike.updateMatrixWorld();
    solidClip.set(toRear, seam).applyMatrix4(bike.matrixWorld);
    otherClip.set(toFront, -seam).applyMatrix4(bike.matrixWorld);
    const seamOn = 1 - THREE.MathUtils.smoothstep(Math.abs(seam), 0.7, 0.95);
    seamGlow.position.x = seam;
    (seamGlow.material as THREE.MeshBasicMaterial).opacity = 0.14 * seamOn;
    seamGlow.visible = seamOn > 0.01;

    cloudMat.opacity = points;
    cloud.visible = points > 0.01;
    (blocks.material as THREE.MeshStandardMaterial).opacity = vox;
    blocks.visible = vox > 0.01;
    (lines.material as THREE.LineBasicMaterial).opacity = wire * 0.8;
    lines.visible = wire > 0.01;
    for (const m of computer.mats) m.opacity = comp;
    computer.group.visible = comp > 0.01;

    for (const m of scanMats) m.opacity = scan;
    scanner.group.visible = scan > 0.01;
    (scanner.laser.material as THREE.MeshBasicMaterial).opacity = 0.08 * scan;
    scanner.head.rotation.y = time * 0.35;
    scanner.mirror.rotation.x = time * 6;
  }

  function dispose() {
    scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.geometry) m.geometry.dispose();
      const mat = m.material as THREE.Material | THREE.Material[] | undefined;
      for (const x of Array.isArray(mat) ? mat : mat ? [mat] : []) {
        (x as THREE.MeshBasicMaterial).map?.dispose();
        x.dispose();
      }
    });
  }

  return { scene, poses, shadows: true, update, dispose };
}
