// "Capture to stream": a road bike built from three.js primitives (no downloaded models).
// Scrolling peels it back the way a 3D pipeline sees it: streaming in, next to a blocky
// heavy file, as a wireframe around a glowing bike computer, and finally as the point
// cloud a scanner captured. A seam plane (local clipping) splits solid from the rest.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildScanner, cyl, materials, mesh, pointCloud, strut, type Mats } from './kit';
import type { FrameState, HeroScene, Pose, SceneOptions } from './types';

const ACCENT = 0x2a4bff;
const WHEEL_R = 0.335;
const REAR = new THREE.Vector3(-0.5, WHEEL_R, 0);
const FRONT = new THREE.Vector3(0.5, WHEEL_R, 0);
const BB = new THREE.Vector3(-0.08, 0.27, 0);
const SEAT = new THREE.Vector3(-0.25, 0.84, 0);
const HEAD_TOP = new THREE.Vector3(0.36, 0.86, 0);
const HEAD_BOT = new THREE.Vector3(0.4, 0.7, 0);
const CLAMP = new THREE.Vector3(0.46, 0.91, 0);
const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);

/** A thin cylinder between two points, as raw geometry (for merging spokes). */
function strutGeo(from: THREE.Vector3, to: THREE.Vector3, r: number, seg = 4) {
  const dir = to.clone().sub(from);
  const geo = new THREE.CylinderGeometry(r, r, dir.length(), seg, 1, true);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
  const p = from.clone().addScaledVector(dir, 0.5);
  return geo.applyMatrix4(new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1)));
}

function buildWheel(M: Mats, center: THREE.Vector3, rear: boolean) {
  const g = new THREE.Group();
  g.position.copy(center);
  g.add(mesh(new THREE.TorusGeometry(WHEEL_R - 0.014, 0.014, 16, 120), M.rubber));
  const rim = mesh(new THREE.TorusGeometry(WHEEL_R - 0.047, 0.022, 12, 120), M.body);
  rim.scale.z = 0.55;
  g.add(rim);
  g.add(cyl(0.018, 0.1, M.metal, 'z', 24));
  const spokes: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 24; i++) {
    const a = (i / 24) * Math.PI * 2;
    const side = i % 2 ? 1 : -1;
    const hub = v(Math.cos(a) * 0.026, Math.sin(a) * 0.026, side * 0.035);
    const rimPt = v(Math.cos(a + side * 0.12) * (WHEEL_R - 0.068), Math.sin(a + side * 0.12) * (WHEEL_R - 0.068), 0);
    spokes.push(strutGeo(hub, rimPt, 0.0013));
  }
  g.add(mesh(mergeGeometries(spokes), M.metal));
  spokes.forEach((s) => s.dispose());
  if (rear) {
    for (let k = 0; k < 7; k++) {
      const cog = cyl(0.05 - k * 0.0045, 0.003, M.metal, 'z', 40);
      cog.position.z = 0.022 + k * 0.0055;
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

function buildBike(M: Mats) {
  const g = new THREE.Group();
  g.name = 'bike';
  const wheels = [buildWheel(M, REAR, true), buildWheel(M, FRONT, false)];
  g.add(...wheels);

  // Frame and fork
  g.add(strut(SEAT, HEAD_TOP, 0.016, M.accent));
  g.add(strut(BB, HEAD_BOT, 0.022, M.accent));
  g.add(strut(BB, SEAT, 0.017, M.accent));
  g.add(strut(HEAD_BOT.clone().add(v(0.01, -0.03, 0)), HEAD_TOP.clone().add(v(0, 0.02, 0)), 0.024, M.accent));
  for (const z of [-0.055, 0.055]) {
    g.add(strut(SEAT.clone().add(v(0, -0.04, 0)), v(REAR.x, REAR.y, z), 0.009, M.accent));
    g.add(strut(BB, v(REAR.x, REAR.y, z), 0.011, M.accent));
    g.add(strut(HEAD_BOT.clone().add(v(0.0, -0.03, z * 0.8)), v(FRONT.x, FRONT.y, z * 0.9), 0.012, M.accent));
  }
  g.add(mesh(new RoundedBoxGeometry(0.06, 0.035, 0.11, 2, 0.012), M.accent, HEAD_BOT.x + 0.01, HEAD_BOT.y - 0.035, 0));

  // Seatpost and saddle
  const seatDir = SEAT.clone().sub(BB).normalize();
  const postTop = SEAT.clone().addScaledVector(seatDir, 0.16);
  g.add(strut(SEAT, postTop, 0.0135, M.body));
  const saddle = mesh(new RoundedBoxGeometry(0.27, 0.035, 0.12, 3, 0.016), M.body, postTop.x + 0.01, postTop.y + 0.02, 0);
  saddle.scale.set(1, 1, 0.85);
  g.add(saddle);

  // Stem, handlebar, hoods
  g.add(strut(HEAD_TOP.clone().add(v(0, 0.02, 0)), CLAMP, 0.015, M.body));
  const tops = cyl(0.0125, 0.42, M.body, 'z', 16);
  tops.position.copy(CLAMP);
  g.add(tops);
  for (const z of [-0.21, 0.21]) {
    const drop = new THREE.CatmullRomCurve3([
      v(CLAMP.x, CLAMP.y, z), v(CLAMP.x + 0.08, CLAMP.y - 0.01, z), v(CLAMP.x + 0.12, CLAMP.y - 0.08, z * 1.02),
      v(CLAMP.x + 0.09, CLAMP.y - 0.16, z * 1.03), v(CLAMP.x + 0.01, CLAMP.y - 0.175, z * 1.03),
    ]);
    g.add(mesh(new THREE.TubeGeometry(drop, 32, 0.012, 10), M.rubber));
    const hood = mesh(new RoundedBoxGeometry(0.075, 0.04, 0.03, 2, 0.01), M.rubber, CLAMP.x + 0.085, CLAMP.y + 0.005, z);
    hood.rotation.z = -0.35;
    g.add(hood);
  }

  // Drivetrain: chainring, cranks, pedals (a group turning about the bottom bracket), and the
  // chain (drive side is +z)
  const crank = new THREE.Group();
  crank.position.copy(BB);
  const ring = cyl(0.095, 0.004, M.body, 'z', 64);
  ring.position.z = 0.06;
  crank.add(ring);
  crank.add(mesh(new THREE.TorusGeometry(0.097, 0.004, 6, 64), M.metal, 0, 0, 0.06));
  const crankA = 0.6;
  for (const s of [1, -1]) {
    const end = v(Math.cos(crankA) * 0.17 * s, Math.sin(crankA) * 0.17 * s, 0.075 * s);
    crank.add(strut(v(0, 0, 0.07 * s), end, 0.011, M.body));
    crank.add(mesh(new RoundedBoxGeometry(0.09, 0.016, 0.07, 2, 0.006), M.body, end.x, end.y, end.z + 0.04 * s));
  }
  g.add(crank);
  const chain = new THREE.CatmullRomCurve3([
    v(BB.x, BB.y + 0.097, 0.06), v(REAR.x, REAR.y + 0.045, 0.05), v(REAR.x - 0.045, REAR.y, 0.05),
    v(REAR.x + 0.005, REAR.y - 0.045, 0.05), v(REAR.x + 0.03, REAR.y - 0.1, 0.05), v(BB.x - 0.02, BB.y - 0.095, 0.06),
    v(BB.x + 0.097, BB.y, 0.06),
  ], true);
  g.add(mesh(new THREE.TubeGeometry(chain, 160, 0.0035, 5, true), M.metal));
  return { group: g, wheels, crank };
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
    if (!m.isMesh || m.userData.noSample) return;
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

  const M = materials();
  for (const m of Object.values(M) as THREE.Material[]) {
    m.clippingPlanes = [solidClip];
    m.clipShadows = true;
  }

  const key = new THREE.DirectionalLight(0xfff4e8, 2.2);
  key.position.set(-2.5, 5, 3);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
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

  const { group: bike, wheels, crank } = buildBike(M);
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
    { pos: [-0.15, 1.32, 0.5], target: [0.56, 0.86, -0.12] },// 3 rider's view: wireframe and computer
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
