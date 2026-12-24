// The realistic objects (KEV-553): modelled in Blender (blender/models/*.py), built and compressed by
// scripts/build-models.sh. One mesh per object, one draw call per material
// (moving parts are separate meshes, for KEV-557). Units are metres, the
// front faces +z, up is +y. Colliders are simple boxes and cylinders in the same units.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { addGrain, addHexMesh } from './grain';
import { modelFile } from './files';
import type { ColliderDef } from './pile-parts';

export interface ModelDef {
  name: string;
  url: string;
  colliders: ColliderDef[];
  /** Surface grain for a material when its own name isn't the right row of the table in grain.ts. */
  finish?: Record<string, string>;
  /** For a model split into moving parts (KEV-557): its middle and size as one piece, copied from the single node of the unsplit,
   *  approved .glb (translation, scale). Compression gives every part a size of its own; this keeps the grain exactly as approved. */
  whole?: { at: [number, number, number]; size: number };
  /** Parts that only appear during its move, so they are hidden at rest. */
  hidden?: string[];
}

const box = (x0: number, x1: number, y0: number, y1: number, z0: number, z1: number): ColliderDef => ({
  kind: 'box', half: [(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2], pos: [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2],
});

/** Medium-format film camera with a prism finder. Moving parts: `crank` (film advance, turns about x)
 *  and on it `crank-handle` (folds out over its front end). */
export const STILL_CAMERA: ModelDef = {
  name: 'still camera',
  url: '/models/objects/still-camera.glb',
  whole: { at: [-0.0064, 0.06855, 0.01425], size: 0.08975 },
  colliders: [
    box(-0.0485, 0.05, 0, 0.088, -0.065, 0.064),
    box(-0.036, 0.04, 0.088, 0.135, -0.074, 0.05),
    { kind: 'cyl', r: 0.021, halfH: 0.009, pos: [-0.0575, 0.05, 0.029], axis: 'x' }, // winding crank
    { kind: 'cyl', r: 0.036, halfH: 0.02, pos: [0.004, 0.0474, 0.084], axis: 'z' },
  ],
};

/** Data centre graphics card: gold cover, no fans, lying on its back with the ribbed edge to the front and the bracket at the right. */
export const GRAPHICS_CARD: ModelDef = {
  name: 'graphics card',
  url: '/models/objects/graphics-card.glb',
  colliders: [
    box(-0.134, 0.133, 0, 0.039, -0.042, 0.061),
    box(0.132, 0.144, 0, 0.039, -0.062, 0.063), // bracket
  ],
};

/** 35 mm film camera: rear magazine, short viewfinder, prime lens, matte box. The lens points along +z.
 *  Moving parts: `spool-top` and `spool-bottom` (the magazine's knobs, turn about x);
 *  `focus-motor`, `iris-motor`, and the lens rings they drive, `focus-ring` and `iris-ring` (turn about z). */
export const CINEMA_CAMERA: ModelDef = {
  name: 'cinema camera',
  url: '/models/objects/cinema-camera.glb',
  whole: { at: [0.02195, 0.116405, -0.033228], size: 0.347333 },
  colliders: [
    box(-0.133, 0.046, 0, 0.18, -0.14, 0.067),
    box(-0.062, 0.05, -0.046, 0, -0.158, 0.15), // sliding base plate
    box(-0.1, 0.035, -0.045, 0.278, -0.378, -0.16), // magazine
    box(-0.034, -0.006, 0.18, 0.214, -0.11, 0.003), // handle
    { kind: 'cyl', r: 0.05, halfH: 0.06, pos: [0, 0.088, 0.127], axis: 'z' }, // lens
    box(-0.105, 0.105, 0.006, 0.17, 0.186, 0.27), // matte box
    box(0.057, 0.172, 0.14, 0.25, 0, 0.19), // viewfinder
  ],
};

/** Folding camera drone, arms and propellers open, standing on its feet. Moving parts: `prop-front-left`, `prop-front-right`,
 *  `prop-rear-left`, `prop-rear-right` (turn about y; the drone's own left and right), and `camera` (tilts about x). */
export const DRONE: ModelDef = {
  name: 'drone',
  url: '/models/objects/drone.glb',
  finish: { body: 'shell' },
  whole: { at: [0, 0.05, -0.0316605], size: 0.228621 },
  colliders: [
    box(-0.043, 0.043, 0.023, 0.1, -0.098, 0.107), // body
    box(-0.038, 0.038, 0.01, 0.062, 0.07, 0.122), // camera
    ...[-1, 1].flatMap((s): ColliderDef[] => [
      { kind: 'cyl', r: 0.014, halfH: 0.0405, pos: [s * 0.163, 0.0405, 0.081], axis: 'y' }, // front motor and leg
      { kind: 'cyl', r: 0.014, halfH: 0.0265, pos: [s * 0.1284, 0.0265, -0.1638], axis: 'y' }, // rear motor and foot
      box(s > 0 ? 0.04 : -0.15, s > 0 ? 0.15 : -0.04, 0.045, 0.07, 0.045, 0.08), // front arm
    ]),
  ],
};

/** Plasma film light standing on its skid bars, yoke locked up and leaning back. The lamp faces +z. */
export const PLASMA_LIGHT: ModelDef = {
  name: 'plasma light',
  url: '/models/objects/plasma-light.glb',
  finish: { body: 'powder', rubber: 'softgrip' },
  colliders: [
    box(-0.09, 0.09, 0, 0.22, -0.265, 0), // body and skid bars
    box(-0.075, 0.075, 0.22, 0.263, -0.066, 0), // block behind the lamp
    box(-0.014, 0.014, 0.239, 0.266, -0.166, -0.066), // carry handle
    { kind: 'cyl', r: 0.105, halfH: 0.045, pos: [0, 0.184, 0.055], axis: 'z' }, // reflector, narrow half
    { kind: 'cyl', r: 0.15, halfH: 0.025, pos: [0, 0.184, 0.125], axis: 'z' }, // and its wide half
    { kind: 'cyl', r: 0.176, halfH: 0.004, pos: [0, 0.184, 0.154], axis: 'z' }, // ring
    box(-0.101, 0.101, 0.36, 0.41, -0.23, -0.19), // yoke crossbar
  ],
};

/** 70-200 mm telephoto zoom standing on its tripod foot. The glass faces +z.
 *  Moving parts: `zoom-ring` (with its numbers) and `focus-ring` (turn about z). */
export const TELEPHOTO: ModelDef = {
  name: 'telephoto lens',
  url: '/models/objects/telephoto.glb',
  whole: { at: [0.00129441, 0.0585966, 0.0000500008], size: 0.11258 },
  colliders: [
    { kind: 'cyl', r: 0.044, halfH: 0.0385, pos: [0, 0.0737, 0.074], axis: 'z' }, // front barrel and zoom ring
    { kind: 'cyl', r: 0.042, halfH: 0.053, pos: [0, 0.0737, -0.0175], axis: 'z' }, // middle barrel
    { kind: 'cyl', r: 0.0346, halfH: 0.021, pos: [0, 0.0737, -0.0915], axis: 'z' }, // mount end
    box(-0.015, 0.015, 0, 0.01, -0.052, 0.0158), // foot
    box(-0.015, 0.015, 0.01, 0.034, -0.07, -0.042), // its stem
  ],
};

/** Timecode slate lying face up, sticks shut and away from us. Moving parts: `digits`
 *  (the display) and `clapper` (the upper stick, turns about y on its hinge screw). */
export const SLATE: ModelDef = {
  name: 'slate',
  url: '/models/objects/slate.glb',
  whole: { at: [-0.00248931, 0.0205818, -0.123197], size: 0.143564 },
  colliders: [
    box(-0.1395, 0.1395, 0, 0.033, -0.175, 0), // board
    box(-0.146, 0.141, 0.004, 0.0385, -0.247, -0.175), // sticks
  ],
};

/** An imaginary 10-inch mini rack, front toward +z. Moving parts: `screen`, `fan-left`, `fan-right`, and the `lamps-…`. */
export const MINI_RACK: ModelDef = {
  name: 'mini rack',
  url: '/models/objects/mini-rack.glb',
  whole: { at: [0, 0.26, 0.011], size: 0.26 },
  colliders: [box(-0.14, 0.14, 0, 0.478, -0.116, 0.146), box(-0.134, 0.134, 0.478, 0.511, -0.068, 0.064), box(-0.0585, 0.0585, 0.478, 0.5204, -0.0505, 0.0665)], // rack with its cables, handles, router
};

/** Drop bars on a display stand, tipped toward us, with a bike computer. Moving parts: `lever-left` and `lever-right` (the brakes, turn about x), and on `computer`
 *  (tipped; flat in its own frame) `rider`, `map-far`, and the speed's digits, all from blender/models/bike_computer.py. */
export const HANDLEBARS: ModelDef = {
  name: 'handlebars',
  url: '/models/objects/handlebars.glb',
  whole: { at: [0, 0.1475, -0.039], size: 0.271 },
  finish: { bartape: 'softgrip' },
  hidden: ['map-far', 'speed-dot', ...Array.from({ length: 10 }, (_, i) => `speed-${i}`)],
  colliders: [
    { kind: 'cyl', r: 0.061, halfH: 0.004, pos: [0, 0.004, -0.01], axis: 'y' }, // foot
    box(-0.02, 0.02, 0.008, 0.16, -0.05, 0.075), // post and stem
    box(-0.271, 0.271, 0.05, 0.29, -0.155, 0.02), // bars and levers
    box(-0.03, 0.03, 0.16, 0.28, -0.09, 0.02), // computer
  ],
};

/** Two-way studio monitor speaker. Moving parts: `woofer` (in and out along z) and `surround`, the rubber ring that stretches with it. */
export const SPEAKER: ModelDef = {
  name: 'speaker',
  url: '/models/objects/speaker.glb',
  whole: { at: [0, 0.144, -0.00497], size: 0.144 },
  colliders: [box(-0.0925, 0.0925, 0, 0.288, -0.12, 0.111)],
};

/** Upside-down shipping box with Zoë hiding under it (KEV-573), her end toward +x. Moving parts: `carton`, on it `face` (the real Zoë's, cut from her approved model) and on that `lids`, `lids-shut`, `eye-left`, and `eye-right`;
 *  `leg-0` to `leg-3` (front near, front far, back near, back far; they turn about z at the hip); and `bang`, the red "!". */
export const CARDBOARD_BOX: ModelDef = {
  name: 'cardboard box',
  url: '/models/objects/cardboard-box.glb',
  whole: { at: [0, 0.24375, 0], size: 0.2607 },
  hidden: ['face', 'lids-shut', 'bang'],
  colliders: [box(-0.26, 0.26, 0, 0.33, -0.19, 0.19)],
};

/** Black home espresso machine with an iPad on its stand; the front faces +z. The stream and the coffee are made in object-moves.ts. Parts for its move:
 *  `cup` (its inside floor), `chart` (the four lines), `playhead`, `button-start` and `button-stop` (one shows at a time), and the figures `clock` and `grams` with their stand-ins `figure-0` to `figure-9` and `figure-dot`. */
export const ESPRESSO_MACHINE: ModelDef = {
  name: 'espresso machine',
  url: '/models/objects/espresso-machine.glb',
  whole: { at: [0, 0.2683, 0.0431], size: 0.2683 },
  hidden: ['playhead', 'button-stop', 'figure-dot', ...Array.from({ length: 10 }, (_, i) => `figure-${i}`)],
  colliders: [
    box(-0.13, 0.13, 0, 0.077, -0.193, 0.193), // base and tray
    box(-0.112, 0.112, 0.077, 0.334, -0.188, 0.071), // body
    { kind: 'cyl', r: 0.059, halfH: 0.055, pos: [-0.034, 0.284, 0.113], axis: 'y' }, // group
    box(-0.141, 0.141, 0.334, 0.536, -0.05, 0.053), // iPad
  ],
};

/** Industrial lockstitch sewing machine on its cast bed. Boxes leave the space under the arm open.
 *  Moving parts: `needle-bar` (up and down), `take-up` (the thread lever, turns about x), and `handwheel` (turns about x). */
export const SEWING_MACHINE: ModelDef = {
  name: 'sewing machine',
  url: '/models/objects/sewing-machine.glb',
  whole: { at: [0.01827, 0.1572, 0.00003], size: 0.25683 },
  colliders: [
    box(-0.2385, 0.2385, 0, 0.045, -0.089, 0.089), // bed
    box(0.09, 0.275, 0.045, 0.261, -0.051, 0.067), // pillar, dial, reverse lever, and handwheel
    box(-0.13, 0.09, 0.17, 0.261, -0.051, 0.035), // arm
    box(-0.215, -0.13, 0.106, 0.289, -0.065, 0.08), // head, tension knob, and thread guard
  ],
};

/** Kraft sewing pattern the Tinker pieces sit on: scenery, so no colliders of its own. */
export const PATTERN_SHEET: ModelDef = { name: 'pattern sheet', url: '/models/objects/pattern-sheet.glb', colliders: [] };

/** Mixed-reality headset resting on its glass and band. Boxes leave the head space open. Moving part: `crown` (turns about its own slanted axis). */
export const HEADSET: ModelDef = {
  name: 'headset',
  url: '/models/objects/headset.glb',
  whole: { at: [0, 0.0509169586, -0.009101253], size: 0.115165222 },
  colliders: [
    box(-0.088, 0.088, 0, 0.12, -0.02, 0.115), // glass, frame and seal
    box(-0.09, -0.077, 0.03, 0.08, -0.07, -0.02), // arms
    box(0.077, 0.09, 0.03, 0.08, -0.07, -0.02),
    box(-0.065, 0.065, 0, 0.085, -0.122, -0.09), // band
  ],
};

/** 1980s desk terminal with its keyboard in front. Moving parts: `cursor`, and the letters it types, `type-0` to `type-7` (4 is the space, so there is none). */
export const TERMINAL: ModelDef = {
  name: 'terminal',
  url: '/models/objects/terminal.glb',
  hidden: [0, 1, 2, 3, 5, 6, 7].map((i) => `type-${i}`),
  colliders: [box(-0.151, 0.151, 0, 0.29, -0.24, 0.025), box(-0.165, 0.165, 0, 0.033, 0.049, 0.187)],
};

/** Desk monitor showing the demo: Zoë as a blocky photo on the left, as the crisp model on the right.
 *  Moving parts: `blocky` (lies over the crisp picture) and `divider`. */
export const MONITOR: ModelDef = {
  name: 'monitor',
  url: '/models/objects/monitor.glb',
  finish: { lens: 'none' }, // the webcam's glass
  colliders: [
    box(-0.3115, 0.3115, 0.12, 0.479, -0.054, 0.035), // display
    box(-0.076, 0.076, 0, 0.12, -0.093, 0.075), // stand
  ],
};

/** Clipboard lying flat, clip at the back. Moving part: `tick`, for the last box. */
export const CLIPBOARD: ModelDef = { name: 'clipboard', url: '/models/objects/clipboard.glb', hidden: ['tick'], finish: { kraft: 'hardboard' }, colliders: [box(-0.1145, 0.1145, 0, 0.012, -0.165, 0.159)] };

/** Tripod laser scanner standing on its base. Its nodes stay separate so they can move: `base`, `housing` (turns about y),
 *  and inside the housing `drum` (the mirror, turns about x). Each node's origin is its pivot. */
export const SCANNER: ModelDef = {
  name: 'laser scanner',
  url: '/models/objects/scanner.glb',
  finish: { body: 'shell' },
  colliders: [
    box(-0.1025, 0.107, 0, 0.057, -0.065, 0.071), // base
    box(-0.1905, 0.1905, 0.057, 0.219, -0.061, 0.061), // housing
    box(0.04, 0.06, 0.219, 0.258, -0.045, 0.045), // handle
  ],
};

/** Phone lying face up. Moving part: `blocks`, the picture on its screen. */
export const PHONE: ModelDef = { name: 'phone', url: '/models/objects/phone.glb', colliders: [box(-0.036, 0.036, 0, 0.0121, -0.075, 0.075)] };

/** Cutting mat the Film pieces sit on: scenery, so no colliders of its own. */
export const CUTTING_MAT: ModelDef = { name: 'cutting mat', url: '/models/objects/cutting-mat.glb', colliders: [] };

/** The headset's big curved glass: the shared room reflection is soft, so this adds crisp reflections of a few rows of small
 *  ceiling lights, which bend round the curve. They fade out before they get smaller than a pixel, so nothing sparkles.
 *  `userData.calm.value` (0 to 1) weakens all its reflections while something shows on the glass. */
function addCeilingLights(material: THREE.Material) {
  const calm = (material.userData.calm = { value: 0 });
  material.onBeforeCompile = (shader) => {
    shader.uniforms.calm = calm;
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nuniform float calm;');
    shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
{
  vec3 up = inverseTransformDirection(reflect(-geometryViewDir, geometryNormal), viewMatrix);
  vec2 q = up.xz / max(up.y, 0.08) / vec2(0.55, 0.8), cell = floor(q);
  float px = max(length(dFdx(q)), length(dFdy(q))), d = length((fract(q) - 0.5) * vec2(0.55, 0.8));
  float lit = (1.0 - smoothstep(0.045, 0.045 + min(px, 0.2), d)) * step(-3.5, cell.x) * step(cell.x, 2.5) * step(-2.5, cell.y) * step(cell.y, 1.5) * smoothstep(0.08, 0.25, up.y) * (1.0 - smoothstep(0.12, 0.35, px));
  float edge = 0.07 + 0.93 * pow(1.0 - saturate(dot(geometryNormal, geometryViewDir)), 5.0);
  reflectedLight.directSpecular += vec3(1.0, 0.96, 0.9) * lit * edge * 14.0;
  reflectedLight.directSpecular *= 1.0 - calm;
  reflectedLight.indirectSpecular *= 1.0 - calm;
}`);
  };
  material.customProgramCacheKey = () => 'visor';
}

/** Loads a card's models: downloads together, but unpacked one per frame so the page stays responsive while it happens. */
export async function loadModels(defs: ModelDef[]): Promise<THREE.Group[]> {
  const files = defs.map((d) => new THREE.FileLoader().setResponseType('arraybuffer').loadAsync(modelFile(d.url)) as Promise<ArrayBuffer>);
  files.forEach((f) => f.catch(() => {})); // a failure is reported below, when its turn comes
  const out: THREE.Group[] = [];
  for (const [i, d] of defs.entries()) {
    out.push(await loadModel(d, await files[i]));
    await breathe();
  }
  return out;
}

/** Lets the browser draw a frame and handle scrolling before the next piece of work. (Hidden tabs get no frames, hence the timer.) */
export const breathe = () => new Promise<void>((done) => {
  const t = setTimeout(done, 100);
  requestAnimationFrame(() => { clearTimeout(t); setTimeout(done, 0); });
});

/** Everything about a material but its colour and shine, if that is all that sets it apart: such parts can be drawn together. */
function plainKind(m: THREE.Material): string | null {
  const plain = m instanceof THREE.MeshStandardMaterial && !(m instanceof THREE.MeshPhysicalMaterial) && !m.transparent && !m.map && !m.alphaTest
    && m.blending === THREE.NormalBlending && !Object.hasOwn(m, 'onBeforeCompile') && m.emissive.getHex() === 0;
  return plain ? `plain ${m.side} ${m.flatShading}` : null;
}

/** One material for many plain ones: each point brings its own colour and shine. */
function together(like: THREE.MeshStandardMaterial): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ name: 'together', vertexColors: true, roughness: 1, metalness: 1, side: like.side, flatShading: like.flatShading });
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 shine;\nvarying vec2 vShine;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvShine = shine;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vShine;')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = vShine.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vShine.y;');
  };
  mat.customProgramCacheKey = () => 'together';
  return mat;
}

/** For models shown small and in one piece: joins all parts that can be drawn together, so there is far less to draw. */
function joined(scene: THREE.Group): THREE.Group {
  const parts = new Map<THREE.Material | string, THREE.Mesh[]>(), out = new THREE.Group();
  scene.traverseVisible((m) => { if (m instanceof THREE.Mesh) { const k = plainKind(m.material) ?? m.material; parts.set(k, [...(parts.get(k) ?? []), m]); } });
  const v = new THREE.Vector3(), turn = new THREE.Matrix3();
  for (const [kind, meshes] of parts) {
    const mixed = typeof kind === 'string', material = mixed ? together(meshes[0].material as THREE.MeshStandardMaterial) : kind;
    const count = meshes.reduce((n, m) => n + m.geometry.attributes.position.count, 0), geo = new THREE.BufferGeometry(), index: number[] = [];
    const uv = !mixed && meshes.every((m) => m.geometry.attributes.uv), col = mixed || meshes.every((m) => m.geometry.attributes.color);
    const at = new Float32Array(count * 3), up = new Float32Array(count * 3), st = new Float32Array(uv ? count * 2 : 0), tint = new Float32Array(col ? count * 3 : 0), shine = new Float32Array(mixed ? count * 2 : 0);
    let o = 0;
    for (const { geometry: g, matrixWorld, material: own } of meshes) {
      const p = g.attributes.position, n = g.attributes.normal, flip = matrixWorld.determinant() < 0, m = own as THREE.MeshStandardMaterial;
      turn.getNormalMatrix(matrixWorld);
      for (let i = 0; i < p.count; i++) {
        v.fromBufferAttribute(p, i).applyMatrix4(matrixWorld).toArray(at, (o + i) * 3);
        v.fromBufferAttribute(n, i).applyMatrix3(turn).normalize().toArray(up, (o + i) * 3);
        if (uv) { st[(o + i) * 2] = g.attributes.uv.getX(i); st[(o + i) * 2 + 1] = g.attributes.uv.getY(i); }
        if (col) {
          if (g.attributes.color && (!mixed || m.vertexColors)) v.fromBufferAttribute(g.attributes.color, i); else v.set(1, 1, 1);
          if (mixed) { v.x *= m.color.r; v.y *= m.color.g; v.z *= m.color.b; shine[(o + i) * 2] = m.roughness; shine[(o + i) * 2 + 1] = m.metalness; }
          v.toArray(tint, (o + i) * 3);
        }
      }
      const turns = g.index ? g.index.count : p.count, at2 = (i: number) => o + (g.index ? g.index.getX(i) : i);
      for (let i = 0; i < turns; i += 3) index.push(at2(i), at2(flip ? i + 2 : i + 1), at2(flip ? i + 1 : i + 2));
      o += p.count;
      g.dispose();
    }
    geo.setAttribute('position', new THREE.BufferAttribute(at, 3));
    geo.setAttribute('normal', new THREE.BufferAttribute(up, 3));
    if (uv) geo.setAttribute('uv', new THREE.BufferAttribute(st, 2));
    if (col) geo.setAttribute('color', new THREE.BufferAttribute(tint, 3));
    if (mixed) geo.setAttribute('shine', new THREE.BufferAttribute(shine, 2));
    geo.setIndex(index);
    const mesh = new THREE.Mesh(geo, material);
    mesh.name = material.name;
    mesh.renderOrder = meshes[0].renderOrder;
    mesh.receiveShadow = mesh.castShadow = true;
    out.add(mesh);
  }
  return out;
}

/** `small`: shown at toy size, in one piece: no surface grain (too fine to see there, and slow to get ready) and fewer, bigger parts. */
export async function loadModel(def: ModelDef, file?: ArrayBuffer, small = false): Promise<THREE.Group> {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const { scene } = file ? await loader.parseAsync(file, '') : await loader.loadAsync(modelFile(def.url));
  scene.updateMatrixWorld(true);
  const plain = small || import.meta.env.DEV && new URLSearchParams(location.search).has('nograin'); // dev only: compare without grain
  const used = new Set<THREE.Material>();
  scene.traverse((m) => {
    if (!(m instanceof THREE.Mesh)) return;
    if (!plain && def.whole && used.has(m.material)) m.material = m.material.clone(); // parts share materials, but grain is set up for one part
    used.add(m.material);
    m.castShadow = m.receiveShadow = true;
    // Compression stores positions in its own units; the mesh's scale turns them back into metres.
    if (['frontglass', 'innerglass', 'visorglass', 'sightglass'].includes(m.material.name)) {
      // See-through lens glass: normal blending fades its reflections along with it, so the glass vanishes.
      // This keeps reflections at full strength while what is behind still shows through.
      m.material.blending = THREE.CustomBlending;
      m.material.blendSrc = THREE.OneFactor;
      m.material.blendDst = THREE.OneMinusSrcAlphaFactor;
      m.material.depthWrite = false;
      m.renderOrder = m.material.name === 'innerglass' ? 1 : 2; // inner glass first, then the glass in front of it
    }
    if (m.material.name === 'visorglass') addCeilingLights(m.material);
    if (m.material.name === 'visorinner') m.material.color.setScalar(1 / 16); // stored brighter than it is, see BRIGHT in headset.py
    if (m.material.name === 'hexmesh') addHexMesh(m, m.matrixWorld);
    if (!plain) addGrain(m.material, m.matrixWorld.getMaxScaleOnAxis(), def.finish?.[m.material.name], def.whole && { size: def.whole.size, shift: new THREE.Vector3().setFromMatrixPosition(m.matrixWorld).sub(new THREE.Vector3(...def.whole.at)) });
  });
  def.hidden?.forEach((name) => { scene.getObjectByName(name)!.visible = false; });
  return small ? joined(scene) : scene;
}
