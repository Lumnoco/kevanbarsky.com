// Zoë fetch (KEV-430): the hidden /zoe page. Five of the site's objects sit in a tray at the
// front; drag one and flick it into the yard and Zoë runs it down and brings it back. On the
// third fetch she brings back Kevan's resume instead and leaves it with you, then does zoomies.
// Rapier throws the objects (fetch-physics.ts); Zoë herself is animated (zoe-meshy.ts), not simulated.
// She loads first; the objects and the physics follow once she is on screen (KEV-562).
// Reduced motion: no flight and no running. A throw cuts straight to the object in her mouth.
import * as THREE from 'three';
import { createYard, outline, readThrow, type Body, type Moment } from './fetch-physics';
import { CINEMA_CAMERA, DRONE, HEADSET, GRAPHICS_CARD, STILL_CAMERA, breathe, loadModel, type ModelDef } from './models';
import { createSharpness } from './pace';
import type { Kind } from './pile-parts';
import { modelFile } from './files';
import { AT_EASE, loadZoeRig, wearHeadset } from './zoe-meshy';
import { createEyesight, prepareEyesight, compileShadows, shadersBuilt, type Eyesight } from './eyesight';
import { buildClearing, loadLight, loadPicture, sunward } from './clearing';

export interface FetchOptions {
  canvas: HTMLCanvasElement;
  mobile: boolean;
  reducedMotion: boolean;
  /** Zoë is out fetching (busy) or back and waiting for the next throw (ready). */
  onState?(state: 'ready' | 'busy'): void;
  /** She brought the resume (the payoff). */
  onResume?(): void;
  /** Each frame: where a speech bubble above Zoë's head should point, in canvas CSS pixels. */
  /** `foot` is just below her paws, for when there's no room above. */
  onAnchor?(x: number, y: number, show: boolean, foot: number): void;
  /** She's being petted: float a heart from this point (canvas CSS pixels). */
  onPet?(x: number, y: number): void;
  /** She brought the resume back after you threw it: level 1, 2, 3, then 4 (she's had enough). */
  onSpice?(level: number): void;
  /** Asleep: float a "z" from this point (canvas CSS pixels). */
  onSnore?(x: number, y: number): void;
  /** Her nose hits the screen in the finale. */
  onBoop?(): void;
  /** She ran right up to the camera with the resume: time to open it. */
  onFourthWall?(): void;
}
export interface FetchGame {
  /** Throw a random object from the tray (the keyboard and button path); `resume` throws the resume. */
  throwOne(resume?: boolean): void;
  /** Dev aid: where the resume is and what Zoë is doing. */
  debug(): unknown;
  dispose(): void;
}

const DOG = 1.3; // Zoë's scale in the yard
const PAYOFF = 3; // the fetch that brings the resume
const RUN = 5.2; // her top speed, a gallop
const TROT = 1.9; // walking home
// Seconds with nothing happening before she lies down for a nap (KEV-441). Dev: ?nap=5.
const NAP = import.meta.env.DEV && new URLSearchParams(location.search).has('nap') ? Number(new URLSearchParams(location.search).get('nap')) || 5 : 60;
const SETTLE = 1.8; // lying down
const STRETCH = 3; // getting up: front stretch, then back legs

type V3 = THREE.Vector3;
const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const smooth = (t: number) => t * t * (3 - 2 * t);
const yawOf = (dx: number, dz: number) => Math.atan2(-dz, dx); // rotation.y that points +x along (dx, dz)
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/**
 * The resume: the real first page on a sheet of paper. Lies in x/z with its top edge at -z; `droop` is how far it hangs
 * from that edge when she holds it (0 flat, 1 hanging). `body` is the unseen slab you pick it up by.
 */
async function resumeSheet(length: number) {
  const W = (length * 8.5) / 11, geo = new THREE.PlaneGeometry(W, length, 10, 16).rotateX(-Math.PI / 2), p = geo.attributes.position, hang = new Float32Array(p.count * 3);
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) / W, d = p.getZ(i) / length + 0.5; // d: 0 at the top edge, 1 at the bottom
    p.setY(i, 0.012 * length * Math.cos(x * 5) * d + 0.05 * length * Math.max(0, Math.abs(x) + d - 1.25)); // paper never lies quite flat: a soft wave, and lifted corners
    hang[i * 3 + 1] = -0.42 * length * d * d + 0.1 * length * x * x * 4 * d;
    hang[i * 3 + 2] = -0.13 * length * d * d;
  }
  geo.computeVertexNormals();
  geo.morphAttributes.position = [new THREE.BufferAttribute(hang, 3)];
  geo.morphTargetsRelative = true;
  const map = await new THREE.TextureLoader().loadAsync(modelFile('/models/resume-sheet.webp'));
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  const front = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map, color: 0xd9d8d4, roughness: 0.9 })), rear = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xd4d3cf, roughness: 0.9, side: THREE.BackSide }));
  front.castShadow = front.receiveShadow = rear.receiveShadow = true;
  rear.morphTargetInfluences = front.morphTargetInfluences; // both sides bend together
  const half = v3(W / 2, 0.008, length / 2), body = new THREE.Mesh(new THREE.BoxGeometry(W, 0.03, length), new THREE.MeshBasicMaterial({ visible: false })), group = new THREE.Group();
  group.add(front, rear, body);
  return { group, body, half, droop(k: number) { front.morphTargetInfluences![0] = k; } };
}

/** One kind as two meshes (flat vertex colours, ink shell), centred, scaled to `size` long. */
export function objectMesh(make: (t: number) => Kind, size: number, fill: THREE.Material, ink?: THREE.Material) {
  // Build once to measure, then again with an outline that comes out the same width on all.
  const measure = make(0.01);
  const box = new THREE.Box3();
  for (const p of measure.parts) {
    const g = p.geo.clone().applyMatrix4(p.matrix);
    g.computeBoundingBox();
    box.union(g.boundingBox!);
    g.dispose();
  }
  const dims = box.getSize(v3());
  const sc = size / Math.max(dims.x, dims.y, dims.z);
  const kind = make(0.012 / sc);
  const centre = box.getCenter(v3());
  const at = new THREE.Matrix4().makeScale(sc, sc, sc).multiply(new THREE.Matrix4().makeTranslation(-centre.x, -centre.y, -centre.z));
  const chosen: Record<string, number> = {};
  for (const [key, list] of Object.entries(kind.variants)) chosen[key] = list[0];
  const geos = (shell: boolean) => {
    const pos: number[] = [], nrm: number[] = [], col: number[] = [];
    const c = new THREE.Color();
    for (const p of kind.parts) {
      const src = shell ? p.shell : p.geo;
      if (!src) continue;
      const g = (src.index ? src.toNonIndexed() : src.clone()).applyMatrix4(new THREE.Matrix4().multiplyMatrices(at, p.matrix));
      if (!g.attributes.normal) g.computeVertexNormals();
      c.setHex(typeof p.color === 'number' ? p.color : chosen[p.color]);
      const a = g.attributes.position, n = g.attributes.normal;
      for (let i = 0; i < a.count; i++) {
        pos.push(a.getX(i), a.getY(i), a.getZ(i));
        nrm.push(n.getX(i), n.getY(i), n.getZ(i));
        col.push(c.r, c.g, c.b);
      }
      g.dispose();
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
    if (!shell) geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    return geo;
  };
  const group = new THREE.Group();
  const body = new THREE.Mesh(geos(false), fill);
  group.add(body);
  if (ink) group.add(new THREE.Mesh(geos(true), ink));
  return { group, body, half: dims.multiplyScalar(sc / 2) };
}

/** A realistic model, centred and scaled to `size` long. Thin parts are hard to hit, so you pick it up by an unseen box round it. */
async function modelMesh(def: ModelDef, size: number, mobile: boolean) {
  // Phones get copies with a fraction of the triangles (scripts/slim-toys.sh): there a toy is about as big as a thumbnail.
  const model = await loadModel(mobile ? { ...def, url: def.url.replace('/objects/', '/toys/') } : def, undefined, true), box = new THREE.Box3().setFromObject(model), dims = box.getSize(v3()), sc = size / Math.max(dims.x, dims.y, dims.z);
  const group = new THREE.Group(), half = dims.multiplyScalar(sc / 2);
  model.position.copy(box.getCenter(v3())).multiplyScalar(-sc);
  model.scale.setScalar(sc);
  const body = new THREE.Mesh(new THREE.BoxGeometry(half.x * 2, half.y * 2, half.z * 2), new THREE.MeshBasicMaterial({ visible: false }));
  group.add(model, body);
  /** Where a point of the model ends up in the group. */
  const spot = (x: number, y: number, z: number) => v3(x, y, z).multiplyScalar(sc).add(model.position);
  return { group, body, half, spot, points: outerPoints(model) };
}

/** The outermost points of a model, measured from the middle of its group: what it lands on (KEV-572). */
function outerPoints(model: THREE.Object3D) {
  const all: V3[] = [];
  model.updateWorldMatrix(true, true);
  model.traverseVisible((m) => {
    if (!(m instanceof THREE.Mesh)) return;
    const at = m.geometry.attributes.position;
    for (let i = 0; i < at.count; i++) all.push(v3().fromBufferAttribute(at, i).applyMatrix4(m.matrixWorld));
  });
  return outline(all);
}

export async function startFetch(o: FetchOptions): Promise<FetchGame> {
  const { canvas, mobile, reducedMotion: still } = o;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  // At most 4.8 million pixels: past that a big window can't draw 60 a second, and the photograph behind her has no more to show.
  const sharpest = Math.min(mobile ? 1.75 : 2, devicePixelRatio, Math.max(1, Math.sqrt(4.8e6 / Math.max(1, canvas.clientWidth * canvas.clientHeight))));
  renderer.setPixelRatio(sharpest);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.debug.checkShaderErrors = import.meta.env.DEV && new URLSearchParams(location.search).has('shaders'); // asking stops the page until each one is built
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;

  const bg = new THREE.Color(getComputedStyle(document.body).backgroundColor || '#0e0e11');
  const scene = new THREE.Scene();
  const light = bg.getHSL({ h: 0, s: 0, l: 0 }).l > 0.4;
  // Every file at once (KEV-574). zoe.astro asks for the same ones even earlier, before this code has arrived.
  const picture = loadPicture(mobile, light), sheet = resumeSheet(0.42), glow = loadLight(renderer, light);
  const her = loadZoeRig(modelFile('/models/zoe-rigged.glb'), modelFile('/models/zoe-coat.bin'), mobile ? 0.5 : 1); // half the coat on phones, approved by Kevan
  for (const p of [picture, sheet, glow, her]) p.catch(() => {}); // a failure shows up where each is waited for
  scene.fog = new THREE.Fog(light ? 0xccd6d4 : 0x4d5d69, 9, 60);
  // Everything is lit by the meadow: its own sky and grass all round, and the sun where it stood in the photograph.
  const room = await glow;
  scene.environment = room.texture;
  scene.environmentIntensity = light ? 1.35 : 3;
  const sun = new THREE.DirectionalLight(light ? 0xfff1dc : 0xc9cdf0, light ? 3.2 : 2.4), SUN = sunward();
  // The sun's shadows cover her and everything lying about, and no more, so they stay crisp on her coat (`fitShadows`).
  sun.castShadow = true;
  sun.shadow.mapSize.setScalar(mobile ? 2048 : 4096);
  sun.shadow.radius = 5;
  sun.shadow.normalBias = 0.028;
  Object.assign(sun.shadow.camera, { near: 0.5, far: 32 });
  scene.add(sun, sun.target);
  const across = new THREE.Vector3(0, 1, 0).cross(SUN).normalize(), upward = SUN.clone().cross(across), lit = new THREE.Box2(), at2 = new THREE.Vector2(), size2 = new THREE.Vector2();
  /** Fits the shadow picture round these spheres, seen from the sun. Its size changes in steps and it moves a whole shadow pixel at a time, so edges don't shimmer. */
  function fitShadows(round: Iterable<[THREE.Vector3, number]>) {
    lit.makeEmpty();
    for (const [p, r] of round) {
      at2.set(p.dot(across), p.dot(upward));
      lit.expandByPoint(size2.copy(at2).addScalar(r)).expandByPoint(size2.copy(at2).addScalar(-r));
    }
    lit.getCenter(at2); lit.getSize(size2);
    const cam = sun.shadow.camera, w = Math.ceil(size2.x * 2 + 1) / 4, h = Math.ceil(size2.y * 2 + 1) / 4;
    if (cam.right !== w || cam.top !== h) { Object.assign(cam, { left: -w, right: w, top: h, bottom: -h }); cam.updateProjectionMatrix(); }
    const px = (2 * w) / sun.shadow.mapSize.x, py = (2 * h) / sun.shadow.mapSize.y;
    sun.target.position.copy(across).multiplyScalar(Math.round(at2.x / px) * px).addScaledVector(upward, Math.round(at2.y / py) * py);
    sun.position.copy(sun.target.position).addScaledVector(SUN, 16);
  }

  // Soft blob shadows under what the sun's shadow doesn't reach.
  const BACK = -10;
  const soft = document.createElement('canvas'), pen = soft.getContext('2d')!;
  soft.width = soft.height = 64;
  const fade = pen.createRadialGradient(32, 32, 0, 32, 32, 32);
  fade.addColorStop(0, '#fff'); fade.addColorStop(0.45, '#999'); fade.addColorStop(1, '#000');
  pen.fillStyle = fade;
  pen.fillRect(0, 0, 64, 64);
  const softEdge = new THREE.CanvasTexture(soft);
  const blobMat = new THREE.MeshBasicMaterial({ color: 0x000000, alphaMap: softEdge, transparent: true, opacity: 0.45, depthWrite: false, fog: false });
  const blobGeo = new THREE.CircleGeometry(0.5, 32);
  const blob = (sx: number, sz: number) => {
    const m = new THREE.Mesh(blobGeo, blobMat);
    m.rotation.x = -Math.PI / 2;
    m.position.y = 0.045; // over the grass
    m.scale.set(sx, sz, 1);
    scene.add(m);
    return m;
  };

  // ---- camera and layout
  const camera = new THREE.PerspectiveCamera(mobile ? 52 : 38, 1, 0.1, 90);
  const lay = {
    trayZ: mobile ? 2.9 : 2.7,
    spacing: mobile ? 0.5 : 0.85,
    size: mobile ? 0.36 : 0.42,
    home: mobile ? v3(0.55, 0, 1.75) : v3(1.28, 0, 1.45),
  };
  const lookAt = v3(0, 0.1, mobile ? 0.2 : 0.4);
  const camDir = v3(0, mobile ? 0.33 : 0.25, 1).normalize(); // from the yard toward the camera: low enough to look out into the forest
  // Points that must stay in view: both ends of the tray, and Zoë at home.
  const mustSee = [
    v3(-2 * lay.spacing - lay.size, 0, lay.trayZ + lay.size), v3(2 * lay.spacing + lay.size, 0, lay.trayZ + lay.size),
    lay.home.clone().add(v3(0.9, 1.1, 0)), lay.home.clone().add(v3(-0.9, 0, 0.4)),
    v3(0, 0, lay.trayZ + 0.45 + lay.size), // the VR headset once she's nudged it forward
  ];

  // ---- the yard's walls
  const yardPhysics = createYard();
  let gone = false;
  const yard = { halfW: 4, back: BACK };
  let thrown: Item | null = null;
  const buildFence = () => {
    yardPhysics.build(yard.halfW, yard.back, lay.trayZ - 0.4);
    if (thrown) thrown.read = undefined; // it may go another way now
  };

  // ---- sizing
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.clearViewOffset();
    // Back the camera away until the tray and Zoë fit, so narrow windows still show everything.
    for (let dist = 7.5; dist < 30; dist += 0.25) {
      camera.position.copy(lookAt).addScaledVector(camDir, dist);
      camera.lookAt(lookAt.x, lookAt.y + dist * 0.07, lookAt.z); // tipped up a little, for the mountain
      camera.updateMatrixWorld();
      if (mustSee.every((p) => { const q = p.clone().project(camera); return Math.abs(q.x) < 0.9 && q.y > -0.85; })) break;
    }
    // Then slide the picture down so the tray sits near the bottom edge, with more yard above.
    const low = Math.min(...mustSee.map((p) => p.clone().project(camera).y));
    camera.setViewOffset(w, h, 0, -Math.max(0, low + 0.82) * h / 2, w, h);
    const fog = scene.fog as THREE.Fog;
    fog.near = camera.position.distanceTo(lookAt) + 4;
    fog.far = fog.near + 60;
    // The fence sits at the edge of the view a few metres out.
    const depth = camera.position.z + 3;
    const halfW = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect * depth;
    yard.halfW = Math.min(6, halfW * 0.85);
    buildFence();
  }
  let alone = false; // only the meadow is here
  const ro = new ResizeObserver(() => { resize(); if (alone) drawMeadow(); }); // resizing wipes the picture
  ro.observe(canvas);
  resize();
  const lawn = buildClearing({ map: await picture, mobile, still, light, camera });
  scene.add(lawn.group);

  /** The meadow by itself, until she is here. */
  const empty = new THREE.Scene(), rest = lawn.group.children.slice(1);
  empty.fog = scene.fog;
  function drawMeadow(show = true) {
    for (const m of rest) m.visible = false;
    empty.add(lawn.group);
    if (show) renderer.render(empty, camera); else renderer.compile(empty, camera);
    scene.add(lawn.group);
    for (const m of rest) m.visible = true;
  }
  drawMeadow(false);
  await shadersBuilt(renderer);
  alone = true;
  drawMeadow();
  performance.mark('meadow');

  // ---- Zoë
  const rig = await her;
  rig.root.scale.setScalar(DOG);
  rig.root.rotation.order = 'YZX'; // turn, then pitch the nose up (the finale close-up)
  scene.add(rig.root);
  const zo = {
    pos: lay.home.clone(),
    heading: 0,
    speed: 0,
    turn: 0,
    state: 'home' as 'home' | 'goOut' | 'waitOut' | 'pet' | 'chase' | 'grab' | 'return' | 'drop' | 'zoomies' | 'goHome' | 'charge' | 'runOff' | 'offstage' | 'admire' | 'settle' | 'sleep' | 'stretch' | 'wear' | 'haul',
    t: 0, // time in the current state
    carrying: null as Item | null,
    bow: 0,
    lap: 0,
    idle: 0, // time spent waiting with nothing happening
    antic: 'bow' as 'bow' | 'out', // what she does while you wind up a throw
    out: v3(), // her waiting spot out in the field
    caught: false, // took it out of the air
    jump: 0, // time left in a catching jump
    petFrom: 'home' as 'home' | 'waitOut',
    hearts: 0,
    nudged: false, // pushed the VR headset aside to make room for the resume
    laps: 2, // zoomies length, in laps
    offTo: v3(), // where she runs off screen to fetch the resume
    charged: false,
    look: 0, // head turn set by an action (the nose flick)
    dipNow: 0, // head-down set by an action
    handing: false, // the resume hand-over: its own head moves
    finale: false, // the fourth resume throw
    pitch: 0, // nose up, for the close-up
    booped: false,
    quiet: 0, // seconds since the visitor last did anything
    napFrom: 'home' as 'home' | 'waitOut',
    sleep: 0, // 0 awake .. 1 curled up
    stretch: 0,
    chaseAfter: false, // thrown while she was still stretching
    snores: 0,
    square: false, // turned to what she's about to put down
    waited: 0,
    hand: 0, // the side she's being stroked on
    swing: 0, // dragging: 0 backing up, 1 and 2 coming round to the camera's side
  };
  const JUMP = 0.42;
  let wokeFrom = 1; // how far down she was when woken
  // An invisible box around her body: tap or stroke it to pet her.
  const petBox = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.8, 0.34), new THREE.MeshBasicMaterial({ visible: false }));
  petBox.position.set(0.12, 0.45, 0);
  rig.root.add(petBox);
  const faceVisitor = () => yawOf(-lay.home.x * 0.6, camera.position.z - lay.home.z);
  zo.heading = faceVisitor();

  // ---- physics

  // ---- the tray
  interface Item {
    mesh: THREE.Group;
    body: THREE.Mesh;
    /** How long it is on screen. */
    size: number;
    half: V3;
    /** The outer points of its real shape. A sheet of paper does without. */
    points?: { x: number; y: number; z: number }[];
    slot: V3;
    rb: Body | null;
    /** Where this throw will go, how long ago she read it, and the moment she is running for. */
    read?: { path: Moment[]; ago: number; aim?: Moment };
    blob: THREE.Mesh;
    mode: 'loading' | 'tray' | 'drag' | 'flying' | 'carried' | 'settling' | 'shoved' | 'worn';
    spin: number;
    /** Lies where it landed (shoved off the tray): don't turn it upright to show off. */
    noSpin?: boolean;
    rest?: number;
  }
  const kinds: [ModelDef, number][] = [[STILL_CAMERA, 0.8], [GRAPHICS_CARD, 1.4], [HEADSET, 0.85], [DRONE, 1.1], [CINEMA_CAMERA, 1.95]];
  const items: Item[] = kinds.map(([, scale], i) => {
    const size = lay.size * scale, mesh = new THREE.Group(), slot = v3((i - 2) * lay.spacing, 0, lay.trayZ);
    mesh.position.copy(slot);
    scene.add(mesh);
    const shade = blob(size, size * 0.8);
    shade.visible = false;
    return { mesh, body: new THREE.Mesh(), size, half: v3(size / 2, size / 2, size / 2), slot, rb: null, blob: shade, mode: 'loading', spin: i * 1.3 };
  });
  const handle = v3(); // the cinema camera's top handle, from its middle (see its box in models.ts)
  let eyesight: Eyesight | null = null;
  let coming: ReturnType<typeof modelMesh>[] = [];
  /** Downloads and unpacks the things to throw. */
  function loadTray() {
    coming = kinds.map(([kind], i) => modelMesh(kind, items[i].size, mobile));
    for (const c of coming) c.catch(() => {});
  }
  async function fillTray() {
    for (const [i, [kind]] of kinds.entries()) {
      const it = items[i];
      try {
        const { group, body, half, points } = await coming[i].then((m) => { if (kind === CINEMA_CAMERA) handle.copy(m.spot(-0.02, 0.212, -0.053)); return m; });
        if (gone) return;
        it.body = body;
        it.half.copy(half);
        it.points = points;
        it.slot.y = half.y + 0.01;
        it.mesh.position.copy(it.slot);
        it.mesh.visible = false; // until its shaders are built
        it.mesh.add(...group.children);
        if (i === 2) await prepareEyesight(renderer, scene, rig, camera);
        if (gone) return;
        if (i === 2) eyesight = createEyesight(renderer, scene, rig, it.mesh, AT_EASE, still); // her eyes, for its front screen
        renderer.compile(it.mesh, camera, scene);
        compileShadows(renderer, it.mesh, camera, scene);
        await shadersBuilt(renderer);
        if (gone) return;
        it.mesh.visible = true;
        it.mode = 'tray';
        if (i === 0) performance.mark('playable');
      } catch (e) { console.warn('Zoë: a thing to throw did not load', e); } // she plays with the rest
      await breathe();
    }
    // Last, what nobody can see yet: the resume, and the inside of her mouth.
    scene.add(paper.group);
    renderer.compile(paper.group, camera, scene);
    renderer.compile(rig.root, camera, scene);
    await shadersBuilt(renderer);
  }
  const paper = await sheet;
  paper.group.visible = false;
  let fetches = 0, payoffAt = PAYOFF; // the fetch that brings the resume
  let spice = 0; // times she's brought the resume back after you threw it
  let paperItem: Item | null = null; // the resume, once it's in the tray
  const middle = items[2].slot.clone(); // the VR headset's spot, where the resume goes

  // ---- input: drag an object from the tray and flick it
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const plane = new THREE.Plane();
  const hit = v3();
  let drag: { item: Item; id: number; hist: { x: number; y: number; t: number }[]; offset: V3; x0: number; y0: number; t0: number } | null = null;
  const toNdc = (e: PointerEvent) => {
    const r = canvas.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
  };
  const napping = () => zo.state === 'settle' || zo.state === 'sleep';
  const waiting = () => zo.state === 'home' || zo.state === 'goOut' || zo.state === 'waitOut' || zo.state === 'pet' || napping() || zo.state === 'stretch';
  const ready = () => waiting() && !thrown;
  const loaded = () => items.some((it) => it.mode !== 'loading');
  let petting: number | null = null; // pointer id stroking her
  let lastState: 'ready' | 'busy' | null = null;
  const report = () => {
    if (!loaded()) return;
    const s = ready() ? 'ready' : 'busy';
    if (s !== lastState) o.onState?.((lastState = s));
  };

  /** Which side of her the hand is on: she leans that way. */
  function strokeAt() {
    const head = rig.head.getWorldPosition(v3());
    plane.setFromNormalAndCoplanarPoint(camera.getWorldDirection(v3()).negate(), head);
    if (!ray.ray.intersectPlane(plane, hit)) return;
    const across = (hit.x - head.x) * Math.sin(zo.heading) + (hit.z - head.z) * Math.cos(zo.heading);
    zo.hand = Math.max(-1, Math.min(1, across / 0.16));
  }

  function onDown(e: PointerEvent) {
    toNdc(e);
    if (!ready() || drag) return;
    const hits = ray.intersectObjects([...items.filter((it) => it.mode === 'tray').map((it) => it.body), petBox]);
    if (!hits.length) return;
    zo.quiet = 0;
    if (napping()) {
      // Picking something up (or a pat) wakes her: a big stretch, then she's ready.
      wake();
      if (hits[0].object === petBox) return;
    }
    if (hits[0].object === petBox) {
      startPet();
      strokeAt();
      petting = e.pointerId;
      canvas.setPointerCapture(e.pointerId);
      e.preventDefault();
      return;
    }
    const item = items.find((it) => it.body === hits[0].object)!;
    // Winding up: sometimes she play bows, sometimes she trots out into the field to wait.
    if (zo.state === 'home' || zo.state === 'pet') {
      zo.antic = !still && Math.random() < 0.5 ? 'out' : 'bow';
      if (zo.antic === 'out') goOut();
      else zo.state = 'home';
    }
    // Drag on a plane facing the camera through the object.
    plane.setFromNormalAndCoplanarPoint(camera.getWorldDirection(v3()).negate(), item.mesh.position);
    ray.ray.intersectPlane(plane, hit);
    drag = { item, id: e.pointerId, hist: [{ x: e.clientX, y: e.clientY, t: e.timeStamp }], offset: item.mesh.position.clone().sub(hit), x0: e.clientX, y0: e.clientY, t0: e.timeStamp };
    item.mode = 'drag';
    canvas.setPointerCapture(e.pointerId);
    e.preventDefault();
  }
  function onMove(e: PointerEvent) {
    if (petting === e.pointerId) {
      toNdc(e);
      strokeAt();
      if (zo.state === 'pet') zo.t = Math.min(zo.t, 0.2); // stroking keeps it going
      return;
    }
    if (!drag || e.pointerId !== drag.id) {
      if (e.pointerType === 'mouse') {
        toNdc(e);
        const over = (ready() && ray.intersectObjects(items.filter((it) => it.mode === 'tray').map((it) => it.body)).length);
        const pet = !over && waiting() && ray.intersectObject(petBox).length;
        canvas.style.cursor = over ? 'grab' : pet ? 'pointer' : '';
      }
      return;
    }
    toNdc(e);
    if (ray.ray.intersectPlane(plane, hit)) {
      const p = hit.add(drag.offset);
      p.y = Math.max(drag.item.half.y, p.y);
      p.z = Math.min(p.z, lay.trayZ + 0.3);
      drag.item.mesh.position.copy(p);
    }
    drag.hist.push({ x: e.clientX, y: e.clientY, t: e.timeStamp });
    while (drag.hist.length > 2 && e.timeStamp - drag.hist[0].t > 100) drag.hist.shift();
  }
  function onUp(e: PointerEvent) {
    if (petting === e.pointerId) petting = null;
    if (!drag || e.pointerId !== drag.id) return;
    const { item, hist, x0, y0, t0 } = drag;
    drag = null;
    // A tap, not a throw (even with reduced motion): put it back.
    if (Math.hypot(e.clientX - x0, e.clientY - y0) < 10 && e.timeStamp - t0 < 400) {
      settleToSlot(item);
      return;
    }
    canvas.style.cursor = '';
    const a = hist[0], b = hist[hist.length - 1];
    const dt = Math.max(0.016, (b.t - a.t) / 1000);
    const H = canvas.clientHeight;
    const up = -(b.y - a.y) / H / dt; // view heights per second, upward
    const side = (b.x - a.x) / H / dt;
    if (up > 0.5 && e.timeStamp - b.t < 120) launch(item, up, side);
    else if (still) launch(item, 1.5, 0); // reduced motion: letting go anywhere throws
    else settleToSlot(item);
  }
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);

  // ---- throwing
  function launch(item: Item, up: number, side: number) {
    thrown = item;
    zo.quiet = 0;
    if (napping()) wake();
    if (still) {
      // No flight: hide it, then cut to it in her mouth.
      item.mode = 'carried';
      item.mesh.visible = false;
      item.blob.visible = false;
      zo.state = 'grab';
      zo.t = 0;
      return;
    }
    const p = Math.min(4, Math.max(0.5, up));
    const forward = Math.min(11, 3 + 2.1 * p), lift = Math.min(7.5, 2.4 + 1.3 * p);
    const pos = item.mesh.position;
    const rb = yardPhysics.toss({
      position: pos, rotation: item.mesh.quaternion, half: item.half, points: item.points, airDrag: 0.1, spinDrag: 0.6, bounce: 0.225, friction: 0.85,
      velocity: { x: Math.max(-3.5, Math.min(3.5, side * 2.2)), y: lift, z: -forward },
      spin: { x: -6 - Math.random() * 6, y: (Math.random() - 0.5) * 6, z: (Math.random() - 0.5) * 6 },
    });
    item.rb = rb;
    item.read = undefined;
    item.mode = 'flying';
    zo.chaseAfter = zo.state === 'stretch'; // she finishes the stretch, then goes
    if (!zo.chaseAfter) {
      zo.state = 'chase';
      zo.t = 0;
    }
    zo.caught = false;
    zo.nudged = false;
  }
  function goOut() {
    // Halfway into the field, a little to one side, then wait there for the throw.
    const side = mobile ? (Math.random() - 0.5) * Math.min(2, yard.halfW) : (Math.random() < 0.5 ? -1 : 1) * Math.min(yard.halfW - 0.8, 2.5 + 0.7 * Math.random());
    zo.out.set(side, 0, mobile ? -1.2 : -2.2);
    zo.state = 'goOut';
    zo.t = 0;
    zo.idle = 0;
  }
  function wake() {
    zo.state = 'stretch';
    zo.t = 0;
    zo.idle = 0;
    zo.quiet = 0;
    wokeFrom = zo.sleep;
  }
  function startPet() {
    if (zo.state !== 'pet') zo.petFrom = zo.state === 'waitOut' || zo.state === 'goOut' ? 'waitOut' : 'home';
    zo.state = 'pet';
    zo.t = 0;
    zo.idle = 0;
    zo.hearts = 0;
  }
  function throwOne(resume = false) {
    if (!ready()) return;
    zo.quiet = 0;
    const free = items.filter((it) => it.mode === 'tray' && (!resume || it === paperItem));
    const it = free[Math.floor(Math.random() * free.length)];
    if (it) launch(it, 1.4 + Math.random() * 1.6, (Math.random() - 0.5) * 1.2);
  }
  const tweens: { obj: THREE.Object3D; from: V3; to: V3; qa: THREE.Quaternion; qb: THREE.Quaternion; t: number; dur: number; done?: () => void }[] = [];
  function tween(obj: THREE.Object3D, to: V3, q: THREE.Quaternion, dur: number, done?: () => void) {
    for (let i = tweens.length - 1; i >= 0; i--) if (tweens[i].obj === obj) tweens.splice(i, 1);
    tweens.push({ obj, from: obj.position.clone(), to, qa: obj.quaternion.clone(), qb: q, t: 0, dur, done });
  }
  /** How each thing lies on the grass, turned a little so it shows its best side. */
  const LIES = [-0.3, -0.5, 0.3, -0.4, -0.45], swayQ = new THREE.Quaternion();
  function settleToSlot(item: Item, dur = 0.3) {
    item.mode = 'settling';
    tween(item.mesh, item.slot.clone(), new THREE.Quaternion().setFromAxisAngle(THREE.Object3D.DEFAULT_UP, LIES[items.indexOf(item)] ?? 0), dur, () => (item.mode = 'tray'));
  }

  /** The resume hangs from her mouth facing you, heading up, like a sign. */
  function hangSign() {
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(v3(0, 0, -1), v3(1, 0, 0), v3(0, -1, 0)));
    // Top edge between her jaws: the sheet is 0.4 long at 0.8 scale, so its centre sits 0.15 lower.
    tween(paper.group, v3(0.03, -(paper.half.z * 0.8 - 0.02) / DOG, 0), q, 0.01);
    paper.group.scale.setScalar(0.8 / DOG);
  }

  /** A hard nose shove: the object tumbles off into the yard and stays where it lands. */
  function shove(item: Item) {
    if (item.mode === 'flying' || item.mode === 'carried') return;
    for (let i = tweens.length - 1; i >= 0; i--) if (tweens[i].obj === item.mesh) tweens.splice(i, 1);
    if (still) {
      item.slot = v3(middle.x - 1.4 * lay.spacing, item.half.y, lay.trayZ - 1.3);
      item.mesh.position.copy(item.slot);
      item.mode = 'tray';
      item.noSpin = true;
      return;
    }
    const p = item.mesh.position;
    const rb = yardPhysics.toss({
      position: { x: p.x, y: Math.max(p.y, item.half.y + 0.05), z: p.z }, rotation: item.mesh.quaternion, half: item.half, points: item.points, airDrag: 0, spinDrag: 0.5, bounce: 0.25, friction: 0.85,
      velocity: { x: -2.5, y: 1.5, z: -1.9 }, spin: { x: -1, y: 5, z: 1.5 }, // back and to her right, clear of its neighbour
    });
    item.rb = rb;
    item.mode = 'shoved';
    item.rest = 0;
  }

  // ---- Zoë's brain
  const mouthWorld = () => rig.mouth.getWorldPosition(v3());
  /** Turns her toward a heading with some weight to it: she eases into a turn and out of it. */
  function turnTo(dt: number, want: number, eager: number, most: number) {
    const goal = Math.max(-most, Math.min(most, wrap(want - zo.heading) * eager));
    zo.turn += (goal - zo.turn) * (1 - Math.exp(-dt * 14));
    zo.heading = wrap(zo.heading + zo.turn * dt);
  }
  function steer(dt: number, target: V3, top: number, arrive = 0.25) {
    const dx = target.x - zo.pos.x, dz = target.z - zo.pos.z;
    const dist = Math.hypot(dx, dz);
    const want = yawOf(dx, dz);
    const diff = wrap(want - zo.heading);
    turnTo(dt, want, 12, zo.speed > 3 ? 3.2 : 5);
    // Slow for sharp turns and on arrival.
    const goal = Math.min(top, Math.max(0.6, Math.sqrt(9 * Math.max(0, dist - arrive)))) * (Math.abs(diff) > 1.4 ? 0.35 : 1);
    zo.speed += Math.min((goal - zo.speed) * (1 - Math.exp(-dt * (goal < zo.speed ? 9 : 4))), 10 * dt); // she gathers herself, and brakes harder than she starts
    zo.pos.x += Math.cos(zo.heading) * zo.speed * dt;
    zo.pos.z -= Math.sin(zo.heading) * zo.speed * dt;
    return dist;
  }
  // The VR headset's spot on her face (placeHeadset), and where it flew from.
  const worn = new THREE.Object3D();
  wearHeadset(worn, items[2].size);
  const wearFrom = { p: v3(), q: new THREE.Quaternion(), s: v3() };
  function carry(thing: THREE.Object3D, half?: V3) {
    rig.mouth.attach(thing);
    // Held across the jaws: long side sideways. A solid thing hangs from its top edge, clear of her chin; the resume by its top edge.
    tween(thing, half ? v3(0.03 + 0.25 * half.z / DOG, -0.85 * half.y / DOG, 0) : v3(PAPER_AHEAD, -0.005, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, Math.PI / 2, 0)), still ? 0.01 : 0.26);
  }
  const PAPER_AHEAD = (paper.half.z - 0.035) / DOG;
  /** How far down she reaches with something in her mouth: until its underside meets the ground. */
  const lowEnough = () => (zo.carrying && zo.carrying !== paperItem ? Math.max(0.35, Math.min(1, 1 - (1.7 * zo.carrying.half.y) / 0.75)) : 0.85);
  /** Lifts a thing just enough that no corner is under the ground. */
  const M = new THREE.Matrix4(), W3 = v3();
  function keepAbove(thing: THREE.Object3D, half: V3) {
    thing.updateWorldMatrix(true, false);
    const e = thing.matrixWorld.elements, low = e[13] - Math.abs(e[1]) * half.x - Math.abs(e[5]) * half.y - Math.abs(e[9]) * half.z;
    if (low >= 0.012) return;
    W3.set(e[12], e[13] + 0.012 - low, e[14]);
    thing.position.copy(thing.parent ? W3.applyMatrix4(M.copy(thing.parent.matrixWorld).invert()) : W3);
  }
  const held = { thing: null as THREE.Object3D | null, at: v3() }; // where it hangs when nothing is in the way
  /** Where she stands to put something down so that it is right under her mouth. */
  const facing = (to: V3) => yawOf((camera.position.x - to.x) * 0.5, camera.position.z - to.z);
  function standFor(to: V3, reach: number) {
    const h = facing(to);
    return v3(to.x - Math.cos(h) * reach, 0, to.z + Math.sin(h) * reach);
  }

  // The cinema camera is too big to carry: she takes it by the handle on top and drags it, walking backwards, broadside on
  // so it shows on both sides of her. At the tray she comes round to its side, which turns the lens to the front.
  const heavy = () => zo.carrying === items[4];
  const HAUL = 0.74; // her mouth, ahead of where she stands, reaching down to the handle
  const PARK = yawOf(-1, mobile ? 2.2 : 0.45); // which way she faces as she leaves it there
  const tow = { from: v3(), turn: new THREE.Quaternion(), k: 0, yaw: 0, dip: 0.6 };
  const towQ = new THREE.Quaternion(), grip = v3();
  function hitch() {
    tow.from.copy(items[4].mesh.position);
    tow.turn.copy(items[4].mesh.quaternion);
    tow.k = 0;
    tow.yaw = zo.heading + Math.PI;
    tow.dip = still ? 0 : 0.75;
  }
  function trail(dt: number) {
    const it = items[4], m = mouthWorld();
    tow.k = still ? 1 : Math.min(1, tow.k + dt / 0.7);
    tow.yaw += wrap(zo.heading + Math.PI - tow.yaw) * (1 - Math.exp(-dt * 6)); // its weight makes it lag as she turns
    const tug = still ? 0 : Math.min(1, Math.abs(zo.speed)) * (0.05 + 0.035 * Math.sin(zo.t * 7)); // the near side lifts a little as she pulls
    towQ.setFromEuler(new THREE.Euler(0, tow.yaw, tug, 'YXZ'));
    grip.copy(handle).applyQuaternion(towQ);
    // Her mouth finds the handle's height.
    if (!still) tow.dip = Math.max(0.2, Math.min(1, tow.dip + (m.y - (it.half.y + 0.01 + handle.y)) * dt * 5));
    const k = smooth(tow.k);
    it.mesh.position.lerpVectors(tow.from, v3(m.x - grip.x, it.half.y + 0.01 + tug * 0.12, m.z - grip.z), k);
    it.mesh.quaternion.slerpQuaternions(tow.turn, towQ, k);
    keepAbove(it.mesh, v3(it.half.x * 0.8, it.half.y, it.half.z * 0.8));
  }
  function setDown(thing: THREE.Object3D, at: V3, q: THREE.Quaternion, done?: () => void) {
    scene.attach(thing);
    tween(thing, at, q, still ? 0.01 : 0.35, done);
  }

  function think(dt: number) {
    zo.t += dt;
    const it = thrown;
    zo.quiet = drag || petting !== null ? 0 : zo.quiet + dt;
    // Reduced motion: she stays standing, no nap.
    if (!still && zo.quiet > NAP && (zo.state === 'home' || zo.state === 'waitOut')) {
      zo.napFrom = zo.state;
      zo.state = 'settle';
      zo.t = 0;
      zo.bow = 0;
    }
    zo.stretch = 0;
    const fromX = zo.pos.x, fromZ = zo.pos.z;
    switch (zo.state) {
      case 'settle': {
        // Circle down onto her belly; her eyes close once she's down.
        zo.speed *= Math.exp(-dt * 8);
        // She always lies down facing you.
        const want = yawOf(camera.position.x - zo.pos.x, camera.position.z - zo.pos.z);
        if (still) zo.heading = want; else turnTo(dt, want, 5, 4);
        zo.sleep = still ? 1 : Math.min(1, zo.t / SETTLE);
        if (zo.sleep >= 1) {
          zo.state = 'sleep';
          zo.t = 0;
          zo.snores = 0;
        }
        break;
      }
      case 'sleep': {
        zo.sleep = 1;
        if (!still && zo.t > 1.5 + zo.snores * 1.6) {
          zo.snores++;
          const a = anchor(-0.25);
          o.onSnore?.(a.x, a.y);
        }
        break;
      }
      case 'stretch': {
        // Up off her belly, a long front stretch (a bow), then the back legs pushed out behind.
        const t = still ? STRETCH : zo.t;
        zo.sleep = Math.max(0, wokeFrom * (1 - t / 1.1));
        zo.bow = t > 0.9 && t < 1.9 ? 1 : 0;
        zo.stretch = t > 2 && t < 2.7 ? 1 : 0;
        if (t >= STRETCH) {
          zo.sleep = 0;
          zo.bow = 0;
          zo.state = zo.chaseAfter ? 'chase' : zo.napFrom;
          zo.chaseAfter = false;
          zo.t = 0;
          zo.idle = 0;
        }
        break;
      }
      case 'home': {
        zo.speed *= Math.exp(-dt * 6);
        // Turn to face the visitor, or what's being dragged.
        const look = drag ? drag.item.mesh.position : camera.position;
        const want = yawOf(look.x - zo.pos.x, look.z - zo.pos.z);
        if (!still) turnTo(dt, want, 3, 4);
        zo.bow = drag && !still && zo.antic === 'bow' ? 1 : 0;
        // Left alone a while, she may wander out into the field to wait for a throw.
        zo.idle = drag ? 0 : zo.idle + dt;
        if (!still && zo.idle > 7 && Math.random() < dt * 0.15) goOut();
        break;
      }
      case 'goOut': {
        zo.bow = 0;
        if (steer(dt, zo.out, TROT * 1.4, 0.05) < 0.1) {
          zo.state = 'waitOut';
          zo.t = 0;
        }
        break;
      }
      case 'waitOut': {
        // Facing you, half crouched, wagging slowly. Gives up after a while.
        zo.speed *= Math.exp(-dt * 6);
        const want = yawOf(camera.position.x - zo.pos.x, camera.position.z - zo.pos.z);
        turnTo(dt, want, 3, 4);
        zo.bow = 0.25;
        zo.idle = drag ? 0 : zo.idle + dt;
        if (zo.idle > 14) {
          zo.state = 'goHome';
          zo.t = 0;
        }
        break;
      }
      case 'pet': {
        zo.speed *= Math.exp(-dt * 8);
        zo.bow = 0;
        const want = yawOf(camera.position.x - zo.pos.x, camera.position.z - zo.pos.z);
        if (!still) turnTo(dt, want, 2, 4);
        // A heart every so often while she's being petted.
        if (zo.t >= zo.hearts * 0.45) {
          zo.hearts++;
          const a = anchor();
          o.onPet?.(a.x, a.y);
        }
        if (zo.t > 1.5 && petting === null) {
          zo.state = zo.petFrom;
          zo.t = 0;
        }
        break;
      }
      case 'chase': {
        zo.bow = 0;
        if (!it?.rb) break;
        const p = it.rb.position;
        const v = it.rb.velocity;
        // She reads the throw (KEV-572): she runs for the first moment she can be there to take it, bounces included.
        const m = mouthWorld();
        if (it.read) it.read.ago += dt;
        else it.read = { path: yardPhysics.lookAhead(it.rb), ago: 0 };
        const { path, ago, aim } = it.read;
        if (!aim || ago > aim.time + 0.1) it.read.aim = readThrow(path, ago, { x: m.x, z: m.z, mouth: m.y, speed: RUN * 0.8, catches: it !== items[4], low: it.half.y + 0.3 });
        const goal = it.read.aim!.position, target = v3(goal.x, 0, goal.z);
        const dist = steer(dt, target, RUN, 0.45 * DOG);
        // Close enough to her mouth on the way down: she jumps and catches it.
        if (!still && it !== items[4] && p.y > 0.3 && v.y < 1 && m.distanceTo(v3(p.x, p.y, p.z)) < 0.45) {
          zo.caught = true;
          zo.jump = JUMP;
          zo.state = 'grab';
          zo.t = 0.25;
          break;
        }
        const near = Math.hypot(m.x - p.x, m.z - p.z);
        const slow = Math.hypot(v.x, v.y, v.z) < 1.2 && p.y < it.half.y + 0.3;
        if ((near < 0.35 && slow) || (dist < 0.55 * DOG && slow) || zo.t > 9) {
          zo.state = 'grab';
          zo.t = 0;
        }
        break;
      }
      case 'grab': {
        zo.speed *= Math.exp(-dt * 10);
        if (zo.t > (still ? 0.35 : 0.3) && it && !zo.carrying && !(it.mode === 'carried' && it.mesh.parent === rig.mouth)) {
          if (it.rb) {
            yardPhysics.remove(it.rb);
            it.rb = null;
          }
          if (fetches + 1 === payoffAt && still && it !== items[4]) {
            // Reduced motion: no running off, she simply has the resume instead.
            paper.group.visible = true;
            paper.group.position.copy(mouthWorld());
            carry(paper.group);
            it.mesh.visible = true;
            it.blob.visible = true;
            it.mesh.position.copy(it.slot).setY(it.slot.y + 0.6);
            it.mesh.quaternion.identity();
            settleToSlot(it, 0.4);
            zo.carrying = null;
          } else {
            it.mode = 'carried';
            it.mesh.visible = true;
            if (it === items[4]) hitch();
            else carry(it.mesh, it === paperItem ? undefined : it.half);
            zo.carrying = it;
            if (it === paperItem) spice++;
          }
        }
        if (zo.t > (still ? 1.3 : 0.55)) {
          // The resume, thrown back at her: each time she's a little less patient about it.
          const resume = !!paperItem && zo.carrying === paperItem;
          // Third fetch: she has an idea, and runs off screen with it.
          if (heavy() && !paperItem && fetches + 1 === payoffAt) payoffAt++; // her hands are full: the idea comes next time
          const payoff = !still && fetches + 1 === payoffAt && !paperItem;
          // Fourth resume throw: the finale. She runs off with it, then pops up in your face.
          zo.finale = resume && spice >= 4;
          if (payoff || (zo.finale && !still)) {
            const side = zo.pos.x >= 0 ? 1 : -1;
            zo.offTo.set(side * (yard.halfW + 4), 0, -2.5);
          }
          zo.laps = 2;
          // The VR headset, once the resume is down: she puts it on (KEV-441).
          const wear = zo.carrying === items[2] && !!paperItem;
          zo.swing = 0;
          zo.square = false;
          zo.waited = 0;
          zo.state = heavy() && !still ? 'haul' : wear ? 'wear' : payoff || (zo.finale && !still) ? 'runOff' : zo.finale ? 'charge' : still ? 'drop' : resume && spice === 3 ? 'zoomies' : 'return';
          if (zo.finale) o.onSpice?.(spice);
          if (zo.finale && still) hangSign();
          zo.t = 0;
          zo.lap = 0;
        }
        break;
      }
      case 'runOff': {
        // Out of the yard past the edge of the screen...
        const dist = steer(dt, zo.offTo, RUN, 0);
        const ndc = zo.pos.clone().project(camera);
        if ((Math.abs(ndc.x) > 1.25 || dist < 0.3) && zo.finale) {
          zo.state = 'charge';
          zo.t = 0;
          hangSign();
        } else if (Math.abs(ndc.x) > 1.25 || dist < 0.3) {
          // ...where she swaps it for the resume. The object drops back into the tray.
          const it = zo.carrying!;
          zo.carrying = null;
          scene.attach(it.mesh);
          it.mesh.position.copy(it.slot).setY(it.slot.y + 1.5);
          it.mesh.quaternion.identity();
          settleToSlot(it, 0.5);
          paper.group.visible = true;
          rig.mouth.add(paper.group);
          paper.group.position.set(PAPER_AHEAD, -0.005, 0);
          paper.group.quaternion.setFromEuler(new THREE.Euler(0, Math.PI / 2, 0));
          paper.group.scale.setScalar(1 / DOG);
          zo.state = 'offstage';
          zo.t = 0;
        }
        break;
      }
      case 'offstage': {
        zo.speed *= Math.exp(-dt * 6);
        if (zo.t > 0.8) {
          zo.state = 'return';
          zo.t = 0;
        }
        break;
      }
      case 'admire': {
        // Back behind the resume, then a big play bow at it.
        const spot = v3(middle.x, 0, lay.trayZ - 0.85);
        const dist = zo.bow > 0 ? 0 : steer(dt, spot, TROT * 1.4, 0.02);
        if (dist < 0.1 || zo.bow > 0) {
          zo.speed *= Math.exp(-dt * 8);
          const want = faceVisitor();
          turnTo(dt, want, 6, 4);
          if (zo.bow === 0) {
            zo.bow = 1;
            zo.t = 0.02;
            o.onResume?.();
          }
          if (zo.t > 2.4) {
            zo.bow = 0;
            zo.state = 'goHome';
            zo.t = 0;
          }
        }
        break;
      }
      case 'haul': {
        const slot = items[4].slot, spot = v3(slot.x - Math.cos(PARK) * HAUL, 0, slot.z + Math.sin(PARK) * HAUL);
        if (zo.swing === 0) {
          // Rump first, looking at what she drags, in tugs.
          const dx = spot.x - zo.pos.x, dz = spot.z - zo.pos.z, dist = Math.hypot(dx, dz);
          turnTo(dt, yawOf(-dx, -dz), 4, 1.6);
          const goal = -Math.min(1.75, Math.max(0.5, dist * 2)) * (0.8 + 0.2 * Math.sin(zo.t * 7)) * (Math.abs(wrap(yawOf(-dx, -dz) - zo.heading)) > 1 ? 0.2 : 1);
          zo.speed += (goal - zo.speed) * (1 - Math.exp(-dt * 4));
          if (dist < 0.12 || zo.t > 14) zo.swing = 1;
        } else {
          // Round behind the tray to its side; nothing else stands in the way of the swing.
          zo.speed *= Math.exp(-dt * 8);
          const want = zo.swing === 1 ? 2.6 : PARK; // by way of the back, not the front
          turnTo(dt, want, 5, 1.9);
          if (zo.swing === 1 && Math.abs(wrap(want - zo.heading)) < 0.4) zo.swing = 2;
          if (zo.swing === 2 && Math.abs(wrap(want - zo.heading)) < 0.06 && Math.abs(wrap(zo.heading + Math.PI - tow.yaw)) < 0.12) {
            zo.state = 'drop';
            zo.square = true;
            zo.t = 0;
          }
        }
        zo.pos.x += Math.cos(zo.heading) * zo.speed * dt;
        zo.pos.z -= Math.sin(zo.heading) * zo.speed * dt;
        break;
      }
      case 'return': {
        // First delivery: stand behind the middle of the tray to make room there.
        const delivering = paper.group.parent === rig.mouth && !paperItem;
        const target = delivering ? standFor(middle, 1.02) : standFor(zo.carrying!.slot, zo.carrying === paperItem ? 0.98 : 0.76 + 0.25 * zo.carrying!.half.z);
        const dist = steer(dt, target, RUN * 0.85, 0.05);
        if (dist < 0.12) {
          zo.state = 'drop';
          zo.square = false;
          zo.waited = 0;
          zo.t = 0;
        }
        break;
      }
      case 'drop': {
        zo.speed *= Math.exp(-dt * 10);
        // Turn to the visitor to hand it over.
        if (!still) {
          const want = heavy() ? PARK : facing(zo.carrying ? zo.carrying.slot : middle);
          turnTo(dt, want, 6, 4);
          // First she squares up to the spot, and only then does she reach down.
          if (!zo.square) {
            zo.waited += dt;
            zo.square = (Math.abs(wrap(want - zo.heading)) < 0.12 && zo.speed < 0.3) || zo.waited > 1.2;
            zo.t = 0;
            break;
          }
        }
        const delivering = paper.group.parent === rig.mouth && !paperItem;
        if (delivering) {
          // Lunge at the VR headset and flick it away with her nose, then lay the resume down
          // in its place. Her right is world -x while she faces you, so she swings to her right.
          zo.handing = true;
          if (!still) {
            const t = zo.t;
            const fwd = v3(Math.cos(zo.heading), 0, -Math.sin(zo.heading));
            // Head low beside it, then a long push across with her muzzle, and only then the resume.
            if (t > 0.2 && t < 0.5) zo.pos.addScaledVector(fwd, dt * 0.95);
            else if (t > 1.05 && t < 1.4) zo.pos.addScaledVector(fwd, -dt * 0.8);
            zo.look = t < 0.5 ? 0.6 : t < 1.05 ? -0.75 : 0;
            zo.dipNow = t < 1.05 ? 0.62 : t < 1.4 ? 0.3 : 0.85;
          }
          if (zo.t > (still ? 0 : 0.68) && !zo.nudged) {
            zo.nudged = true; // contact, as her nose comes across the middle
            shove(items[2]);
          }
          if (zo.t > (still ? 0.01 : 1.75)) {
            zo.look = 0;
            const spot = middle.clone().setY(0.062);
            setDown(paper.group, spot, new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0.12, 0)), () => {
              paperItem = { mesh: paper.group, body: paper.body, size: 0.42, half: paper.half, slot: spot.clone(), rb: null, blob: new THREE.Mesh(), mode: 'tray', spin: 0 };
              items.push(paperItem);
              if (still) o.onResume?.(); // otherwise she announces it with a play bow (admire)
            });
            fetches++;
            thrown = null;
          }
        } else if (zo.t > (still ? 0.01 : 0.36) && zo.carrying) {
          const item = zo.carrying;
          zo.carrying = null;
          item.mode = 'settling';
          setDown(item.mesh, item.slot.clone(), new THREE.Quaternion(), () => (item.mode = 'tray'));
          if (item === paperItem) o.onSpice?.(spice);
          fetches++;
          thrown = null;
        }
        if (zo.t > (still ? 0.3 : fetches === payoffAt ? 2.2 : 0.75) && !zo.carrying && paper.group.parent !== rig.mouth) {
          zo.laps = 1;
          zo.handing = false;
          zo.dipNow = 0;
          zo.state = fetches === payoffAt && !still ? 'zoomies' : still ? 'home' : 'goHome';
          zo.t = 0;
          zo.lap = 0;
        }
        break;
      }
      case 'zoomies': {
        // Fast laps of the yard, leaning into the turn.
        const r = zo.laps < 2 ? (mobile ? 0.8 : 1.1) : mobile ? 1.3 : 2.2, c = v3(0, 0, mobile ? 0.6 : 0.4);
        zo.lap += dt * (zo.speed / r);
        const a = zo.lap + Math.atan2(-(zo.pos.z - c.z), zo.pos.x - c.x);
        const target = v3(c.x + Math.cos(a + 0.5) * r, 0, c.z - Math.sin(a + 0.5) * r);
        steer(dt, target, RUN * 1.05, 0);
        if (zo.lap > Math.PI * 2 * zo.laps) {
          zo.state = zo.carrying ? 'return' : fetches === payoffAt ? 'admire' : 'goHome';
          zo.bow = 0;
          zo.t = 0;
        }
        break;
      }
      case 'charge': {
        // The finale: her head rises into the picture from the bottom, resume in mouth, filling
        // the screen; she lunges and boops the glass; then the resume page opens.
        const t = zo.t;
        zo.speed = 0;
        const rise = still ? 1 : 1 - Math.pow(1 - Math.min(1, t / 0.75), 3);
        const lunge = still ? 0 : t < 1.3 ? 0 : t < 1.45 ? (t - 1.3) / 0.15 : t < 1.8 ? 1 - (t - 1.45) / 0.35 : 0;
        closeUp(rise, lunge);
        if (t > (still ? 0.5 : 1.45) && !zo.booped) {
          zo.booped = true;
          o.onBoop?.();
        }
        if (t > (still ? 1.8 : 2.4) && !zo.charged) {
          zo.charged = true;
          o.onFourthWall?.();
        }
        break;
      }
      case 'wear': {
        // Toss it up off her nose and duck into it, then on with the game.
        zo.speed *= Math.exp(-dt * 8);
        const h = items[2];
        const t = still ? 1 : zo.t;
        if (h.mode === 'carried' && t > 0.3) {
          rig.head.attach(h.mesh); // keeps it where it is; then it flies onto her face
          h.mode = 'worn';
          wearFrom.p.copy(h.mesh.position);
          wearFrom.q.copy(h.mesh.quaternion);
          wearFrom.s.copy(h.mesh.scale);
          for (let i = tweens.length - 1; i >= 0; i--) if (tweens[i].obj === h.mesh) tweens.splice(i, 1);
        }
        if (h.mode === 'worn') {
          const k = smooth(Math.min(1, (t - 0.3) / 0.45));
          h.mesh.position.lerpVectors(wearFrom.p, worn.position, k).y += Math.sin(Math.PI * k) * 0.25;
          h.mesh.quaternion.copy(wearFrom.q).slerp(worn.quaternion, k);
          h.mesh.scale.lerpVectors(wearFrom.s, worn.scale, k);
        }
        zo.dipNow = t > 0.15 && t < 0.3 ? 0.5 : 0; // nose down to flick it up
        if (t > 1.1) {
          zo.carrying = null;
          zo.dipNow = 0;
          fetches++;
          thrown = null;
          zo.state = still ? 'home' : 'zoomies';
          zo.laps = 1;
          zo.lap = 0;
          zo.t = 0;
        }
        break;
      }
      case 'goHome': {
        const dist = steer(dt, lay.home, TROT, 0.05);
        if (dist < 0.1) {
          zo.state = 'home';
          zo.t = 0;
        }
        break;
      }
    }
    // Nothing steered her just now: she coasts to a stop rather than halting between two frames.
    if (Math.abs(zo.speed) > 0.01 && zo.pos.x === fromX && zo.pos.z === fromZ && !['charge', 'offstage'].includes(zo.state)) {
      zo.pos.x += Math.cos(zo.heading) * zo.speed * dt;
      zo.pos.z -= Math.sin(zo.heading) * zo.speed * dt;
    }
  }

  /** Places her so her face fills the picture, looking straight into the camera. */
  function closeUp(rise: number, lunge: number) {
    const C = camera.position;
    const aim = v3(0, -0.2, 0.5).unproject(camera).sub(C).normalize(); // just below the middle
    // Her mouth this far away fits her head above and the resume hanging below.
    const D = 0.5 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const at = C.clone().addScaledVector(aim, D - lunge * (D - 0.4));
    zo.heading = yawOf(-aim.x, -aim.z);
    zo.pitch = Math.atan2(-aim.y, Math.hypot(aim.x, aim.z)); // nose up toward the camera
    // Where her mouth sits relative to her paws in the current pose.
    const off = mouthWorld().sub(rig.root.position);
    const up = v3(0, 1, 0).applyQuaternion(camera.quaternion);
    zo.pos.copy(at).sub(off).addScaledVector(up, -(1 - rise) * 1.3);
  }

  /** The point just above her head, in canvas CSS pixels. */
  function anchor(up = 0.45) {
    const p = rig.head.getWorldPosition(v3()).add(v3(0, up * DOG, 0)).project(camera);
    return { x: ((p.x + 1) / 2) * canvas.clientWidth, y: ((1 - p.y) / 2) * canvas.clientHeight };
  }

  // ---- loop
  // THREE.Timer replaces the deprecated Clock; connect() pauses it while the tab is hidden.
  const timer = new THREE.Timer();
  timer.connect(document);
  let raf = 0;
  const keepUp = createSharpness(sharpest);
  let allHere = false, lastHeading = zo.heading, droop = 0;
  const herMiddle = v3(), aboutHer = v3(), abouts: THREE.Vector3[] = [];
  function frame(now?: number) {
    raf = requestAnimationFrame(frame);
    timer.update(now);
    const sharper = allHere && keepUp(timer.getDelta() * 1000); // not while things still load
    if (sharper) renderer.setPixelRatio(sharper);
    const dt = Math.min(0.05, timer.getDelta());
    if (!still) yardPhysics.step(dt);
    think(dt);
    report();

    // Thrown object follows its body; tray objects turn slowly to show themselves off.
    for (const it of items) {
      if (it.rb) {
        const p = it.rb.position, q = it.rb.rotation;
        it.mesh.position.set(p.x, p.y, p.z);
        it.mesh.quaternion.set(q.x, q.y, q.z, q.w);
        if (it.mode === 'shoved') {
          // Once it has come to rest, it stays there: its new spot.
          const v = it.rb.velocity;
          it.rest = Math.hypot(v.x, v.y, v.z) < 0.05 ? (it.rest ?? 0) + dt : 0;
          if (it.rest > 0.4) {
            yardPhysics.remove(it.rb);
            it.rb = null;
            it.slot = it.mesh.position.clone();
            it.mode = 'tray';
            it.noSpin = true;
          }
        }
      } else if (it.mode === 'tray' && !still && !it.noSpin) {
        it.spin += dt * 0.5;
        // Eased toward, so a thing just put down turns to its place instead of jumping there.
        it.mesh.quaternion.slerp(swayQ.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, (LIES[items.indexOf(it)] ?? 0) + Math.sin(it.spin) * 0.1), 1 - Math.exp(-dt * 3));
      }
      const wp = it.mesh.getWorldPosition(v3());
      it.blob.visible = it.mesh.visible && !['loading', 'carried', 'worn'].includes(it.mode);
      it.blob.position.set(wp.x, 0.045, wp.z);
      const s = Math.max(0.3, 1 - wp.y * 0.25);
      it.blob.scale.set(it.half.x * 2.3 * s, it.half.z * 2.3 * s, 1);
    }
    if (held.thing?.parent === rig.mouth) held.thing.position.copy(held.at);
    for (let i = tweens.length - 1; i >= 0; i--) {
      const tw = tweens[i];
      tw.t += dt;
      const k = smooth(Math.min(1, tw.t / tw.dur));
      tw.obj.position.lerpVectors(tw.from, tw.to, k);
      tw.obj.quaternion.copy(tw.qa).slerp(tw.qb, k);
      if (tw.t >= tw.dur) {
        tweens.splice(i, 1);
        tw.done?.();
      }
    }

    // Zoë.
    rig.root.position.copy(zo.pos);
    // A catch is a little hop.
    if (zo.jump > 0) {
      zo.jump = Math.max(0, zo.jump - dt);
      rig.root.position.y = 0.22 * Math.sin(Math.PI * (1 - zo.jump / JUMP));
    }
    rig.root.rotation.set(0, zo.heading, zo.state === 'charge' ? zo.pitch : 0);
    const dipping = !zo.caught && (zo.state !== 'drop' || zo.square) && (zo.state === 'grab' || (zo.state === 'drop' && zo.t < 0.5));
    // Waiting for a throw, her head follows you (or what you're holding); otherwise straight ahead.
    let look = zo.look;
    if (zo.state === 'home' || zo.state === 'waitOut' || zo.state === 'pet') {
      const d = drag ? drag.item.mesh.position : camera.position;
      look = wrap(yawOf(d.x - zo.pos.x, d.z - zo.pos.z) - zo.heading);
    }
    const wag =
      zo.state === 'zoomies' ? 1
      : zo.state === 'pet' ? 0.7
      : zo.state === 'waitOut' ? (drag ? 0.7 : 0.25) // slow, hopeful wag
      : zo.state === 'home' ? (spice >= 2 ? 0.12 : drag ? 1 : 0.6) // after a couple of resume throws, she's not amused
      : napping() ? 0.05
      : zo.state === 'stretch' ? 0.5
      : 0.8;
    const turnRate = dt > 0 ? wrap(zo.heading - lastHeading) / dt : 0;
    lastHeading = zo.heading;
    const motion = {
      speed: zo.speed / DOG,
      turn: zo.state === 'charge' || napping() ? 0 : turnRate,
      sleep: zo.sleep,
      stretch: zo.stretch,
      wag,
      bow: zo.bow,
      carry: (!!zo.carrying && !(heavy() && zo.state === 'drop' && zo.t > 0.3)) || paper.group.parent === rig.mouth,
      look,
      lean: Math.max(-0.3, Math.min(0.3, -zo.turn * zo.speed * 0.03)),
      dip: still ? 0 : Math.max(zo.state === 'haul' ? tow.dip : dipping && !zo.handing ? (zo.state === 'drop' ? (heavy() ? tow.dip : lowEnough()) : zo.state === 'grab' && zo.carrying ? (heavy() ? tow.dip : lowEnough()) : 1) : 0, zo.dipNow),
      pet: zo.state === 'pet' ? 1 : 0,
      petSide: zo.hand,
      still,
    };
    rig.animate(dt, motion);
    // Grass only where it can be seen in front of something: her, and whatever lies about.
    lawn.step(dt, [aboutHer.set(zo.pos.x, zo.pos.z, 1.25), ...items.map((it, i) => (it.mesh.visible && !['carried', 'worn'].includes(it.mode) ? (abouts[i] ??= v3()).set(it.mesh.position.x, it.mesh.position.z, it.size * 0.8) : (abouts[i] ??= v3()).set(0, 1e3, 0)))]);
    eyesight?.step(dt, items[2].mode === 'worn' && !(zo.state === 'wear' && zo.t < 0.8));
    const paperHeld = paper.group.parent === rig.mouth;
    held.thing = paperHeld ? paper.group : zo.carrying && !heavy() ? zo.carrying.mesh : null;
    if (heavy()) trail(dt);
    else if (held.thing?.parent === rig.mouth) {
      held.at.copy(held.thing.position);
      if (zo.state !== 'charge') keepAbove(held.thing, paperHeld ? paper.half : zo.carrying!.half);
    }
    for (const it of items) if (it.mode === 'settling' && it.mesh.parent === scene) keepAbove(it.mesh, it.half);
    // Paper hangs from her teeth, except as the sign in the finale, and lies flat on the ground.
    const hang = paperHeld && zo.state !== 'charge' ? 1 - 0.75 * zo.dipNow : 0;
    droop += (hang - droop) * (1 - Math.exp(-dt * 9));
    paper.droop(still ? hang : droop);
    if (o.onAnchor) {
      // The bubble only shows while she's with you, not while she's running about.
      const a = anchor();
      const calm = ['home', 'waitOut', 'pet', 'drop', 'charge', 'admire', 'goHome', 'settle', 'sleep', 'stretch'].includes(zo.state);
      const f = zo.pos.clone().add(v3(0, 0, 0.45)).project(camera);
      o.onAnchor(a.x, a.y, calm, ((1 - f.y) / 2) * canvas.clientHeight);
    }
    fitShadows([[herMiddle.copy(zo.pos).setY(zo.pos.y + 0.6), 1.15], ...items.filter((it) => it.mesh.parent === scene).map((it) => [it.mesh.position, it.size * 0.75] as [THREE.Vector3, number])]);
    renderer.render(scene, camera);
  }
  // Her shaders are built in the background (a second or two in Safari). What she doesn't show yet waits until she is on screen.
  const inside = rig.root.getObjectByName('mouth')!, holder = inside.parent!, all = holder.children;
  holder.children = all.filter((c) => c !== inside);
  renderer.compile(scene, camera);
  compileShadows(renderer, rig.root, camera, scene);
  holder.children = all;
  loadTray();
  await shadersBuilt(renderer);
  alone = false;
  frame();
  performance.mark('zoe');
  // She is on screen: now the things to throw.
  void fillTray().then(() => setTimeout(() => (allHere = true), 500));

  return {
    throwOne,
    debug: () => ({ renderer, scene, camera, root: rig.root, zo, nearFinale: () => (spice = 3), nearResume: () => (payoffAt = fetches + 1), paper: paper.group.position.toArray(), onGround: paper.group.parent === scene, visible: paper.group.visible, scale: paper.group.scale.toArray(), state: zo.state, fetches, speed: zo.speed, quiet: zo.quiet, headset: items[2].mode,
      feet: Object.values(rig.legs).map((l) => l[2].getWorldPosition(v3()).toArray()) }),
    dispose() {
      cancelAnimationFrame(raf);
      timer.dispose();
      ro.disconnect();
      canvas.removeEventListener('pointerdown', onDown);
      canvas.removeEventListener('pointermove', onMove);
      canvas.removeEventListener('pointerup', onUp);
      canvas.removeEventListener('pointercancel', onUp);
      rig.dispose();
      gone = true;
      scene.traverse((m) => {
        if (m instanceof THREE.Mesh && m.geometry !== blobGeo) m.geometry.dispose();
      });
      blobGeo.dispose();
      blobMat.dispose();
      lawn.dispose();
      eyesight?.dispose();
      softEdge.dispose();
      room.dispose();
      renderer.dispose();
    },
  };
}
