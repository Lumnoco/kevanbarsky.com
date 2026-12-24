// The home page grid (KEV-554): live 3D objects in rows tilted 45° that slide in alternating
// directions, drawn as lines. Two passes: the first renders every object's surface angle, depth and
// tone to a texture; the second draws a line wherever those change sharply. So detailed models
// and simple ones share one line style and one line thickness.
import * as THREE from 'three';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { LINE_OBJECTS } from './line-objects';

const CELL = 172; // px between objects
const CELL_PHONE = 126;
const SIZE = 0.5; // object radius as a fraction of the cell
const SPEED = 20; // px per second along a row
const ROW_SHIFT = 4; // each row starts this many objects later, so they don't line up
// The cursor bends the sheet like a weight, and objects lean into the dent. Kevan's settings from
// /dev/wire (2026-11-13), easing approved 2026-12-21. Objects have no motion of their own.
const DIP = { radius: 440, tilt: 29, spring: 300, damp: 27.5 };
const DEG = Math.PI / 180;

/** The line-only copies of the Projects models, one geometry each (scripts/make-line-objects.mjs):
 *  centered, with a bounding radius of 1, and one tone per vertex. */
async function loadShapes(): Promise<THREE.BufferGeometry[]> {
  const [res] = await Promise.all([fetch('/models/home-lines.bin'), MeshoptDecoder.ready]);
  if (!res.ok) throw new Error(`home-lines.bin: ${res.status}`);
  const file = new Uint8Array(await res.arrayBuffer());
  const start = 4 + new DataView(file.buffer).getUint32(0, true);
  const list: { file: string; count: number; indices: number; bytes: [number, number] }[] = JSON.parse(new TextDecoder().decode(file.subarray(4, start)));
  let at = start;
  const next = (length: number) => file.subarray(at, (at += length));
  const shapes = new Map(list.map(({ file: name, count, indices, bytes }) => {
    const vertices = new Uint8Array(count * 12), triangles = new Uint8Array(indices * 4);
    MeshoptDecoder.decodeGltfBuffer(vertices, count, 12, next(bytes[0]), 'ATTRIBUTES');
    MeshoptDecoder.decodeGltfBuffer(triangles, indices, 4, next(bytes[1]), 'TRIANGLES');
    // 12 bytes a vertex: position (int16 x 3, 2 spare bytes), direction (int8 x 3), tone (uint8).
    const geo = new THREE.BufferGeometry();
    const read = (T: any, size: number, offset: number) =>
      new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new T(vertices.buffer), 12 / T.BYTES_PER_ELEMENT), size, offset / T.BYTES_PER_ELEMENT, true);
    geo.setAttribute('position', read(Int16Array, 3, 0));
    geo.setAttribute('normal', read(Int8Array, 3, 8));
    geo.setAttribute('tone', read(Uint8Array, 1, 11));
    geo.setIndex(new THREE.BufferAttribute(new Uint32Array(triangles.buffer), 1));
    return [name, geo] as const;
  }));
  return LINE_OBJECTS.map(({ file, only }) => {
    const name = only ?? file;
    const geo = shapes.get(name);
    if (!geo) throw new Error(`home-lines.bin has no ${name}: run scripts/make-line-objects.mjs`);
    return geo;
  });
}

const SHAPE_VERT = /* glsl */ `
  attribute float tone; attribute float heat;
  varying vec3 vN; varying float vZ, vTone, vHeat;
  void main() {
    mat4 m = modelViewMatrix * instanceMatrix;
    vN = normalize(mat3(m) * normal);
    vec4 p = m * vec4(position, 1.);
    vZ = (p.z - m[3].z) / length(instanceMatrix[0].xyz);
    vTone = tone; vHeat = heat;
    gl_Position = projectionMatrix * p;
  }`;
// Even steps on top of the tone carry how red the object is, 0 to 10.
const SHAPE_FRAG = /* glsl */ `
  varying vec3 vN; varying float vZ, vTone, vHeat;
  void main() {
    vec3 n = normalize(vN);
    if (!gl_FrontFacing) n = -n;
    gl_FragColor = vec4(n.xy, vZ, vTone + floor(vHeat * 10. + .5) * 2.);
  }`;
const LINE_VERT = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;
const LINE_FRAG = /* glsl */ `
  uniform sampler2D shape; uniform vec2 px; uniform vec3 ink, red; uniform float strength; varying vec2 vUv;
  void main() {
    vec4 c = texture2D(shape, vUv);
    vec4 l = texture2D(shape, vUv - vec2(px.x, 0.)), r = texture2D(shape, vUv + vec2(px.x, 0.));
    vec4 d = texture2D(shape, vUv - vec2(0., px.y)), t = texture2D(shape, vUv + vec2(0., px.y));
    float top = max(max(max(l.a, r.a), max(d.a, t.a)), c.a);
    if (top < .01) discard;
    float hot = floor(top * .5) * .1;
    float outline = 1. - min(min(step(.05, l.a), step(.05, r.a)), min(step(.05, d.a), step(.05, t.a)));
    float depth = max(abs(l.z + r.z - 2. * c.z), abs(d.z + t.z - 2. * c.z));
    float angle = max(length(l.xy - r.xy), length(d.xy - t.xy));
    float tone = max(abs(mod(l.a, 2.) - mod(r.a, 2.)), abs(mod(d.a, 2.) - mod(t.a, 2.)));
    float edge = max(outline, max(smoothstep(.02, .07, depth), .85 * max(smoothstep(.45, 1.1, angle), smoothstep(.08, .2, tone))));
    float a = edge * mix(strength, 1., hot);
    gl_FragColor = vec4(mix(ink, red, hot) * a, a);
  }`;

interface Item { kind: number; lx: number; ly: number; vx: number; vy: number; heat: number }
interface Kind { href: string; yaw: number; pose: THREE.Quaternion; geo: THREE.BufferGeometry; heat: THREE.InstancedBufferAttribute; mesh?: THREE.InstancedMesh; max: number; n: number }

/** `area` is the element whose pointer movement bends the grid (the whole hero). */
export async function startHeroGrid(canvas: HTMLCanvasElement, { area, reducedMotion }: { area: HTMLElement; reducedMotion: boolean }) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true });
  renderer.autoClear = false;
  renderer.setClearColor(0, 0);
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -2000, 2000);

  const shapes = await loadShapes();
  const kinds = LINE_OBJECTS.map(({ yaw, pitch, href }, i): Kind => ({
    href, yaw: -yaw * DEG, pose: new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch * DEG, 0, 0)),
    geo: shapes[i], heat: new THREE.InstancedBufferAttribute(new Float32Array(1), 1), max: 0, n: 0,
  }));

  const shape = new THREE.ShaderMaterial({ vertexShader: SHAPE_VERT, fragmentShader: SHAPE_FRAG, side: THREE.DoubleSide, blending: THREE.NoBlending });
  const buffer = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const lines = new THREE.ShaderMaterial({
    vertexShader: LINE_VERT, fragmentShader: LINE_FRAG,
    transparent: true, depthTest: false, depthWrite: false, toneMapped: false, premultipliedAlpha: true,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: {
      shape: { value: buffer.texture }, px: { value: new THREE.Vector2() },
      ink: { value: new THREE.Vector3() }, red: { value: new THREE.Vector3() }, strength: { value: 0.74 },
    },
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), lines);
  quad.frustumCulled = false;
  const screen = new THREE.Scene().add(quad);

  // The shader writes straight to the screen, so it needs the colors as CSS has them (sRGB).
  const setInk = () => {
    const css = getComputedStyle(document.documentElement);
    const read = (name: string, into: THREE.Vector3) => {
      const c = new THREE.Color(css.getPropertyValue(name).trim()).getRGB({ r: 0, g: 0, b: 0 }, THREE.SRGBColorSpace);
      return into.set(c.r, c.g, c.b);
    };
    const ink = read('--ink', lines.uniforms.ink.value);
    read('--accent-line', lines.uniforms.red.value);
    lines.uniforms.strength.value = ink.x > 0.5 ? 0.55 : 0.74; // light lines on dark read stronger
    wake();
  };

  let W = 0, H = 0, cell = CELL;
  let rows: { y: number; dir: number; offset: number; items: Item[] }[] = [];
  function layout() {
    W = canvas.clientWidth; H = canvas.clientHeight;
    if (!W || !H) return;
    cell = matchMedia('(max-width: 760px)').matches ? CELL_PHONE : CELL;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    renderer.setPixelRatio(dpr);
    renderer.setSize(W, H, false);
    buffer.setSize(Math.round(W * dpr), Math.round(H * dpr));
    lines.uniforms.px.value.set(0.55 / W, 0.55 / H);
    Object.assign(camera, { left: -W / 2, right: W / 2, top: H / 2, bottom: -H / 2 });
    camera.updateProjectionMatrix();

    // Rows run diagonally, so together they have to cover the screen's diagonal both ways.
    const N = kinds.length, reach = ((W + H) * Math.SQRT1_2) / 2 + cell, half = Math.ceil(reach / cell);
    const length = Math.ceil((2 * reach) / (N * cell)) * N;
    rows = Array.from({ length: 2 * half + 1 }, (_, r) => {
      const j = r - half;
      return {
        y: j * cell, dir: j % 2 ? 1 : -1, offset: (r * cell) / 3,
        items: Array.from({ length }, (_, i) => ({ kind: (((i + j * ROW_SHIFT) % N) + N) % N, lx: 0, ly: 0, vx: 0, vy: 0, heat: 0 })),
      };
    });
    const max = Math.ceil(((W + 2 * cell) * (H + 2 * cell)) / (cell * cell) / N) + 6;
    for (const k of kinds) {
      if (k.mesh) { scene.remove(k.mesh); k.mesh.dispose(); }
      k.max = max;
      k.heat = new THREE.InstancedBufferAttribute(new Float32Array(max), 1);
      k.geo.setAttribute('heat', k.heat);
      k.mesh = new THREE.InstancedMesh(k.geo, shape, max);
      k.mesh.frustumCulled = false;
      scene.add(k.mesh);
    }
  }

  const cursor = { x: 0, y: 0, near: false, over: false };
  const dent = { x: 0, y: 0, on: 0 }; // trails the cursor and eases in and out
  let hot: Item | null = null;
  const q = new THREE.Quaternion(), turn = new THREE.Quaternion(), axis = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0);
  const at = new THREE.Vector3(), size = new THREE.Vector3(), matrix = new THREE.Matrix4();

  function place(dt: number) {
    let best: Item | null = null, bestD = cursor.over ? cell * 0.46 : 0;
    dent.on += ((cursor.near ? 1 : 0) - dent.on) * Math.min(1, dt * 6);
    const lag = Math.min(1, dt * 9);
    dent.x += (cursor.x - dent.x) * lag;
    dent.y += (cursor.y - dent.y) * lag;
    kinds.forEach((k) => { k.n = 0; });
    size.setScalar(cell * SIZE);
    for (const row of rows) {
      const L = row.items.length * cell;
      row.offset = (row.offset + row.dir * SPEED * dt) % L;
      row.items.forEach((it, i) => {
        const u = ((((i * cell + row.offset) % L) + L) % L) - L / 2;
        const x = (u - row.y) * Math.SQRT1_2, y = (u + row.y) * Math.SQRT1_2;
        if (Math.abs(x) > W / 2 + cell || Math.abs(y) > H / 2 + cell) return;
        const k = kinds[it.kind];
        if (k.n >= k.max) return;
        const reach = Math.hypot(cursor.x - x, cursor.y - y);
        if (reach < bestD) { bestD = reach; best = it; }
        // The lean is a sprung direction, so it swings round smoothly when the cursor crosses an object.
        const dx = dent.x - x, dy = dent.y - y, d = Math.hypot(dx, dy) || 1;
        const want = dent.on * Math.exp(-(d * d) / (2 * (DIP.radius / 2) ** 2)) * Math.min(1, d / 40);
        it.vx += (((dx / d) * want - it.lx) * DIP.spring - it.vx * DIP.damp) * dt;
        it.vy += (((dy / d) * want - it.ly) * DIP.spring - it.vy * DIP.damp) * dt;
        it.lx += it.vx * dt;
        it.ly += it.vy * dt;
        it.heat += ((it === hot ? 1 : 0) - it.heat) * Math.min(1, dt * (it === hot ? 12 : 6)); // red fades in, and out more slowly
        const lean = Math.hypot(it.lx, it.ly);
        axis.set(-it.ly, it.lx, 0).divideScalar(lean || 1);
        q.setFromAxisAngle(axis, DIP.tilt * DEG * lean).multiply(k.pose).multiply(turn.setFromAxisAngle(up, k.yaw));
        k.mesh!.setMatrixAt(k.n, matrix.compose(at.set(x, y, 0), q, size));
        k.heat.setX(k.n, it.heat);
        k.n++;
      });
    }
    hot = best;
    canvas.style.cursor = hot ? 'pointer' : '';
    for (const k of kinds) {
      k.mesh!.count = k.n;
      k.mesh!.instanceMatrix.needsUpdate = true;
      k.heat.needsUpdate = true;
    }
  }

  let raf = 0, last = 0, visible = true;
  function frame(now: number) {
    raf = 0;
    if (!rows.length) return;
    const dt = last && !reducedMotion ? Math.min(0.05, (now - last) / 1000) : 0;
    last = now;
    place(dt);
    renderer.setRenderTarget(buffer);
    renderer.clear();
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    renderer.clear();
    renderer.render(screen, camera);
    if (!reducedMotion && visible && !document.hidden) raf = requestAnimationFrame(frame);
  }
  function wake() {
    if (!raf) { last = 0; raf = requestAnimationFrame(frame); }
  }

  // Mouse only: phones have no hover, and the dent shouldn't fight scrolling.
  if (!reducedMotion) {
    area.addEventListener('pointermove', (e) => {
      if (e.pointerType !== 'mouse') return;
      const r = canvas.getBoundingClientRect();
      cursor.x = e.clientX - r.left - W / 2;
      cursor.y = H / 2 - (e.clientY - r.top);
      if (!cursor.near && dent.on < 0.05) { dent.x = cursor.x; dent.y = cursor.y; }
      cursor.near = true;
      cursor.over = e.target === canvas;
    }, { passive: true });
    area.addEventListener('pointerleave', () => { cursor.near = cursor.over = false; });
    // A shortcut only: every page is also reachable from the Projects button and the menu.
    canvas.addEventListener('click', () => { if (hot) location.href = kinds[hot.kind].href; });
  }

  layout();
  setInk();
  new ResizeObserver(() => { layout(); wake(); }).observe(canvas);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) wake(); }).observe(canvas);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) wake(); });
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', setInk);
  canvas.classList.add('ready');
}
