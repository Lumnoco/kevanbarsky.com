// Where Zoë plays (KEV-562): a meadow in a Pacific Northwest forest, with Mount Rainier beyond. The camera never moves, so the place is
// a picture, put together from two real photographs (scripts/compose-clearing.mjs). Only what
// has to answer to her is live: the shadows on the ground, and some grass that stands in front of her paws and the toys.
import * as THREE from 'three';
import { shadersBuilt } from './eyesight';
import { modelFile } from './files';

export interface Clearing { group: THREE.Group; /** `about`: where she and the toys are, each as x, z, and how far round it grass is needed. */ step(dt: number, about: THREE.Vector3[]): void; dispose(): void }
/** What each picture covers, in degrees: either side, above, and below. The same numbers as in compose-clearing.mjs. */
const VIEW = { desktop: { side: 41, top: 17, bottom: -33 }, phone: { side: 28, top: 23, bottom: -39 } };

/** Degrees below eye level where the picture's lawn turns to tall grass, and where the grass ends (LAWN.edge in compose-clearing.mjs, and a bit). */
const TALL = 12.2, EDGE = 6.3;
/** Where the sun stood in the meadow's photograph: turned from straight ahead (to the right), and up. */
// In the photograph it stands at 154, nearly behind you, which hides every toy's shadow behind the toy. Here it is further round to the side.
const SUN = { turn: 128, up: 27.1 };
export const sunward = () => new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(90 - SUN.up), THREE.MathUtils.degToRad(180 - SUN.turn));

const SPOTS = 7;

function chance(seed: number) { return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646; }

/** A bright morning on the light theme, dusk on the dark one. */
export async function loadPicture(mobile: boolean, light: boolean) {
  const map = await new THREE.TextureLoader().loadAsync(modelFile(`/models/clearing-${mobile ? 'phone' : 'desktop'}-${light ? 'morning' : 'dusk'}.webp`));
  map.colorSpace = THREE.SRGBColorSpace;
  map.generateMipmaps = false;
  map.minFilter = THREE.LinearFilter;
  return map;
}

/** The light of the meadow itself, all the way round, for her coat and the things she fetches. */
export async function loadLight(renderer: THREE.WebGLRenderer, light: boolean) {
  const make = new THREE.PMREMGenerator(renderer), ready = warmLight(renderer, make);
  const around = await new THREE.TextureLoader().loadAsync(modelFile(`/models/clearing-light-${light ? 'morning' : 'dusk'}.webp`));
  around.colorSpace = THREE.SRGBColorSpace;
  around.mapping = THREE.EquirectangularReflectionMapping;
  await ready;
  const made = make.fromEquirectangular(around);
  make.dispose();
  around.dispose();
  return made;
}

/** three.js builds the shaders that soften this light only when it needs them, and waits for each: half a second of frozen page in Safari.
 *  They need no picture, so they are asked for while it downloads (KEV-574). This goes through parts of three.js that aren't promised to stay;
 *  if they are gone, it does nothing and the light is made as before. */
async function warmLight(renderer: THREE.WebGLRenderer, make: THREE.PMREMGenerator) {
  type Inside = { _renderCube?(target: THREE.WebGLRenderTarget, lod: number, m: THREE.Material): void; _compileMaterial?(m: THREE.Material): void };
  const inside = make as unknown as Inside, draw = inside._renderCube, was = renderer.getRenderTarget();
  if (!draw || !inside._compileMaterial) return;
  const blank = new THREE.DataTexture(new Uint8Array(4 * 512 * 256), 512, 256), asked = new Set<THREE.Material>();
  blank.mapping = THREE.EquirectangularReflectionMapping;
  blank.colorSpace = THREE.SRGBColorSpace;
  inside._renderCube = (target, _lod, m) => { // the dry run: only sees which materials there are
    if (asked.has(m)) return;
    asked.add(m);
    renderer.setRenderTarget(target);
    inside._compileMaterial!(m);
  };
  make.fromEquirectangular(blank).dispose();
  delete inside._renderCube; // back to its own
  renderer.setRenderTarget(was);
  await shadersBuilt(renderer);
}

/** Outlines of grass, drawn once: lawn in the lower half, tall seeding grass in the upper. They repeat sideways. */
function bladeShapes(rnd: () => number) {
  const W = 1024, H = 256, c = document.createElement('canvas'), g = c.getContext('2d')!;
  c.width = W; c.height = 2 * H;
  g.fillStyle = '#000'; g.fillRect(0, 0, W, 2 * H);
  g.fillStyle = g.strokeStyle = '#fff'; g.lineCap = 'round';
  const blade = (x: number, foot: number, h: number, w: number, lean: number, seed: boolean) => {
    for (const s of [-W, 0, W]) {
      g.beginPath();
      g.moveTo(x + s - w, foot);
      g.quadraticCurveTo(x + s - w * 0.8 + lean * 0.2, foot - h * 0.6, x + s + lean, foot - h);
      g.quadraticCurveTo(x + s + w * 0.8 + lean * 0.2, foot - h * 0.6, x + s + w, foot);
      g.fill();
      if (seed) { g.beginPath(); g.ellipse(x + s + lean * 0.93, foot - h * 0.93, 2.6, h * 0.075, Math.atan2(lean, h * 1.2), 0, 7); g.fill(); }
    }
  };
  // The lower half of a texture is the lower half of its canvas, so the lawn is drawn at the bottom.
  g.save(); g.beginPath(); g.rect(0, H, W, H); g.clip();
  for (let i = 0; i < 230; i++) blade(rnd() * W, 2 * H, H * (0.3 + 0.62 * rnd() * rnd()), 5 + 5 * rnd(), (rnd() - 0.5) * 90, false);
  g.restore(); g.save(); g.beginPath(); g.rect(0, 0, W, H); g.clip();
  for (let i = 0; i < 420; i++) { const h = 0.35 + 0.6 * Math.pow(rnd(), 1.6); blade(rnd() * W, H, H * h, 2.2 + 2.4 * rnd(), (rnd() - 0.5) * 70, h > 0.7 && rnd() < 0.5); }
  g.restore();
  const t = new THREE.CanvasTexture(c);
  t.wrapS = THREE.RepeatWrapping;
  t.anisotropy = 4;
  return t;
}

/** `camera` must already stand where it will stay. */
export function buildClearing({ map, mobile, still, light, camera }: { map: THREE.Texture; mobile: boolean; still: boolean; light: boolean; camera: THREE.Camera }): Clearing {
  const group = new THREE.Group(), rnd = chance(7), view = mobile ? VIEW.phone : VIEW.desktop, rad = THREE.MathUtils.degToRad;

  // The picture, on the inside of a ball around the camera.
  const ball = new THREE.SphereGeometry(40, 96, 48, Math.PI / 2 - rad(view.side), rad(2 * view.side), rad(90 - view.top), rad(view.top - view.bottom)).scale(-1, 1, 1);
  const wall = new THREE.Mesh(ball, new THREE.MeshBasicMaterial({ map, fog: false, toneMapped: false, depthWrite: false, depthTest: false }));
  wall.renderOrder = -10;
  wall.frustumCulled = false;
  wall.rotation.y = Math.PI; // its middle to the back
  wall.onBeforeRender = () => { wall.position.copy(camera.position); wall.updateMatrixWorld(); wall.modelViewMatrix.multiplyMatrices(camera.matrixWorldInverse, wall.matrixWorld); };
  // Her shadow and the toys', on the ground in the picture.
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 30).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: light ? 0.42 : 0.5, color: 0x0c140a, depthWrite: false }));
  ground.receiveShadow = true;
  ground.renderOrder = -9;
  group.add(wall, ground);

  // Grass that can stand in front of her: rows of blade shapes, each showing exactly what the picture shows there. With nothing
  // behind them they can't be seen; when she or a toy is, the meadow's own grass covers their feet. Short on the lawn, tall beyond it.
  const eye = camera.position, drop = (d: number) => eye.y - d * Math.tan(rad(EDGE)); // the picture's grass ends here, so blades must too
  const pos: number[] = [], st: number[] = [], part: number[] = [], far = eye.y / Math.tan(rad(TALL));
  const row = (d: number, h: number, tall: number) => {
    const w = d * Math.tan(rad(view.side)) + 0.4, o = rnd() * 9, k = tall ? 2.6 : 0.9, flip = rnd() < 0.5 ? -1 : 1, z = eye.z - d;
    for (const [x, y] of [[-w, 0], [w, 0], [w, 1], [-w, 0], [w, 1], [-w, 1]]) { pos.push(eye.x + x, y * h, z); st.push(flip * (x / k) + o, y); part.push(tall); }
  };
  const near = eye.y / Math.tan(rad(-view.bottom)) - 0.2;
  for (let d = far + 6.5; d > far; d -= mobile ? 0.42 : 0.3) row(d, Math.min(drop(d), 0.24 + 0.3 * Math.min(1, (d - far) / 1.6)) * (0.85 + 0.15 * rnd()), 1);
  for (let d = far; d > near; d -= mobile ? 0.17 : 0.1) row(d, 0.045 + 0.06 * Math.max(0, 1 - (far - d) / 2.5) + 0.015 * rnd(), 0);
  const rows = new THREE.BufferGeometry();
  rows.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  rows.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3)); // lit like the ground they stand on
  rows.setAttribute('st', new THREE.Float32BufferAttribute(st, 2));
  rows.setAttribute('tall', new THREE.Float32BufferAttribute(part, 1));
  const spots = Array.from({ length: SPOTS }, () => new THREE.Vector3(0, 1e3, 0));
  const shapes = bladeShapes(rnd), wind = { value: 0 }, shade = ground.material;
  const blades = new THREE.ShadowMaterial({ color: shade.color, opacity: shade.opacity, transparent: true, depthWrite: false, side: THREE.DoubleSide });
  blades.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { wind, spots: { value: spots }, picture: { value: map }, shapes: { value: shapes } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 st;\nattribute float tall;\nvarying vec2 vSt;\nvarying float vTall;\nvarying vec3 vAt;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvSt = st; vTall = tall; vAt = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      uniform sampler2D picture, shapes; uniform float wind; uniform vec3 spots[${SPOTS}]; varying vec2 vSt; varying float vTall; varying vec3 vAt;`)
      .replace('void main() {', `void main() {
      // Only where there is something for it to stand in front of: anywhere else it would redraw the picture over itself.
      bool wanted = false;
      for (int i = 0; i < ${SPOTS}; i++) wanted = wanted || (abs(vAt.x - spots[i].x) < spots[i].z && vAt.z > spots[i].y - spots[i].z && vAt.z < spots[i].y + spots[i].z + mix(0.5, 2.0, vTall));
      if (!wanted) discard;`)
      .replace('#include <fog_fragment>', `
      float sway = vSt.y * vSt.y * (sin(wind * 1.5 + vAt.x * 0.9 + vAt.z * 0.6) + 0.4 * sin(wind * 3.7 + vAt.x * 3.1));
      float blade = texture2D(shapes, vec2(vSt.x + sway * mix(0.012, 0.009, vTall), (vSt.y * 0.96 + 0.02 + step(0.5, vTall)) * 0.5)).r;
      vec3 to = vAt - cameraPosition;
      vec2 on = vec2(degrees(atan(to.x, -to.z)) / ${view.side.toFixed(1)} * 0.5 + 0.5, (degrees(atan(to.y, length(to.xz))) - ${view.bottom.toFixed(1)}) / ${(view.top - view.bottom).toFixed(1)});
      vec3 seen = linearToOutputTexel(texture2D(picture, on)).rgb;
      gl_FragColor = vec4(mix(seen, gl_FragColor.rgb, gl_FragColor.a), blade);`);
  };
  const grass = new THREE.Mesh(rows, blades);
  grass.receiveShadow = true;
  grass.renderOrder = -8;
  grass.frustumCulled = false;
  group.add(grass);

  return { group, step(dt, about) {
    if (!still) wind.value += dt;
    spots.forEach((s, i) => (about[i] ? s.copy(about[i]) : s.set(0, 1e3, 0)));
  }, dispose() {
    for (const m of [wall, ground, grass]) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); }
    shapes.dispose();
    map.dispose();
  } };
}
