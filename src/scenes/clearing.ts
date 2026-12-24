// Where Zoë plays (KEV-562): a meadow in a Pacific Northwest forest, with Mount Rainier beyond. The camera never moves, so the place is
// a picture, put together from two real photographs (scripts/compose-clearing.mjs). Only what
// has to answer to her is live: the shadows on the ground, and some grass that stands in front of her paws and the toys.
import * as THREE from 'three';

export interface Clearing { group: THREE.Group; step(dt: number): void; dispose(): void }
/** What each picture covers, in degrees: either side, above, and below. The same numbers as in compose-clearing.mjs. */
const VIEW = { desktop: { side: 41, top: 17, bottom: -33 }, phone: { side: 28, top: 23, bottom: -39 } };

function chance(seed: number) { return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646; }

/** A bright morning on the light theme, dusk on the dark one. */
export async function loadPicture(mobile: boolean, light: boolean) {
  const map = await new THREE.TextureLoader().loadAsync(`/models/clearing-${mobile ? 'phone' : 'desktop'}-${light ? 'morning' : 'dusk'}.webp`);
  map.colorSpace = THREE.SRGBColorSpace;
  map.generateMipmaps = false;
  map.minFilter = THREE.LinearFilter;
  return map;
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

  // Tufts of thin, bent blades in the picture's own greens.
  const pos: number[] = [], tip: number[] = [];
  for (let i = 0; i < 9; i++) {
    const a = rnd() * 6.283, r = 0.04 * Math.sqrt(rnd()), h = 0.035 + 0.035 * rnd(), w = 0.0022, out = 0.012 + 0.03 * rnd(), b = rnd() * 6.283;
    const x = Math.cos(a) * r, z = Math.sin(a) * r, dx = Math.cos(b) * w, dz = Math.sin(b) * w, cx = Math.cos(a), cz = Math.sin(a);
    const at = (t: number, k: number) => [x + cx * out * t * t + dx * k, h * t * (1.25 - 0.25 * t), z + cz * out * t * t + dz * k];
    for (const [p, q, k] of [[0, 0.55, 1], [0.55, 1, 0.7]]) {
      const [A, B, C, D] = [at(p, k), at(p, -k), at(q, q === 1 ? 0 : 0.7), at(q, q === 1 ? 0 : -0.7)];
      pos.push(...A, ...B, ...C, ...B, ...D, ...C);
      tip.push(p, p, q, p, q, q);
    }
  }
  const tuft = new THREE.BufferGeometry();
  tuft.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  tuft.setAttribute('tip', new THREE.Float32BufferAttribute(tip, 1));
  const wind = { value: 0 }, blades = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, toneMapped: false, fog: false });
  blades.onBeforeCompile = (s) => {
    s.uniforms.wind = wind;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float tip;\nuniform float wind;\nvarying float vTip;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vTip = tip;
        vec2 root = instanceMatrix[3].xz;
        transformed.xz += tip * 0.012 * vec2(sin(wind * 1.7 + root.x * 1.3 + root.y * 0.8) + 0.5 * sin(wind * 3.9 + root.x * 5.0), cos(wind * 1.3 + root.y * 1.1));`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vTip;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= mix(0.45, 1.25, vTip);');
  };
  const N = mobile ? 1500 : 3600, grass = new THREE.InstancedMesh(tuft, blades, N), place = new THREE.Matrix4(), turn = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), at = new THREE.Vector3(), size = new THREE.Vector3(), colour = new THREE.Color();
  // Each tuft takes the colour the picture has where it stands.
  const img = map.image as HTMLImageElement, c = document.createElement('canvas'), W = (c.width = 512), H = (c.height = Math.round((512 * img.height) / img.width)), g = c.getContext('2d', { willReadFrequently: true })!;
  g.drawImage(img, 0, 0, W, H);
  const px = g.getImageData(0, 0, W, H).data, eye = camera.position;
  for (let i = 0; i < N; i++) {
    const z = 4 - 8 * Math.pow(rnd(), 1.4), x = (rnd() - 0.5) * (mobile ? 5 : 10) * (1 + (4 - z) * 0.1);
    grass.setMatrixAt(i, place.compose(at.set(x, 0, z), turn.setFromAxisAngle(up, rnd() * 6.283), size.setScalar(0.75 + 0.6 * rnd())));
    const dx = x - eye.x, dy = -eye.y, dz = z - eye.z, az = THREE.MathUtils.radToDeg(Math.atan2(dx, -dz)), el = THREE.MathUtils.radToDeg(Math.atan2(dy, Math.hypot(dx, dz)));
    const u = Math.min(W - 1, Math.max(0, Math.round(((az / view.side + 1) / 2) * W))), v = Math.min(H - 1, Math.max(0, Math.round(((view.top - el) / (view.top - view.bottom)) * H))), k = 4 * (v * W + u);
    grass.setColorAt(i, colour.setRGB(px[k] / 255, px[k + 1] / 255, px[k + 2] / 255, THREE.SRGBColorSpace).multiplyScalar(0.9 + 0.5 * rnd()));
  }
  grass.frustumCulled = false;
  group.add(grass);

  return { group, step(dt) { if (!still) wind.value += dt; }, dispose() {
    for (const m of [wall, ground, grass]) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); }
    grass.dispose();
    map.dispose();
  } };
}
