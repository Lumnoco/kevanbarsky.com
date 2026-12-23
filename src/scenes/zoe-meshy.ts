// The approved Zoë (KEV-562): the Meshy model with joints from blender/models/zoe_rig.py, driven by the same movement
// as the game's dog (zoe-rig.ts). Her coat (blender/models/zoe_fur.py) is grown by zoe-model.ts and moves on her joints.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { loadZoe } from './zoe-model';
import { createMotion, LEGS, type Leg, type Manner, type ZoeRig } from './zoe-rig';

/** How the real Zoë moves, from Kevan's videos: tail always up and curled over her back, head low and reaching, long unhurried strides. */
const HERS: Manner = {
  cadence: { walk: 0.78, trot: 0.8, canter: 0.88, gallop: 0.95 },
  travel: { walk: 0.36, trot: 0.41, canter: 0.42, gallop: 0.43 },
  reach: { walk: 0.3, trot: 0.36, canter: 0.3, gallop: 0.34 },
  tail: { calm: [-0.3, -0.55], happy: [-0.25, -0.35], run: [0.16, 0.25] },
  wag: { rate: 8, still: 2.6, moving: 1.9 },
  track: { front: 0.072, hind: 0.07 },
  hind: { ahead: 0.52, push: 1.35, from: 0.3, crouch: 0.45 },
  stance: 0.074,
  bow: { pitch: 0.39, ahead: 0.115, height: 0.045, paw: 0.89, neck: 0.3, head: 0.2 },
  // Curled up with her chin on the floor and her tail round her, as she sleeps on the chair (IMG_5669, IMG_4610).
  // Worked out from where her chin, paws and tail should lie, not by hand: reference/zoe/tools/curl.js.
  nap: {
    at: [0.06, -0.175, -0.08],
    turns: {
      body: [-1.084, 0.637, 1.043], spine: [0.043, -0.692, -0.645], chest: [0.071, -1.005, -0.386], neck: [-0.296, 0.679, -0.771], head: [1.607, -0.352, 1.246],
      tail: [-0.001, -0.466, 0.484], tail2: [0.019, 0.126, 0.709], tail3: [0.246, 0.422, 0.592], tail4: [0.221, 0.29, 0.636], tail5: [0.077, 0.07, 0.44], tail6: [0.007, 0.005, 0.199],
      frontL: [1.667, 0.672, 1.34], frontL2: [-0.793, 0.382, -0.101], frontL3: [-0.505, 0.178, 0.156], frontLPad: [-0.201, 0.427, -0.938],
      frontR: [-1.235, -0.722, 1.468], frontR2: [1.394, 0.026, 0.426], frontR3: [-1.261, -0.232, -1.359], frontRPad: [0.345, -0.54, -0.867],
      hindL: [-1.206, -0.778, -0.276], hindL2: [0.36, -0.493, 0.03], hindL3: [0.122, -0.075, -0.389], hindLPad: [0.14, 0.001, -1.192],
      hindR: [-0.786, -0.548, -0.269], hindR2: [0.143, -0.383, -0.246], hindR3: [0.495, 0.107, 0.212], hindRPad: [-0.05, -0.335, -1.114],
    },
  },
};
/** The angles at which the game dog's nearly straight upper and lower legs stand; the Meshy model's joints are bent. */
const STRAIGHT = { front: [-1.484, -1.583], hind: [-1.881, -1.848] };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

export async function loadZoeRig(url: string, coatUrl: string, coat = 1): Promise<ZoeRig & { mesh: THREE.SkinnedMesh }> {
  const [{ scene }, fur] = await Promise.all([new GLTFLoader().loadAsync(url), loadZoe(coatUrl, { coat })]);
  const root = new THREE.Group();
  root.name = 'zoe';
  root.add(...scene.children);
  root.updateMatrixWorld(true);
  const mesh = root.getObjectByProperty('isSkinnedMesh', true) as THREE.SkinnedMesh;
  mesh.frustumCulled = false; // she moves beyond the shape she was built in
  mesh.castShadow = mesh.receiveShadow = true;

  // The picture still shows the solid clumps; under the hair, her skin takes the hair's colours instead.
  const mat = mesh.material as THREE.MeshStandardMaterial;
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 _paint;\nvarying vec4 vPaint;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvPaint = _paint;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vPaint;')
      .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb = mix(diffuseColor.rgb, pow(vPaint.rgb, vec3(2.2)) * 0.6, vPaint.a);');
  };
  for (const m of fur.hair) { m.bind(mesh.skeleton, new THREE.Matrix4()); root.add(m); }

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
  const tail = ['tail', 'tail2', 'tail3', 'tail4', 'tail5', 'tail6'].map(get), spots = tail.map((b) => at.get(b)!);
  const segments = spots.map((p, i) => (i < 5 ? spots[i + 1].clone().sub(p) : p.clone().sub(spots[4])));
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
  return { ...parts, mesh, mouth, materials: [mat, ...fur.hair.map((m) => m.material as THREE.Material)], animate, dispose() { fur.dispose(); mesh.geometry.dispose(); mat.map?.dispose(); mat.dispose(); } };
}
