// The approved Zoë (KEV-562): the Meshy model with joints from blender/models/zoe_rig.py, driven by the same movement
// as the game's dog (zoe-rig.ts).
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { createMotion, LEGS, type Leg, type ZoeRig } from './zoe-rig';

/** The angles, in her side view, at which the game dog's three tail segments hang. The tail's movement was made on those. */
const HANGING = [-2.144, -2.144, -2.144];
/** The same for her upper and lower legs, which are nearly straight; the Meshy model stands with bent joints. */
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
    tailTurn: steps(segments.map((d, i) => wrap(HANGING[i] - Math.atan2(d.y, d.x)))),
    legTurn: { front: legTurn('frontR', STRAIGHT.front), hind: legTurn('hindR', STRAIGHT.hind) },
  });
  const mouth = new THREE.Object3D();
  mouth.position.set(0.57, 0.575, 0).sub(at.get(parts.head)!);
  parts.head.add(mouth);
  const mat = mesh.material as THREE.MeshStandardMaterial;
  return { ...parts, mesh, mouth, materials: [mat], animate, dispose() { mesh.geometry.dispose(); mat.map?.dispose(); mat.dispose(); } };
}
