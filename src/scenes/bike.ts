// "Capture to stream": Kevan's gravel bike (see bike-parts.ts), built in code with no downloaded
// models and no logos. Scrolling peels it back the way a 3D pipeline sees it: streaming in, next
// to a blocky heavy file, as a wireframe around a glowing bike computer, and finally as the point
// cloud a scanner captured. A seam plane (local clipping) splits solid from the rest.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { buildScanner, cloudPoints, materials, mesh, pointClouds, strut } from './kit';
import { CLAMP, bikeMaterials, buildBike, v } from './bike-parts';
import type { FrameState, HeroScene, Pose, SceneOptions } from './types';

const ACCENT = 0x2a4bff;
const GRID = 0.036; // voxel size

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

/** Bike computer on an out-front mount. It has its own seam, so it can stay solid in the rider's-view chapter. */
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

/** Quantize a point cloud into cubes, in the cloud's own space: the "heavy, blocky file" look. */
function voxels(cloud: THREE.Points, grid: number, mat: THREE.Material) {
  const pos = cloud.geometry.getAttribute('position') as THREE.BufferAttribute;
  const cells = new Map<string, THREE.Vector3>();
  for (let i = 0; i < pos.count; i++) {
    const x = Math.round(pos.getX(i) / grid), y = Math.round(pos.getY(i) / grid), z = Math.round(pos.getZ(i) / grid);
    const key = `${x},${y},${z}`;
    if (!cells.has(key)) cells.set(key, v(x * grid, y * grid, z * grid));
  }
  const boxes = new THREE.InstancedMesh(new THREE.BoxGeometry(grid * 0.9, grid * 0.9, grid * 0.9), mat, cells.size);
  const m = new THREE.Matrix4();
  let i = 0;
  for (const p of cells.values()) boxes.setMatrixAt(i++, m.makeTranslation(p.x, p.y, p.z));
  boxes.userData.noEdges = boxes.userData.noSample = true;
  boxes.visible = false;
  return boxes;
}

/** A root's hard edges (leaving out the subtrees in `skip`), merged into one line set: the wireframe look. */
function wireframe(root: THREE.Object3D, mat: THREE.LineBasicMaterial, skip: Set<THREE.Object3D>) {
  root.updateMatrixWorld(true);
  const inv = root.matrixWorld.clone().invert();
  const parts: THREE.BufferGeometry[] = [];
  const visit = (o: THREE.Object3D) => {
    if (o !== root && skip.has(o)) return;
    const m = o as THREE.Mesh;
    if (m.isMesh && !m.userData.noEdges) parts.push(new THREE.EdgesGeometry(m.geometry, 10).applyMatrix4(inv.clone().multiply(m.matrixWorld)));
    o.children.forEach(visit);
  };
  visit(root);
  const lines = new THREE.LineSegments(mergeGeometries(parts), mat);
  parts.forEach((p) => p.dispose());
  lines.visible = false;
  return lines;
}

export default function createBike({ mobile }: SceneOptions): HeroScene {
  const scene = new THREE.Scene();
  scene.environmentIntensity = 1;

  // The seam: solid keeps x <= seam, every other look keeps x >= seam. Both planes are set in
  // the bike's own space each frame, so the seam turns with the bike when it's spun.
  const solidClip = new THREE.Plane(v(-1, 0, 0), 1);
  const otherClip = new THREE.Plane(v(1, 0, 0), -1);
  const toRear = v(-1, 0, 0);
  const toFront = v(1, 0, 0);
  const computerClip = new THREE.Plane(v(-1, 0, 0), 1);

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

  const { group: bike, roll: rollBike, shadowMats, movers, chain } = buildBike(B);
  const shadowBase = shadowMats.map((m) => m.opacity);
  const ao = { strength: 1 };
  const computer = buildComputer();
  for (const m of computer.mats) m.clippingPlanes = [computerClip];
  bike.add(computer.group);
  scene.add(bike);

  // Dev only, for measuring against a reference model in the gitignored reference/ folder:
  // ?ref=ghost lays it over our bike, ?ref=only swaps it in, ?ref=ours holds our bike still too.
  const ref = import.meta.env.DEV ? new URLSearchParams(location.search).get('ref') : null;
  if (ref === 'ghost' || ref === 'only') {
    import('three/addons/loaders/GLTFLoader.js').then(({ GLTFLoader }) =>
      new GLTFLoader().load('/reference/canyon_aeroad__road_bike.glb', ({ scene: model }) => {
        const ghost = ref === 'ghost';
        const mat = new THREE.MeshStandardMaterial({ color: 0xd9925b, roughness: 0.6, transparent: ghost, opacity: ghost ? 0.4 : 1, depthWrite: !ghost });
        model.traverse((o) => {
          if (!(o as THREE.Mesh).isMesh) return;
          (o as THREE.Mesh).material = mat;
          o.frustumCulled = false;
        });
        if (!ghost) for (const m of [...(Object.values(B) as THREE.Material[]), ...computer.mats]) m.visible = false;
        bike.add(model);
      }),
    );
  }

  // Points, blocks and wireframe. Each moving part (wheels, cranks, pedals, pulleys) gets its own
  // as children, so they turn with it; the chain's ride along its path.
  const cloudMat = new THREE.PointsMaterial({ size: 0.011, vertexColors: true, transparent: true, opacity: 0, depthWrite: false, clippingPlanes: [otherClip] });
  const blockMat = new THREE.MeshStandardMaterial({ color: 0x9aa4bf, roughness: 0.6, metalness: 0.1, transparent: true, opacity: 0, clippingPlanes: [otherClip] });
  const lineMat = new THREE.LineBasicMaterial({ color: ACCENT, transparent: true, opacity: 0, clippingPlanes: [otherClip] });
  const roots = [bike, ...movers];
  const skip = new Set(roots);
  const { clouds, perM2 } = pointClouds(roots, mobile ? 12000 : 30000);
  const lines = roots.map((root) => wireframe(root, lineMat, skip));
  const blocks = clouds.map((cloud) => {
    (cloud.material as THREE.Material).dispose();
    cloud.material = cloudMat;
    return voxels(cloud, GRID, blockMat);
  });
  roots.forEach((root, i) => root.add(clouds[i], blocks[i], lines[i]));

  // Chain: points scattered around its path (about 32 mm of surface per metre) and a row of blocks.
  const chainCount = Math.round(perM2 * chain.length * 0.032);
  const chainS = Float32Array.from({ length: chainCount }, () => Math.random() * chain.length);
  const chainOff = Float32Array.from({ length: chainCount * 2 }, (_, i) => (Math.random() - 0.5) * (i % 2 ? 0.01 : 0.009));
  const chainCloud = cloudPoints(new Float32Array(chainCount * 3));
  (chainCloud.material as THREE.Material).dispose();
  chainCloud.material = cloudMat;
  const chainBlocks = new THREE.InstancedMesh(new THREE.BoxGeometry(GRID * 0.9, GRID * 0.9, GRID * 0.9), blockMat, Math.floor(chain.length / GRID));
  chainBlocks.visible = false;
  for (const o of [chainCloud, chainBlocks]) o.frustumCulled = false; // they move, so stored bounds go stale
  bike.add(chainCloud, chainBlocks);
  clouds.push(chainCloud);
  blocks.push(chainBlocks);
  const P = v(0, 0, 0), Q = v(0, 0, 0), m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), one = v(1, 1, 1), zAxis = v(0, 0, 1);
  let chainAt = NaN;
  function syncChain() {
    const t = chain.travel();
    if (t === chainAt) return;
    chainAt = t;
    const pos = chainCloud.geometry.getAttribute('position') as THREE.BufferAttribute;
    for (let i = 0; i < chainCount; i++) {
      chain.at(chainS[i] + t, P);
      chain.at(chainS[i] + t + 0.002, Q).sub(P).normalize();
      pos.setXYZ(i, P.x - Q.y * chainOff[2 * i], P.y + Q.x * chainOff[2 * i], P.z + chainOff[2 * i + 1]);
    }
    pos.needsUpdate = true;
    for (let j = 0; j < chainBlocks.count; j++) {
      chain.at(j * GRID + t, P);
      chain.at(j * GRID + t + 0.002, Q);
      q.setFromAxisAngle(zAxis, Math.atan2(Q.y - P.y, Q.x - P.x));
      chainBlocks.setMatrixAt(j, m4.compose(P, q, one));
    }
    chainBlocks.instanceMatrix.needsUpdate = true;
  }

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

  // Per chapter: seam x, points, voxels, wireframe, scanner, and computer focus (it stays solid
  // while the rest of the bike is wireframe).
  const looks = [
    [1.0, 0, 0, 0, 0, 0],
    [0.18, 1, 0, 0, 0, 0],
    [0.0, 0, 1, 0, 0, 0],
    [-1.0, 0, 0, 1, 0, 1],
    [-1.0, 1, 0, 0.15, 1, 0],
  ];
  const now = looks[0].slice();
  let roll = 0; // wheel speed in rad/s, kicked by spinning the bike

  function update({ time, delta, chapter, blend, pointer, spin }: FrameState) {
    const from = looks[chapter];
    const to = looks[Math.min(chapter + 1, looks.length - 1)];
    for (let k = 0; k < now.length; k++) now[k] = from[k] + (to[k] - from[k]) * blend;
    const [seam, points, vox, wire, scan, focus] = now;

    bike.rotation.y = ref ? 0 : pointer.x * 0.12 + Math.sin(time * 0.25) * 0.04 + spin.angle;
    // Fidget: a hard spin also sets the wheels and cranks turning, and they coast down.
    roll = Math.max(roll * Math.exp(-delta * 0.7), Math.min(40, Math.abs(spin.velocity) * 3));
    if (roll * delta > 1e-5) rollBike(roll * delta);
    bike.updateMatrixWorld();
    solidClip.set(toRear, seam).applyMatrix4(bike.matrixWorld);
    otherClip.set(toFront, -seam).applyMatrix4(bike.matrixWorld);
    computerClip.set(toRear, seam + (1.5 - seam) * focus).applyMatrix4(bike.matrixWorld);
    const seamOn = 1 - THREE.MathUtils.smoothstep(Math.abs(seam), 0.7, 0.95);
    seamGlow.position.x = seam;
    (seamGlow.material as THREE.MeshBasicMaterial).opacity = 0.14 * seamOn;
    seamGlow.visible = seamOn > 0.01;
    // Ambient occlusion and contact shadows only while the bike is fully solid.
    ao.strength = THREE.MathUtils.smoothstep(seam, 0.9, 1.0);
    shadowMats.forEach((m, i) => { m.opacity = shadowBase[i] * ao.strength; });

    cloudMat.opacity = points;
    blockMat.opacity = vox;
    lineMat.opacity = wire * 0.8;
    for (const c of clouds) c.visible = points > 0.01;
    for (const b of blocks) b.visible = vox > 0.01;
    for (const l of lines) l.visible = wire > 0.01;
    if (points > 0.01 || vox > 0.01) syncChain();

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

  return { scene, poses, shadows: true, ao, update, dispose };
}
