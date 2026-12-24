// The approved Zoë (KEV-562): the Meshy model with joints from blender/models/zoe_rig.py, driven by the same movement
// as the game's dog (zoe-rig.ts). Her coat (blender/models/zoe_fur.py) is grown by zoe-model.ts and moves on her joints.
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { createEars, createEyes, createHeadCock } from './zoe-eyes';
import { loadZoe } from './zoe-model';
import { createMouth, WIDE } from './zoe-mouth';
import { createMotion, glide, LEGS, type Leg, type Manner, type ZoeRig } from './zoe-rig';

/** How the real Zoë moves, from Kevan's videos: tail always up and curled over her back, head low and reaching, long unhurried strides. */
export const HERS: Manner = {
  cadence: { walk: 0.78, trot: 0.8, canter: 0.88, gallop: 0.95 },
  travel: { walk: 0.36, trot: 0.41, canter: 0.42, gallop: 0.43 },
  reach: { walk: 0.3, trot: 0.36, canter: 0.3, gallop: 0.34 },
  tail: { calm: [-0.3, -0.55], happy: [-0.25, -0.35], run: [0.16, 0.25] },
  wag: { rate: 8, still: 2.6, moving: 1.9 },
  track: { front: 0.072, hind: 0.07 },
  hind: { ahead: 0.52, push: 1.35, from: 0.3, crouch: 0.45 },
  stance: 0.074,
  bow: { pitch: 0.39, ahead: 0.115, height: 0.045, paw: 0.89, neck: 0.3, head: 0.2 },
  pick: { trunk: 0.31, chest: 0.2, neck: 0.85, head: 0 },
  // Curled up with her chin on the floor and her tail round her, as she sleeps on the chair (IMG_5669, IMG_4610).
  // Worked out from where her chin, paws and tail should lie, not by hand: reference/zoe/tools/curl.js.
  nap: {
    at: [0.078, -0.064, -0.047],
    turns: {
      body: [-0.914, -0.011, 0.717], spine: [0.07, -0.093, -0.752], chest: [0.473, -0.698, -0.318], neck: [-0.05, 0.157, -0.96], head: [1.059, -0.604, 0.978],
      tail: [-0.047, 0.505, 0.671], tail2: [0.032, 0.231, 0.743], tail3: [0.1, 0.2, 0.714], tail4: [0.124, 0.157, 0.603], tail5: [0.096, 0.078, 0.325], tail6: [0.059, 0.041, 0.184],
      frontL: [0.098, 0.089, 2.499], frontL2: [-0.148, 0.039, -0.938], frontL3: [-0.275, -0.086, -0.497], frontLPad: [0.015, -0.01, -0.981],
      frontR: [-1.49, 0.147, 0.06], frontR2: [0.529, 0.035, 1.643], frontR3: [-0.975, -0.245, -1.471], frontRPad: [0.329, -0.606, -0.877],
      hindL: [0.152, -1.005, 0.435], hindL2: [-1.858, 0.393, 0.494], hindL3: [1.662, 0.381, 0.612], hindLPad: [0.361, -0.651, -1.167],
      hindR: [0.299, -0.329, 0.102], hindR2: [-0.471, 0.397, -1.206], hindR3: [0.275, 0.479, 1.624], hindRPad: [0.077, -0.623, -1.036],
    },
  },
};
/** The headset on her face, in her head joint's frame: position, length (all in model units), nose-up tilt. The glass faces her nose. */
export interface Worn { x: number; y: number; z: number; size: number; tilt: number; /** Leaning to one side, and turned to one side. */ roll?: number; turn?: number; /** Stretched across, up, and front to back, to fit a dog. */ wide?: number; tall?: number; deep?: number }
export const WORN: Worn = { x: 0.079, y: 0.032, z: 0.006, size: 0.245, tilt: 0, deep: 1.05 };
const ACROSS = new THREE.Vector3(0, 0, 1), UPWARD = new THREE.Vector3(0, 1, 0), AHEAD = new THREE.Vector3(1, 0, 0), spinQ = new THREE.Quaternion();
/** Try values out with sliders at /dev/zoe-headset. */
export function wearHeadset(obj: THREE.Object3D, length: number, h: Worn = WORN) {
  obj.position.set(h.x, h.y, h.z);
  obj.quaternion.setFromAxisAngle(UPWARD, h.turn ?? 0).multiply(spinQ.setFromAxisAngle(ACROSS, h.tilt)).multiply(spinQ.setFromAxisAngle(AHEAD, h.roll ?? 0)).multiply(spinQ.setFromAxisAngle(UPWARD, Math.PI / 2));
  obj.scale.set(h.wide ?? 1, h.tall ?? 1, h.deep ?? 1).multiplyScalar(h.size / length);
}
/** The angles at which the game dog's nearly straight upper and lower legs stand; the Meshy model's joints are bent. */
const STRAIGHT = { front: [-1.484, -1.583], hind: [-1.881, -1.848] };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** How far her lids hang when she's awake and at ease, 0 (wide open) to 1 (shut). Wide open, she stares. */
export const AT_EASE = 0.13;

/** How far her ears swing back or forward, radians: about 17 degrees. */
const EARS = 0.3;

/** Her lids follow the nap: they start down as she curls up, and are shut before she is fully asleep. */
export function shutLids(lids: Pick<THREE.Mesh, 'morphTargetInfluences'>, sleep: number, ease = AT_EASE) {
  const shut = THREE.MathUtils.lerp(ease, 1, THREE.MathUtils.smoothstep(sleep, 0.3, 0.85)), at = lids.morphTargetInfluences!;
  at[0] = 1 - Math.abs(2 * shut - 1); // half shut lies on the ball; straight from open to shut would cut through it
  at[1] = Math.max(0, 2 * shut - 1);
  return shut;
}

/** Warm brown to a thin dark ring, then the white; darker under the upper lid and at the rim, lighter low down where light falls through (IMG_5608, IMG_5290). */
function irisPicture() {
  const S = 512, m = S / 2, R = 206, c = document.createElement('canvas'), g = c.getContext('2d')!;
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const round = (r0: number, r1: number, stops: [number, string][]) => {
    const f = g.createRadialGradient(m, m, r0, m, m, r1);
    for (const [at, color] of stops) f.addColorStop(at, color);
    g.fillStyle = f;
    g.fillRect(0, 0, S, S);
  };
  c.width = c.height = S;
  // The white of the eye, warm and shaded: bright white would look frightened, and black looks like a button.
  round(R, m * 1.3, [[0, '#96877e'], [0.5, '#86756d'], [1, '#54423d']]);
  g.save();
  g.beginPath(); g.arc(m, m, R, 0, 7); g.clip();
  round(60, R, [[0, '#3f1f10'], [0.4, '#63361d'], [0.75, '#6a3a20'], [0.9, '#4a2614'], [1, '#1d0e08']]);
  for (let i = 0; i < 700; i++) { // fibres
    const a = rnd() * 6.2832, r0 = 84 + 26 * rnd(), r1 = Math.min(R - 12, r0 + 24 + 80 * rnd()), turn = (rnd() - 0.5) * 0.09;
    g.strokeStyle = `rgba(${['128,78,46', '108,62,36', '30,14,8'][Math.floor(rnd() * 3)]},${0.08 + 0.18 * rnd()})`;
    g.lineWidth = 0.8 + 1.4 * rnd();
    g.beginPath(); g.moveTo(m + r0 * Math.cos(a), m + r0 * Math.sin(a)); g.lineTo(m + r1 * Math.cos(a + turn), m + r1 * Math.sin(a + turn)); g.stroke();
  }
  round(86, 134, [[0, '#050303'], [0.4, 'rgba(6,3,2,0.82)'], [1, 'rgba(6,3,2,0)']]); // wide and soft-edged: a small sharp pupil stares
  g.restore();
  round(R - 12, R + 12, [[0, 'rgba(24,12,8,0)'], [0.5, 'rgba(24,12,8,0.75)'], [1, 'rgba(24,12,8,0)']]); // the iris melts into the white through a thin dark ring
  const lid = g.createLinearGradient(0, m - 170, 0, m + 50);
  lid.addColorStop(0, 'rgba(6,3,2,0.95)'); lid.addColorStop(0.5, 'rgba(6,3,2,0.55)'); lid.addColorStop(1, 'rgba(6,3,2,0)');
  g.fillStyle = lid;
  g.fillRect(0, 0, S, S);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/**
 * three.js keeps the joints in a picture and looks them up 16 times for every point, in every pass. With hair on her that is most of a
 * phone's work. She has few enough joints to hand over directly, which moves her exactly the same.
 */
function quickJoints<M extends THREE.Material>(m: M, skeleton: THREE.Skeleton): M {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey(), n = skeleton.bones.length;
  m.onBeforeCompile = (s, r) => {
    before.call(m, s, r);
    s.uniforms.joints = { get value() { return skeleton.boneMatrices; } } as THREE.IUniform; // three.js may swap the array, so always ask for it
    s.vertexShader = s.vertexShader.replace('#include <skinning_pars_vertex>', `
      uniform mat4 bindMatrix, bindMatrixInverse, joints[${n}];
      mat4 getBoneMatrix(const in float i) { return joints[int(i)]; }`);
  };
  m.customProgramCacheKey = () => `${key} joints ${n}`;
  return m;
}

/** A ball of radius 1 whose picture faces +z. */
function eyeball() {
  const g = new THREE.SphereGeometry(1, 48, 32), uv = g.attributes.uv, p = g.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, 0.5 + p.getX(i) * 0.6, 0.5 + p.getY(i) * 0.6); // past the picture's edge it stays dark
  return g;
}

export async function loadZoeRig(url: string, coatUrl: string, coat = 1): Promise<ZoeRig & { mesh: THREE.SkinnedMesh; lids(sleep: number, ease?: number): void; /** How far her lids are down now, 0 to 1. */ shut(): number; jaw(open: number): void }> {
  const [{ scene }, fur] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url), loadZoe(coatUrl, { coat })]);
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
  // Never used to leave her out (she is always drawn), but three.js would work it out from every hair, joint by joint: a tenth of a second.
  root.traverse((m) => { if (m instanceof THREE.SkinnedMesh) { m.frustumCulled = false; m.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.4, 0), 2); } });

  for (const m of [mesh, ...fur.hair]) {
    quickJoints(m.material as THREE.Material, mesh.skeleton);
    if (m.castShadow) m.customDepthMaterial = quickJoints(new THREE.MeshDepthMaterial(), mesh.skeleton);
  }

  // Her eyes (blender/models/zoe_eyes.py): glossy balls behind lids that slide shut.
  const lids = root.getObjectByName('lids') as THREE.Mesh;
  lids.receiveShadow = true;
  const lidMat = lids.material as THREE.MeshStandardMaterial, shut = { value: 0 };
  lidMat.onBeforeCompile = (s) => { // the hair on the shut lids fades in as they come down
    s.uniforms.shut = shut;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 _shut;\nvarying vec2 vShut;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvShut = _shut;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float shut;\nvarying vec2 vShut;')
      .replace('#include <map_fragment>', '#include <map_fragment>\nvec4 closed = texture2D(map, vShut);\ndiffuseColor.rgb = mix(diffuseColor.rgb, closed.rgb, closed.a * shut);');
  };
  // Her mouth (blender/models/zoe_mouth.py): lips, gums, throat, teeth and tongue, wet, in the colours they were built with.
  const inside = root.getObjectByName('mouth') as THREE.SkinnedMesh, wet = new THREE.MeshPhysicalMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.6, clearcoat: 0.35, clearcoatRoughness: 0.35 });
  (inside.material as THREE.Material).dispose();
  inside.material = wet;
  inside.frustumCulled = false;
  inside.receiveShadow = true;
  // Little of the room's light gets in past her lips.
  wet.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\niblIrradiance *= 0.7;\nradiance *= 0.3;\nclearcoatRadiance *= 0.3;'); };
  const ball = eyeball(), eyeMat = new THREE.MeshPhysicalMaterial({ map: irisPicture(), roughness: 0.6, clearcoat: 1, clearcoatRoughness: 0.08 });
  // Her brow and lids keep most of the room off a real eye; without this its reflection clouds the pupil.
  // One soft glint, above and beside each pupil on the side facing whoever is looking, wherever she turns.
  eyeMat.onBeforeCompile = (s) => {
    s.uniforms.gaze = glintAt;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec3 gaze;\nvarying vec3 vGaze;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvGaze = normalMatrix * gaze;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGaze;').replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\nclearcoatRadiance *= 0.15;')
      .replace('#include <opaque_fragment>', 'outgoingLight += vec3(1.0, 0.97, 0.92) * 0.8 * smoothstep(0.985, 0.995, dot(normal, normalize(normalize(vViewPosition) + 1.3 * normalize(vGaze) + vec3(0.12, 0.5, 0.0))));\n#include <opaque_fragment>');
  };
  const eyes: { eye: THREE.Mesh; rest: THREE.Quaternion }[] = [], glintAt = { value: new THREE.Vector3(0, 0, 1) }; // the glint stays put while the eye turns under it
  for (const name of ['eyeR', 'eyeL']) {
    const spot = root.getObjectByName(name)!, eye = new THREE.Mesh(ball, eyeMat);
    eye.scale.setScalar(spot.userData.radius);
    eye.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...(spot.userData.gaze as THREE.Vector3Tuple)));
    spot.add(eye);
    eyes.push({ eye, rest: eye.quaternion.clone() });
  }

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
  const neck = get('neck'), jaw = get('jaw'), hold = createMouth();
  const openMouth = (open: number) => { jaw.rotation.set(0, 0, -WIDE * open); inside.visible = open > 0.004; };
  const move = createMotion({
    ...parts, bones, at, blades, pads, v2: true, neck, ears: [get('earL'), get('earR')],
    wagAxis: segments.map((d) => new THREE.Vector3(d.y, -d.x, 0).normalize()),
    headYaw: 0,
    pad: { front: ahead('frontR'), hind: ahead('hindR'), height: at.get(pads.get('frontR')!)!.y },
    manner: HERS,
    legTurn: { front: legTurn('frontR', STRAIGHT.front), hind: legTurn('hindR', STRAIGHT.hind) },
  });
  const closeEyes = (sleep: number, ease?: number) => { shut.value = shutLids(lids, sleep, ease); };
  const live = createEyes(), cock = createHeadCock(), listen = createEars(), ears = [get('earL'), get('earR')], turn = new THREE.Quaternion(), tilt = new THREE.Euler();
  const bliss = glide(5);
  const mouth = new THREE.Object3D(), hinge = at.get(jaw)!.clone().sub(at.get(parts.head)!), grip = new THREE.Vector3(0.57, 0.575, 0).sub(at.get(parts.head)!), across = new THREE.Vector3(0, 0, 1);
  mouth.position.copy(grip);
  const animate: ZoeRig['animate'] = (dt, s) => { 
    move(dt, s);
    const standing = !s.still && !s.carry && s.speed < 0.05 && Math.max(s.bow, s.dip ?? 0, s.sleep ?? 0, s.pet ?? 0, s.stretch ?? 0, Math.abs(s.turn ?? 0), Math.abs(s.look)) < 0.05;
    const tip = cock(dt, standing) * (s.still ? 0 : 1 - Math.min(1, (s.sleep ?? 0) / 0.3)); // the nap is posed exactly; nothing may be added to it
    neck.rotation.x += tip * 0.3;
    parts.head.rotation.x += tip * 0.7;
    parts.head.rotation.y -= tip * 0.12;
    const sleep = s.sleep ?? 0, look = live(dt, !s.still && sleep < 0.3);
    const content = bliss(dt, s.still ? 0 : s.pet ?? 0); // petted: ears back and eyes half shut
    const toward = -0.95 * EARS * content + (1 - content) * listen(dt, !s.still && sleep < 0.05 && s.speed < 1) * (s.still ? 0 : 1 - Math.min(1, sleep / 0.3)) * EARS;
    ears.forEach((ear, i) => { ear.rotation.y += (i ? 1 : -1) * toward * 0.8; ear.rotation.z += toward; }); // + is forward, for both
    closeEyes(sleep, AT_EASE + (1 - AT_EASE) * Math.max(look.blink, 0.5 * content));
    turn.setFromEuler(tilt.set(-look.up, look.side, 0));
    for (const { eye, rest } of eyes) eye.quaternion.copy(rest).multiply(turn);
    glintAt.value.set(0, 0, 1).applyQuaternion(turn.invert());
    const open = hold(dt, s);
    openMouth(open);
    mouth.position.copy(grip).sub(hinge).applyAxisAngle(across, -WIDE * open / 2).add(hinge); // what she holds sits midway between her jaws
  };
  parts.head.add(mouth);
  return { ...parts, mesh, lids: closeEyes, shut: () => shut.value, jaw: openMouth, mouth, materials: [mat, eyeMat, lidMat, wet, ...fur.hair.map((m) => m.material as THREE.Material)], animate, dispose() { for (const m of [mesh, ...fur.hair]) m.customDepthMaterial?.dispose(); fur.dispose(); mesh.geometry.dispose(); for (const m of [mat, eyeMat, lidMat, wet]) { m.map?.dispose(); m.dispose(); } ball.dispose(); lids.geometry.dispose(); inside.geometry.dispose(); } };
}
