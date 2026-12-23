// The approved Zoë (KEV-562): the Meshy model with joints from blender/models/zoe_rig.py, driven by the same movement
// as the game's dog (zoe-rig.ts).
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { createMotion, LEGS, type Leg, type Manner, type ZoeRig } from './zoe-rig';

/** How the real Zoë moves, from Kevan's videos: tail always up and curled over her back, head low and reaching, long unhurried strides. */
const HERS: Manner = {
  cadence: { walk: 0.78, trot: 0.8, canter: 0.88, gallop: 0.95 },
  travel: { walk: 0.36, trot: 0.41, canter: 0.42, gallop: 0.43 },
  reach: { walk: 0.3, trot: 0.36, canter: 0.3, gallop: 0.34 },
  tail: { calm: [-0.38, -0.12, -0.26], happy: [-0.3, -0.12, -0.2], run: [0.16, 0.06, 0.1] },
  wag: { rate: 9, still: 0.8, moving: 0.45 },
  bow: 0.004,
  nap: {
    lift: -0.26, pitch: 0.25, spine: [0, -0.12, -0.05], chest: [0, -0.1, -0.05], neck: [0, -0.1, -0.05], head: [-0.08, -0.12, -0.1],
    front: [[0, 0, 0.15], [0, 0, 1.04], [0, 0, -0.35], [0, 0, -0.9]], hind: [[-0.18, 0, 0.94], [0, 0, -1.45], [0, 0, 1.52], [0, 0, -1.2]],
    tail: [[0, 0.35, 0.45], [0, 0.45, 0.25], [0, 0.45, 0.05]],
  },
};
/** The angles at which the game dog's nearly straight upper and lower legs stand; the Meshy model's joints are bent. */
const STRAIGHT = { front: [-1.484, -1.583], hind: [-1.881, -1.848] };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

export async function loadZoeRig(url: string): Promise<ZoeRig & { mesh: THREE.SkinnedMesh }> {
  const { scene } = await new GLTFLoader().loadAsync(url);
  const root = new THREE.Group();
  root.name = 'zoe';
  root.add(...scene.children);
  root.updateMatrixWorld(true);
  const mesh = root.getObjectByProperty('isSkinnedMesh', true) as THREE.SkinnedMesh;
  mesh.frustumCulled = false; // she moves beyond the shape she was built in
  mesh.castShadow = mesh.receiveShadow = true;

  const bones = mesh.skeleton.bones, named = new Map(bones.map((b) => [b.name, b]));
  const get = (name: string) => {
    const b = named.get(name);
    if (!b) throw new Error(`${url} has no joint "${name}"`);
    return b;
  };
  const at = new Map(bones.map((b) => [b, b.getWorldPosition(new THREE.Vector3())]));
  const legs = Object.fromEntries(LEGS.map((l) => [l, [get(l), get(l + '2'), get(l + '3')]])) as ZoeRig['legs'];
  const pads = new Map<Leg, THREE.Bone>(LEGS.map((l) => [l, get(l + 'Pad')]));
  const blades = new Map<Leg, THREE.Bone>((['frontL', 'frontR'] as Leg[]).map((l) => [l, get(l + 'Blade')]));
  const tail = [get('tail'), get('tail2'), get('tail3')];
  const [a, b, c] = tail.map((t) => at.get(t)!), end = c.clone().multiplyScalar(2).sub(b);
  const segments = [b.clone().sub(a), c.clone().sub(b), end.sub(c)];
  // Turn each segment by what the joints before it haven't already. Paws stay flat, as both dogs stand.
  const steps = (off: number[]) => off.map((o, i) => o - (off[i - 1] ?? 0));
  const angle = (from: THREE.Vector3, to: THREE.Vector3) => Math.atan2(to.y - from.y, to.x - from.x);
  const legTurn = (l: Leg, like: number[]) => { const [u, k, f] = legs[l].map((x) => at.get(x)!); return steps([wrap(like[0] - angle(u, k)), wrap(like[1] - angle(k, f)), 0]); };
  const ahead = (l: Leg) => at.get(pads.get(l)!)!.x - at.get(legs[l][2])!.x;
  const parts = { root, body: get('body'), spine: get('spine'), chest: get('chest'), head: get('head'), tail, legs };
  const animate = createMotion({
    ...parts, bones, at, blades, pads, v2: true, neck: get('neck'), ears: [get('earL'), get('earR')],
    wagAxis: segments.map((d) => new THREE.Vector3(d.y, -d.x, 0).normalize()),
    headYaw: 0,
    pad: { front: ahead('frontR'), hind: ahead('hindR'), height: at.get(pads.get('frontR')!)!.y },
    manner: HERS,
    legTurn: { front: legTurn('frontR', STRAIGHT.front), hind: legTurn('hindR', STRAIGHT.hind) },
  });
  const mouth = new THREE.Object3D();
  mouth.position.set(0.57, 0.575, 0).sub(at.get(parts.head)!);
  parts.head.add(mouth);
  const mat = mesh.material as THREE.MeshStandardMaterial;
  return { ...parts, mesh, mouth, materials: [mat], animate, dispose() { mesh.geometry.dispose(); mat.map?.dispose(); mat.dispose(); } };
}
