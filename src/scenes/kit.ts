// "The kit": a high-speed camera, a camera drone and a tripod LiDAR scanner, all built from
// three.js primitives (no downloaded models). Scrolling moves the camera from one tool to
// the next; in the last chapter the kit turns into a point cloud, like a scan of itself.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { MeshSurfaceSampler } from 'three/addons/math/MeshSurfaceSampler.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { FrameState, HeroScene, Pose, SceneOptions } from './types';

const ACCENT = 0x2a4bff;
const GROUND_Y = -1.6;

export function materials() {
  return {
    body: new THREE.MeshPhysicalMaterial({ color: 0x1b1e25, roughness: 0.42, metalness: 0.35, clearcoat: 0.6, clearcoatRoughness: 0.35 }),
    rubber: new THREE.MeshStandardMaterial({ color: 0x111216, roughness: 0.92, metalness: 0 }),
    metal: new THREE.MeshStandardMaterial({ color: 0xb9bec8, roughness: 0.22, metalness: 1 }),
    accent: new THREE.MeshPhysicalMaterial({ color: ACCENT, roughness: 0.28, metalness: 0.55, clearcoat: 1 }),
    white: new THREE.MeshPhysicalMaterial({ color: 0xf3f4f7, roughness: 0.32, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.15 }),
    grey: new THREE.MeshPhysicalMaterial({ color: 0x8d93a0, roughness: 0.5, metalness: 0.2 }),
    glass: new THREE.MeshPhysicalMaterial({
      color: 0x05070c, roughness: 0.04, metalness: 0.1, clearcoat: 1,
      iridescence: 1, iridescenceIOR: 1.7, iridescenceThicknessRange: [180, 520],
    }),
    screen: new THREE.MeshStandardMaterial({ color: 0x0b1020, emissive: 0x3352ff, emissiveIntensity: 0.6, roughness: 0.3 }),
    tally: new THREE.MeshStandardMaterial({ color: 0x300000, emissive: 0xff2a2a, emissiveIntensity: 2.2 }),
    led: new THREE.MeshStandardMaterial({ color: 0x0a1030, emissive: ACCENT, emissiveIntensity: 3 }),
  };
}
export type Mats = ReturnType<typeof materials>;

export function mesh(geo: THREE.BufferGeometry, mat: THREE.Material, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(geo, mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  return m;
}

/** Cylinder along an axis: 'z' points forward (lenses), 'y' is upright. */
export function cyl(r: number, len: number, mat: THREE.Material, axis: 'y' | 'z' | 'x' = 'y', seg = 48, rTop = r) {
  const m = mesh(new THREE.CylinderGeometry(rTop, r, len, seg), mat);
  if (axis === 'z') m.rotation.x = Math.PI / 2;
  if (axis === 'x') m.rotation.z = Math.PI / 2;
  return m;
}

/** Cylinder spanning two points (tripod legs, drone arms). */
export function strut(from: THREE.Vector3, to: THREE.Vector3, r: number, mat: THREE.Material) {
  const dir = to.clone().sub(from);
  const m = mesh(new THREE.CylinderGeometry(r, r, dir.length(), 16), mat);
  m.position.copy(from).addScaledVector(dir, 0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
  return m;
}

function buildCamera(M: Mats) {
  const g = new THREE.Group();
  g.name = 'camera';
  // Body
  g.add(mesh(new RoundedBoxGeometry(1.0, 0.86, 1.45, 5, 0.09), M.body));
  // Cooling slats on both sides
  for (const side of [-1, 1]) {
    for (let i = 0; i < 7; i++) {
      g.add(mesh(new THREE.BoxGeometry(0.02, 0.05, 0.7), M.rubber, side * 0.5, 0.22 - i * 0.075, -0.12));
    }
  }
  // Top handle
  g.add(mesh(new THREE.BoxGeometry(0.1, 0.16, 0.1), M.body, 0, 0.5, 0.42));
  g.add(mesh(new THREE.BoxGeometry(0.1, 0.16, 0.1), M.body, 0, 0.5, -0.42));
  const handle = cyl(0.06, 1.05, M.rubber, 'z', 24);
  handle.position.set(0, 0.62, 0);
  g.add(handle);
  // Lens mount and lens
  const mount = cyl(0.36, 0.07, M.metal, 'z');
  mount.position.z = 0.76;
  g.add(mount);
  const barrel = cyl(0.27, 0.72, M.body, 'z');
  barrel.position.z = 1.12;
  g.add(barrel);
  for (const [z, r, mat] of [[0.98, 0.3, M.rubber], [1.24, 0.3, M.rubber], [1.38, 0.285, M.accent]] as const) {
    const ring = cyl(r, z === 1.38 ? 0.025 : 0.13, mat, 'z');
    ring.position.z = z;
    g.add(ring);
  }
  const hood = cyl(0.27, 0.16, M.body, 'z', 48, 0.31);
  hood.position.z = 1.55;
  g.add(hood);
  const glass = mesh(new THREE.SphereGeometry(0.5, 48, 16, 0, Math.PI * 2, 0, 0.5), M.glass);
  glass.rotation.x = Math.PI / 2;
  glass.position.z = 1.18;
  g.add(glass);
  // Back: monitor, ports, tally light, record button
  g.add(mesh(new THREE.BoxGeometry(0.62, 0.36, 0.02), M.screen, 0, 0.1, -0.735));
  for (let i = 0; i < 3; i++) {
    const port = cyl(0.04, 0.06, M.metal, 'z', 16);
    port.position.set(-0.22 + i * 0.22, -0.24, -0.74);
    g.add(port);
  }
  g.add(mesh(new THREE.SphereGeometry(0.03, 16, 8), M.tally, 0.38, 0.33, 0.72));
  const rec = cyl(0.045, 0.03, M.tally, 'x', 16);
  rec.position.set(0.51, -0.22, 0.4);
  g.add(rec);
  // Base plate
  g.add(mesh(new THREE.BoxGeometry(0.7, 0.06, 1.1), M.grey, 0, -0.47, 0));
  return g;
}

function buildDrone(M: Mats) {
  const g = new THREE.Group();
  g.name = 'drone';
  const props: THREE.Object3D[] = [];
  g.add(mesh(new RoundedBoxGeometry(0.62, 0.22, 0.9, 5, 0.1), M.white));
  const shell = mesh(new THREE.SphereGeometry(0.34, 48, 24, 0, Math.PI * 2, 0, Math.PI / 2), M.white, 0, 0.08, 0.02);
  shell.scale.set(0.9, 0.4, 1.25);
  g.add(shell);
  g.add(mesh(new THREE.BoxGeometry(0.4, 0.02, 0.08), M.led, 0, 0.12, -0.42));
  const armLen = 0.75;
  for (const [sx, sz] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) {
    const end = new THREE.Vector3(sx * armLen * 0.85, 0.02, sz * armLen * 0.7);
    g.add(strut(new THREE.Vector3(sx * 0.2, 0, sz * 0.25), end, 0.04, M.grey));
    const motor = cyl(0.075, 0.14, M.body, 'y', 32);
    motor.position.copy(end).add(new THREE.Vector3(0, 0.06, 0));
    g.add(motor);
    const tip = mesh(new THREE.SphereGeometry(0.025, 12, 8), sz > 0 ? M.led : M.tally, end.x, end.y - 0.07, end.z);
    g.add(tip);
    // Two-blade prop plus a faint blur disc
    const prop = new THREE.Group();
    prop.position.copy(end).add(new THREE.Vector3(0, 0.15, 0));
    const blade = mesh(new RoundedBoxGeometry(0.62, 0.012, 0.06, 2, 0.006), M.rubber);
    blade.rotation.y = 0.15 * sx;
    prop.add(blade);
    prop.add(mesh(new THREE.SphereGeometry(0.03, 16, 8), M.metal));
    const disc = new THREE.Mesh(
      new THREE.CircleGeometry(0.31, 48),
      new THREE.MeshBasicMaterial({ color: 0x1b1e25, transparent: true, opacity: 0.07, depthWrite: false }),
    );
    disc.rotation.x = -Math.PI / 2;
    disc.userData.noSample = true;
    prop.add(disc);
    prop.userData.dir = sx * sz;
    props.push(prop);
    g.add(prop);
  }
  // Gimbal and camera under the nose
  g.add(mesh(new THREE.BoxGeometry(0.08, 0.12, 0.06), M.body, 0, -0.16, 0.42));
  const yoke = mesh(new THREE.TorusGeometry(0.11, 0.018, 12, 32, Math.PI), M.body, 0, -0.22, 0.46);
  yoke.rotation.z = Math.PI;
  g.add(yoke);
  g.add(mesh(new RoundedBoxGeometry(0.16, 0.14, 0.16, 3, 0.03), M.body, 0, -0.26, 0.46));
  const gimbalLens = cyl(0.045, 0.05, M.glass, 'z', 24);
  gimbalLens.position.set(0, -0.26, 0.56);
  g.add(gimbalLens);
  // Landing skids
  for (const sx of [-1, 1]) {
    g.add(strut(new THREE.Vector3(sx * 0.2, -0.1, 0.2), new THREE.Vector3(sx * 0.3, -0.42, 0.25), 0.018, M.grey));
    g.add(strut(new THREE.Vector3(sx * 0.2, -0.1, -0.2), new THREE.Vector3(sx * 0.3, -0.42, -0.25), 0.018, M.grey));
    const skid = cyl(0.022, 0.8, M.grey, 'z', 16);
    skid.position.set(sx * 0.3, -0.43, 0);
    g.add(skid);
  }
  return { group: g, props };
}

export function buildScanner(M: Mats) {
  const g = new THREE.Group();
  g.name = 'scanner';
  const apex = new THREE.Vector3(0, -0.05, 0);
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2 + 0.4;
    const foot = new THREE.Vector3(Math.cos(a) * 0.62, GROUND_Y - 0.0, Math.sin(a) * 0.62);
    g.add(strut(apex, foot, 0.028, M.grey));
    g.add(mesh(new THREE.SphereGeometry(0.035, 12, 8), M.rubber, foot.x, foot.y + 0.02, foot.z));
  }
  const column = cyl(0.04, 0.5, M.metal);
  column.position.y = -0.3;
  g.add(column);
  g.add(mesh(new THREE.CylinderGeometry(0.16, 0.18, 0.08, 48), M.body, 0, 0.0, 0));
  // Rotating head: white housing, dark window band, spinning mirror
  const head = new THREE.Group();
  head.position.y = 0.04;
  const lower = cyl(0.25, 0.32, M.white);
  lower.position.y = 0.16;
  head.add(lower);
  const band = cyl(0.245, 0.16, M.glass);
  band.position.y = 0.4;
  head.add(band);
  const upper = cyl(0.25, 0.22, M.white);
  upper.position.y = 0.59;
  head.add(upper);
  const cap = cyl(0.25, 0.03, M.accent);
  cap.position.y = 0.715;
  head.add(cap);
  const button = cyl(0.05, 0.02, M.led);
  button.position.y = 0.735;
  head.add(button);
  const mirror = mesh(new THREE.BoxGeometry(0.2, 0.12, 0.02), M.metal, 0, 0.4, 0);
  head.add(mirror);
  // Laser fan: a thin additive wedge that sweeps with the head
  const fanGeo = new THREE.CircleGeometry(2.2, 32, -0.6, 1.2);
  const laser = new THREE.Mesh(
    fanGeo,
    new THREE.MeshBasicMaterial({ color: ACCENT, transparent: true, opacity: 0.0, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }),
  );
  laser.position.y = 0.4;
  laser.userData.noSample = true;
  head.add(laser);
  g.add(head);
  return { group: g, head, mirror, laser };
}

/** Points in the cloud colours (accent fading to ink), hidden until a look shows them. */
export function cloudPoints(positions: Float32Array) {
  const count = positions.length / 3;
  const colors = new Float32Array(count * 3);
  const ink = new THREE.Color(0x10131c);
  const accent = new THREE.Color(ACCENT);
  const c = new THREE.Color();
  for (let i = 0; i < count; i++) c.copy(accent).lerp(ink, Math.random() * 0.75).toArray(colors, i * 3);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  const mat = new THREE.PointsMaterial({ size: 0.022, vertexColors: true, transparent: true, opacity: 0, depthWrite: false, sizeAttenuation: true });
  const points = new THREE.Points(geo, mat);
  points.visible = false;
  return points;
}

/** A root's mesh surfaces merged in its local space, leaving out the subtrees in `skip`. */
function surfaces(root: THREE.Object3D, skip: Set<THREE.Object3D>) {
  root.updateMatrixWorld(true);
  const inv = root.matrixWorld.clone().invert();
  const parts: THREE.BufferGeometry[] = [];
  const visit = (o: THREE.Object3D) => {
    if (o !== root && skip.has(o)) return;
    const m = o as THREE.Mesh;
    if (m.isMesh && !m.userData.noSample) {
      const geo = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone();
      for (const name of Object.keys(geo.attributes)) if (name !== 'position') geo.deleteAttribute(name);
      parts.push(geo.applyMatrix4(inv.clone().multiply(m.matrixWorld)));
    }
    o.children.forEach(visit);
  };
  visit(root);
  const merged = mergeGeometries(parts);
  parts.forEach((p) => p.dispose());
  return merged;
}

/**
 * Sample surfaces into point clouds, one per root, each in its root's local space. A root nested
 * in another (a wheel in the bike) is left out of the outer cloud, so it can turn on its own.
 * `total` points are shared out by surface area; `perM2` is the density that gives.
 */
export function pointClouds(roots: THREE.Object3D[], total: number) {
  const skip = new Set(roots);
  const geos = roots.map((r) => surfaces(r, skip));
  const samplers = geos.map((g) => new MeshSurfaceSampler(new THREE.Mesh(g)).build());
  const areas = samplers.map((s) => s.distribution![s.distribution!.length - 1]);
  const perM2 = total / areas.reduce((a, b) => a + b, 0);
  const p = new THREE.Vector3();
  const clouds = samplers.map((sampler, i) => {
    const positions = new Float32Array(Math.round(areas[i] * perM2) * 3);
    for (let k = 0; k < positions.length; k += 3) {
      sampler.sample(p);
      p.toArray(positions, k);
    }
    geos[i].dispose();
    return cloudPoints(positions);
  });
  return { clouds, perM2 };
}

/** Sample a group's surfaces into a point cloud that lives in the group's local space. */
export const pointCloud = (group: THREE.Group, count: number) => pointClouds([group], count).clouds[0];

export default function createKit({ mobile }: SceneOptions): HeroScene {
  const scene = new THREE.Scene();
  scene.environmentIntensity = 0.85;
  const M = materials();
  const allMats = Object.values(M) as THREE.Material[];
  allMats.forEach((m) => { m.transparent = true; });

  // Lights: warm key with soft shadow, cool rim from behind.
  const key = new THREE.DirectionalLight(0xfff4e8, 2.2);
  key.position.set(-4, 7, 2);
  key.target.position.set(0, GROUND_Y, -3);
  scene.add(key.target);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.left = -8;
  key.shadow.camera.right = 8;
  key.shadow.camera.top = 8;
  key.shadow.camera.bottom = -8;
  key.shadow.radius = 6;
  key.shadow.bias = -0.0005;
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x9fb2ff, 1.6);
  rim.position.set(5, 3, -6);
  scene.add(rim);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xc9ced8, 0.6));

  const ground = new THREE.Mesh(new THREE.CircleGeometry(14, 64), new THREE.ShadowMaterial({ opacity: 0.12 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = GROUND_Y;
  ground.receiveShadow = true;
  scene.add(ground);

  const camera = buildCamera(M);
  camera.position.set(-0.5, 0.0, 1.2);
  camera.rotation.set(0, 1.4, 0);
  const drone = buildDrone(M);
  drone.group.position.set(1.0, 1.0, -3.0);
  drone.group.rotation.y = 0.5;
  const scanner = buildScanner(M);
  scanner.group.position.set(-0.4, 0, -7.0);
  scene.add(camera, drone.group, scanner.group);

  const n = mobile ? 3500 : 9000;
  const clouds = [
    pointCloud(camera, n),
    pointCloud(drone.group, Math.round(n * 0.8)),
    pointCloud(scanner.group, Math.round(n * 0.7)),
  ];
  camera.add(clouds[0]);
  drone.group.add(clouds[1]);
  scanner.group.add(clouds[2]);

  // The kit stands in a line that recedes from the viewer; scrolling flies the camera along it.
  const poses: Pose[] = [
    { pos: [-2.2, 2.0, 10.5], target: [0.3, 0.2, -2.6] }, // 0 intro: the whole kit
    { pos: [2.7, 0.75, 4.6], target: [-0.3, 0.0, 1.2] },  // 1 high-speed camera
    { pos: [3.4, 0.45, 0.4], target: [1.0, 0.95, -3.0] }, // 2 drone, from below the nose
    { pos: [2.8, 0.7, -3.4], target: [-0.4, -0.3, -7.0] },// 3 LiDAR scanner
    { pos: [5.9, 6.9, 10.0], target: [-1.8, -0.6, -3.2] }, // 4 everything as a point cloud
  ];

  const camBase = camera.rotation.y;
  const droneBase = drone.group.position.y;

  function update({ time, delta, chapter, blend, pointer }: FrameState) {
    // Idle motion
    camera.position.y = Math.sin(time * 0.8) * 0.04;
    camera.rotation.y = camBase + pointer.x * 0.12 + Math.sin(time * 0.3) * 0.04;
    camera.rotation.x = pointer.y * 0.06;
    drone.group.position.y = droneBase + Math.sin(time * 1.3) * 0.06;
    drone.group.rotation.z = Math.sin(time * 0.9) * 0.03 + pointer.x * 0.05;
    drone.group.rotation.x = Math.cos(time * 0.7) * 0.025 - pointer.y * 0.04;
    for (const p of drone.props) p.rotation.y += delta * 9 * p.userData.dir;
    scanner.head.rotation.y = time * 0.35;
    scanner.mirror.rotation.x = time * 6;

    // Scan: the laser shows during the scanner chapter; the kit turns to points after it.
    const scan = chapter === 2 ? blend : chapter === 3 ? 1 - blend * 0.6 : chapter > 3 ? 0.4 : 0;
    (scanner.laser.material as THREE.MeshBasicMaterial).opacity = 0.08 * scan;
    scanner.laser.visible = scan > 0.01;
    const cloud = chapter >= 3 ? (chapter === 3 ? blend : 1) : 0;
    const solid = 1 - THREE.MathUtils.smoothstep(cloud, 0.15, 0.75);
    for (const m of allMats) m.opacity = solid;
    for (const g of [camera, drone.group, scanner.group]) {
      g.traverse((o) => { if ((o as THREE.Mesh).isMesh && !o.userData.noSample) o.visible = solid > 0.01; });
    }
    for (const c of clouds) {
      (c.material as THREE.PointsMaterial).opacity = THREE.MathUtils.smoothstep(cloud, 0.25, 0.9);
      c.visible = cloud > 0.2;
    }
    if (cloud > 0.2) for (const c of clouds) c.rotation.y = Math.sin(time * 0.2) * 0.05;
  }

  function dispose() {
    scene.traverse((o) => {
      const m = o as THREE.Mesh;
      if (m.geometry) m.geometry.dispose();
      const mat = m.material as THREE.Material | THREE.Material[] | undefined;
      if (Array.isArray(mat)) mat.forEach((x) => x.dispose());
      else mat?.dispose();
    });
  }

  return { scene, poses, shadows: true, update, dispose };
}
