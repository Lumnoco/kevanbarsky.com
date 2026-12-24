// Zoë's eyes on the outside of the headset while she wears it, as the real one shows its wearer's (KEV-562). They are her own: two small
// pictures of her face, eyes open and shut, taken once before the game starts and faded between as she blinks. They don't lie on the
// screen: each point of it shows what you would see on her face behind it, so her eyes sit back where they really are as she turns.
import * as THREE from 'three';

interface Dog { root: THREE.Object3D; head: THREE.Object3D; lids(sleep: number, ease?: number): void; shut(): number }
export interface Eyesight { /** Call every frame: whether it's on her face. */ step(dt: number, on: boolean): void; dispose(): void }

/** Between her eyes, how much of her face the pictures take in, and how her brow curves back to the sides, in her head joint's frame. */
const FACE = { x: 0.13, y: 0.024, wide: 0.24, tall: 0.14, curve: 6 };

const picture = () => new THREE.WebGLRenderTarget(768, 448, { type: THREE.HalfFloatType, samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });

/** Resolves once the browser has built every shader asked for so far. Drawing with one before that stops the whole page while it finishes (seconds, in Safari). */
export async function shadersBuilt(renderer: THREE.WebGLRenderer) {
  const asked = [...(renderer.info.programs ?? [])] as unknown as { isReady(): boolean }[]; // those asked for so far, not what others ask for meanwhile
  for (let i = 0; i < 1000 && !asked.every((p) => p.isReady()); i++) await new Promise((done) => setTimeout(done, 15));
}

/** Shadows are drawn with shaders of their own, which `renderer.compile` leaves for the first frame, where Safari froze for most of a second (KEV-574). Asks for them ahead. */
export function compileShadows(renderer: THREE.WebGLRenderer, root: THREE.Object3D, camera: THREE.Camera, scene: THREE.Scene) {
  const fog = scene.fog, was = renderer.getRenderTarget(), into = new THREE.WebGLRenderTarget(1, 1), SIDE = { [THREE.FrontSide]: THREE.BackSide, [THREE.BackSide]: THREE.FrontSide, [THREE.DoubleSide]: THREE.DoubleSide } as Record<THREE.Side, THREE.Side>; // as in WebGLShadowMap
  renderer.setRenderTarget(into);
  scene.fog = null; // shadows are drawn without it
  root.traverse((m) => {
    if (!(m instanceof THREE.Mesh) || !m.castShadow || Array.isArray(m.material)) return;
    const own = m.material as THREE.MeshStandardMaterial, inside = m.children, dark = m.customDepthMaterial ?? plainShadow;
    // What three.js copies over right before it draws a shadow. Anything missed here is built during the first frame after all.
    Object.assign(dark, { side: own.shadowSide ?? SIDE[own.side], map: own.map ?? null, alphaMap: own.alphaMap ?? null, alphaTest: own.alphaToCoverage ? 0.5 : own.alphaTest });
    dark.needsUpdate = true;
    m.material = dark;
    m.children = []; // this mesh only
    renderer.compile(m, camera, scene);
    m.material = own;
    m.children = inside;
  });
  scene.fog = fog;
  renderer.setRenderTarget(was);
  into.dispose();
}
const plainShadow = new THREE.MeshDepthMaterial();

/** Drawing her into a picture needs shaders of its own: has them built in the background. */
export async function prepareEyesight(renderer: THREE.WebGLRenderer, scene: THREE.Scene, dog: Dog, camera: THREE.Camera) {
  const target = picture(), was = renderer.getRenderTarget();
  renderer.setRenderTarget(target);
  renderer.compile(dog.root, camera, scene);
  renderer.setRenderTarget(was);
  await shadersBuilt(renderer);
  target.dispose();
}

function portrait(renderer: THREE.WebGLRenderer, scene: THREE.Scene, dog: Dog, sleep: number, ease: number) {
  const target = picture();
  const cam = new THREE.OrthographicCamera(-FACE.wide / 2, FACE.wide / 2, FACE.tall / 2, -FACE.tall / 2, 0.01, 1);
  dog.head.updateWorldMatrix(true, false);
  const k = dog.head.getWorldScale(new THREE.Vector3()).x;
  cam.scale.setScalar(k);
  cam.position.copy(dog.head.localToWorld(new THREE.Vector3(FACE.x + 0.4, FACE.y, 0)));
  cam.up.set(0, 1, 0).transformDirection(dog.head.matrixWorld);
  cam.lookAt(dog.head.localToWorld(new THREE.Vector3(FACE.x, FACE.y, 0)));
  // Only her, in the light that's there.
  const hidden = scene.children.filter((o) => o !== dog.root && o.visible && !(o as THREE.Light).isLight), was = renderer.getRenderTarget(), alpha = renderer.getClearAlpha();
  for (const o of hidden) o.visible = false;
  dog.lids(sleep, ease);
  renderer.setClearAlpha(0);
  renderer.setRenderTarget(target);
  renderer.clear();
  renderer.render(scene, cam);
  renderer.setRenderTarget(was);
  renderer.setClearAlpha(alpha);
  for (const o of hidden) o.visible = true;
  return target;
}

/** Call once she stands in the lit scene, before the headset's first frame. */
export function createEyesight(renderer: THREE.WebGLRenderer, scene: THREE.Scene, dog: Dog, headset: THREE.Object3D, ease: number, still = false): Eyesight {
  const open = portrait(renderer, scene, dog, 0, 0.24), // soft lids: wide open, she stares
     shut = portrait(renderer, scene, dog, 1, ease);
  dog.lids(0, ease);
  const u = { eyesOpen: { value: open.texture }, eyesShut: { value: shut.texture }, eyesBlink: { value: 0 }, eyesOn: { value: 0 }, eyesTime: { value: 0 }, eyesToHead: { value: new THREE.Matrix4() }, eyesFrom: { value: new THREE.Vector3() }, eyesLow: { value: new THREE.Vector2() }, eyesSpan: { value: new THREE.Vector2(1, 1) } };
  headset.traverse((o) => {
    const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined;
    if (m?.name !== 'visorinner') return;
    const box = new THREE.Box3().setFromBufferAttribute((o as THREE.Mesh).geometry.attributes.position as THREE.BufferAttribute), before = m.onBeforeCompile, key = m.customProgramCacheKey();
    u.eyesLow.value.set(box.min.x, box.min.y);
    u.eyesSpan.value.set(box.max.x - box.min.x, box.max.y - box.min.y);
    o.onBeforeRender = (_r, _s, camera) => {
      const inHead = u.eyesToHead.value.copy(dog.head.matrixWorld).invert();
      u.eyesFrom.value.setFromMatrixPosition(camera.matrixWorld).applyMatrix4(inHead);
      inHead.multiply(o.matrixWorld);
    };
    m.onBeforeCompile = (s, r) => {
      before.call(m, s, r);
      Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec2 eyesLow, eyesSpan;\nuniform mat4 eyesToHead;\nvarying vec2 vEyes;\nvarying vec3 vOnGlass;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvEyes = (position.xy - eyesLow) / eyesSpan;\nvOnGlass = (eyesToHead * vec4(position, 1.0)).xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D eyesOpen, eyesShut;\nuniform float eyesBlink, eyesOn, eyesTime;\nuniform vec3 eyesFrom;\nvarying vec2 vEyes;\nvarying vec3 vOnGlass;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          {
            // The real screen is a band across the middle that dips either side of the nose, with black all round it, and its picture is
            // dim, soft, and a little blue (iFixit's teardown shows it with the glass off).
            vec3 sight = normalize(vOnGlass - eyesFrom), hit = vOnGlass;
            for (int i = 0; i < 4; i++) hit = vOnGlass + sight * (${FACE.x.toFixed(4)} - ${FACE.curve.toFixed(1)} * hit.z * hit.z - vOnGlass.x) / min(sight.x, -0.2); // where that line of sight meets her face
            vec2 on = vec2(0.5 - hit.z / ${FACE.wide.toFixed(4)}, 0.5 + (hit.y - ${FACE.y.toFixed(4)}) / ${FACE.tall.toFixed(4)});
            vec3 face = mix(texture2D(eyesOpen, on, 0.7).rgb, texture2D(eyesShut, on, 0.7).rgb, eyesBlink);
            face = pow(max(face, 0.0), vec3(0.62)); // lifting the darks keeps the black fur round her eyes from looking like hollows
            face = face / (1.0 + 1.1 * max(face.r, max(face.g, face.b))); // and the white blaze doesn't outshine them
            float bright = dot(face, vec3(0.3, 0.6, 0.1));
            face = max(mix(vec3(bright), face, 1.8), 0.0) * vec3(0.86, 0.76, 0.86) + bright * vec3(0.02, 0.05, 0.2);
            float side = abs(vEyes.x - 0.5) * 2.0, middle = 1.0 - smoothstep(0.0, 0.55, side);
            float across = abs(vEyes.y - (0.49 + 0.1 * middle)) / (0.27 - 0.1 * middle);
            float band = (1.0 - smoothstep(0.5, 1.0, across)) * (1.0 - smoothstep(0.62, 0.88, side));
            // The glow it's known for: blue, pink, and red light drifting slowly along the band, strongest away from her eyes.
            float drift = vEyes.x * 5.2 + 0.9 * sin(vEyes.y * 5.0 + eyesTime * 0.5) - eyesTime * 0.35;
            vec3 glow = vec3(0.1, 0.24, 1.0) * (0.55 + 0.45 * sin(drift)) + vec3(1.0, 0.16, 0.62) * (0.5 + 0.5 * sin(drift + 2.3)) + vec3(1.0, 0.13, 0.14) * pow(0.5 + 0.5 * sin(drift * 0.8 + 4.2), 2.0);
            float halo = (1.0 - smoothstep(0.35, 1.25, across)) * (1.0 - smoothstep(0.6, 0.95, side));
            totalEmissiveRadiance += eyesOn * (face * band * 0.72 + glow * halo * (0.1 + 0.09 * smoothstep(0.35, 0.75, side) + 0.06 * middle));
          }`);
    };
    m.customProgramCacheKey = () => `${key}eyes`;
    m.needsUpdate = true;
  });
  return {
    step(dt, on) {
      if (!still) u.eyesTime.value += dt;
      u.eyesOn.value += ((on ? 1 : 0) - u.eyesOn.value) * (1 - Math.exp(-dt * 5));
      u.eyesBlink.value = THREE.MathUtils.clamp((dog.shut() - ease) / (1 - ease), 0, 1);
    },
    dispose() { open.dispose(); shut.dispose(); },
  };
}
