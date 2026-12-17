// Zoë fetch (KEV-430): the hidden /zoe page. Five of the site's objects sit in a tray at the
// front; drag one and flick it into the yard and Zoë runs it down and brings it back. On the
// third fetch she brings back Kevan's résumé instead and leaves it with you, then does zoomies.
// Rapier throws the objects; Zoë herself is animated (zoe-rig.ts), not simulated.
// Reduced motion: no flight and no running. A throw cuts straight to the object in her mouth.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d';
import { builder, bunny, dslr, gpu, piBoard, vrHeadset, type Kind } from './pile-parts';
import { INK, toonRamp } from './pile';
import { createZoeRig, placeHeadset } from './zoe-rig';

export interface FetchOptions {
  canvas: HTMLCanvasElement;
  mobile: boolean;
  reducedMotion: boolean;
  /** Zoë is out fetching (busy) or back and waiting for the next throw (ready). */
  onState?(state: 'ready' | 'busy'): void;
  /** She brought the résumé (the payoff). */
  onResume?(): void;
  /** Each frame: where a speech bubble above Zoë's head should point, in canvas CSS pixels. */
  onAnchor?(x: number, y: number, show: boolean): void;
  /** She's being petted: float a heart from this point (canvas CSS pixels). */
  onPet?(x: number, y: number): void;
  /** She brought the résumé back after you threw it: level 1, 2, 3, then 4 (she's had enough). */
  onSpice?(level: number): void;
  /** Asleep: float a "z" from this point (canvas CSS pixels). */
  onSnore?(x: number, y: number): void;
  /** Her nose hits the screen in the finale. */
  onBoop?(): void;
  /** She ran right up to the camera with the résumé: time to open it. */
  onFourthWall?(): void;
}
export interface FetchGame {
  /** Throw a random object from the tray (the keyboard and button path); `resume` throws the résumé. */
  throwOne(resume?: boolean): void;
  /** Dev aid: where the résumé is and what Zoë is doing. */
  debug(): unknown;
  dispose(): void;
}

const DOG = 1.3; // Zoë's scale in the yard
const PAYOFF = 3; // the fetch that brings the résumé
const GRAVITY = 14;
const RUN = 5.2; // her top speed, a gallop
const TROT = 1.9; // walking home
// Seconds with nothing happening before she lies down for a nap (KEV-441). Dev: ?nap=5.
const NAP = import.meta.env.DEV && new URLSearchParams(location.search).has('nap') ? Number(new URLSearchParams(location.search).get('nap')) || 5 : 60;
const SETTLE = 1.8; // lying down
const STRETCH = 2.4; // getting up: front stretch, then back legs

type V3 = THREE.Vector3;
const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const smooth = (t: number) => t * t * (3 - 2 * t);
const yawOf = (dx: number, dz: number) => Math.atan2(-dz, dx); // rotation.y that points +x along (dx, dz)
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

/** The résumé: a sheet of paper with a coral heading and grey lines. Lies flat in x/z. */
function resumeKind(t: number): Kind {
  const b = builder(t);
  b.box(0.3, 0.008, 0.4, 0, 0, 0, 0xf4f3ef);
  b.box(0.16, 0.003, 0.03, -0.05, 0.0055, -0.15, 0xf26b5b, false);
  for (let i = 0; i < 9; i++) {
    const w = i % 3 === 0 ? 0.13 : 0.22;
    b.box(w, 0.003, 0.012, -0.11 + w / 2, 0.0055, -0.09 + i * 0.03, 0x8a8998, false);
  }
  return { name: 'résumé', parts: b.parts, colliders: b.colliders, variants: {} };
}

/** One kind as two meshes (flat vertex colours, ink shell), centred, scaled to `size` long. */
export function objectMesh(make: (t: number) => Kind, size: number, fill: THREE.Material, ink: THREE.Material) {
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
  group.add(body, new THREE.Mesh(geos(true), ink));
  return { group, body, half: dims.multiplyScalar(sc / 2) };
}

export async function startFetch(o: FetchOptions): Promise<FetchGame> {
  const { canvas, mobile, reducedMotion: still } = o;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(mobile ? 1.75 : 2, devicePixelRatio));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;

  const bg = new THREE.Color(getComputedStyle(document.body).backgroundColor || '#0e0e11');
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(bg, 9, 20);
  scene.add(new THREE.AmbientLight(0xffffff, 1.25));
  const sun = new THREE.DirectionalLight(0xffffff, 2.6);
  sun.position.set(-4, 7, 6);
  scene.add(sun);

  const ramp = toonRamp();
  const fill = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp, vertexColors: true });
  fill.toneMapped = false;
  const ink = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
  ink.toneMapped = false;

  // The yard: a lighter disc that fades into the page, and soft blob shadows.
  const groundMat = new THREE.MeshToonMaterial({ color: 0x2a2f3a, gradientMap: ramp });
  groundMat.toneMapped = false;
  const ground = new THREE.Mesh(new THREE.CircleGeometry(80, 96), groundMat);
  ground.rotation.x = -Math.PI / 2;
  scene.add(ground);
  // Tufts of grass (KEV-441): one instanced clump of five blades, scattered with a fixed seed,
  // kept off the tray strip. Decoration only, no colliders.
  const grassMat = new THREE.MeshToonMaterial({ color: 0x48614a, gradientMap: ramp });
  grassMat.toneMapped = false;
  (() => {
    const blades: THREE.BufferGeometry[] = [];
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2 + 0.4;
      const h = 0.07 + 0.035 * ((i * 7) % 3);
      const g = new THREE.ConeGeometry(0.012, h, 3).translate(0, h / 2, 0);
      g.rotateZ((i % 2 ? 1 : -1) * 0.35).rotateY(a).translate(Math.cos(a) * 0.012, 0, Math.sin(a) * 0.012);
      blades.push(g.index ? g.toNonIndexed() : g);
    }
    const pos: number[] = [];
    for (const b of blades) pos.push(...(b.attributes.position.array as Float32Array));
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.computeVertexNormals();
    for (const b of blades) b.dispose();
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
    const N = 70, m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = v3();
    const mesh = new THREE.InstancedMesh(geo, grassMat, N);
    for (let i = 0; i < N; i++) {
      let x = 0, z = 0;
      do {
        x = (rnd() - 0.5) * 13;
        z = 2.6 - rnd() * 11;
      } while (z > 1.9); // not on the tray strip
      q.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, rnd() * Math.PI * 2);
      s.setScalar(1.1 + rnd() * 0.6);
      mesh.setMatrixAt(i, m.compose(v3(x, 0, z), q, s));
    }
    mesh.frustumCulled = false;
    scene.add(mesh);
  })();
  const blobMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.28, depthWrite: false, fog: false });
  const blobGeo = new THREE.CircleGeometry(0.5, 32);
  const blob = (sx: number, sz: number) => {
    const m = new THREE.Mesh(blobGeo, blobMat);
    m.rotation.x = -Math.PI / 2;
    m.position.y = 0.004;
    m.scale.set(sx, sz, 1);
    scene.add(m);
    return m;
  };

  // ---- camera and layout
  const camera = new THREE.PerspectiveCamera(mobile ? 52 : 38, 1, 0.1, 60);
  const lay = {
    trayZ: mobile ? 2.9 : 2.7,
    spacing: mobile ? 0.5 : 0.85,
    size: mobile ? 0.36 : 0.42,
    home: mobile ? v3(0.55, 0, 1.75) : v3(1.9, 0, 1.6),
  };
  const lookAt = v3(0, 0.1, mobile ? 0.2 : 0.4);
  const camDir = v3(0, mobile ? 0.6 : 0.5, 1).normalize(); // from the yard toward the camera
  // Points that must stay in view: both ends of the tray, and Zoë at home.
  const mustSee = [
    v3(-2 * lay.spacing - lay.size, 0, lay.trayZ + lay.size), v3(2 * lay.spacing + lay.size, 0, lay.trayZ + lay.size),
    lay.home.clone().add(v3(0.9, 1.1, 0)), lay.home.clone().add(v3(-0.9, 0, 0.4)),
    v3(0, 0, lay.trayZ + 0.45 + lay.size), // the VR headset once she's nudged it forward
  ];

  // ---- Zoë
  // Keep V1 as the default until the V2 comparison is approved. Use ?rig=v2
  // to exercise the replacement in the actual fetch game without affecting visitors.
  const rigVersion = new URLSearchParams(location.search).get('rig') === 'v2' ? 'v2' : 'v1';
  const rig = createZoeRig(fill, ink, 0.012, false, rigVersion);
  rig.root.scale.setScalar(DOG);
  rig.root.rotation.order = 'YZX'; // turn, then pitch the nose up (the finale close-up)
  scene.add(rig.root);
  const dogBlob = blob(1.15 * DOG, 0.5 * DOG);
  // Her closed eyes are baked into the model, so napping she's a second rig (KEV-441), built the
  // first time she lies down and posed in step with the first. Only its skin shows; anything she
  // carries or wears stays on the first rig's bones.
  let sleepRig: ReturnType<typeof createZoeRig> | null = null;
  let eyesShut = false;
  const skins = (r: typeof rig) => r.root.children.filter((c) => (c as THREE.SkinnedMesh).isSkinnedMesh);
  function makeSleepRig() {
    const r = createZoeRig(fill, ink, 0.012, true, rigVersion);
    r.root.scale.setScalar(DOG);
    r.root.rotation.order = 'YZX';
    r.root.visible = false;
    scene.add(r.root);
    return r;
  }
  function shut(on: boolean) {
    eyesShut = on && !!sleepRig;
    for (const m of skins(rig)) m.visible = !eyesShut;
    if (sleepRig) sleepRig.root.visible = eyesShut;
  }
  const zo = {
    pos: lay.home.clone(),
    heading: 0,
    speed: 0,
    turn: 0,
    state: 'home' as 'home' | 'goOut' | 'waitOut' | 'pet' | 'chase' | 'grab' | 'return' | 'drop' | 'zoomies' | 'goHome' | 'charge' | 'runOff' | 'offstage' | 'admire' | 'settle' | 'sleep' | 'stretch' | 'wear',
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
    nudged: false, // pushed the VR headset aside to make room for the résumé
    laps: 2, // zoomies length, in laps
    offTo: v3(), // where she runs off screen to fetch the résumé
    charged: false,
    look: 0, // head turn set by an action (the nose flick)
    dipNow: 0, // head-down set by an action
    handing: false, // the résumé hand-over: its own head moves
    finale: false, // the fourth résumé throw
    pitch: 0, // nose up, for the close-up
    booped: false,
    quiet: 0, // seconds since the visitor last did anything
    napFrom: 'home' as 'home' | 'waitOut',
    sleep: 0, // 0 awake .. 1 curled up
    stretch: 0,
    chaseAfter: false, // thrown while she was still stretching
    snores: 0,
  };
  const JUMP = 0.42;
  // An invisible box around her body: tap or stroke it to pet her.
  const petBox = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.8, 0.34), new THREE.MeshBasicMaterial({ visible: false }));
  petBox.position.set(0.12, 0.45, 0);
  rig.root.add(petBox);
  const faceVisitor = () => yawOf(-lay.home.x * 0.6, camera.position.z - lay.home.z);
  zo.heading = faceVisitor();

  // ---- physics: the ground and a fence just outside the view
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  world.timestep = 1 / 60;
  const fence = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  let fenceColliders: RAPIER.Collider[] = [];
  const yard = { halfW: 4, back: -10 };
  function buildFence() {
    for (const c of fenceColliders) world.removeCollider(c, false);
    const add = (hx: number, hy: number, hz: number, x: number, y: number, z: number) =>
      world.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setTranslation(x, y, z).setFriction(0.9).setRestitution(0.2), fence);
    const W = yard.halfW;
    fenceColliders = [
      add(40, 1, 40, 0, -1, 0),
      add(1, 20, 40, -W - 1, 0, 0),
      add(1, 20, 40, W + 1, 0, 0),
      add(40, 20, 1, 0, 0, yard.back - 1),
      add(40, 20, 1, 0, 0, lay.trayZ + 0.6),
    ];
  }

  // ---- the tray
  interface Item {
    mesh: THREE.Group;
    body: THREE.Mesh;
    half: V3;
    slot: V3;
    rb: RAPIER.RigidBody | null;
    blob: THREE.Mesh;
    mode: 'tray' | 'drag' | 'flying' | 'carried' | 'settling' | 'shoved' | 'worn';
    spin: number;
    /** Lies where it landed (shoved off the tray): don't turn it upright to show off. */
    noSpin?: boolean;
    rest?: number;
  }
  const kinds = [dslr, gpu, vrHeadset, piBoard, bunny];
  const items: Item[] = kinds.map((k, i) => {
    const { group, body, half } = objectMesh(k, lay.size, fill, ink);
    const slot = v3((i - 2) * lay.spacing, half.y + 0.02, lay.trayZ);
    group.position.copy(slot);
    scene.add(group);
    return { mesh: group, body, half, slot, rb: null, blob: blob(lay.size * 1.2, lay.size), mode: 'tray', spin: i * 1.3 };
  });
  const paper = objectMesh(resumeKind, 0.42, fill, ink);
  paper.group.visible = false;
  scene.add(paper.group);
  let fetches = 0;
  let spice = 0; // times she's brought the résumé back after you threw it
  let paperItem: Item | null = null; // the résumé, once it's in the tray
  const middle = items[2].slot.clone(); // the VR headset's spot, where the résumé goes
  let thrown: Item | null = null;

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
      camera.lookAt(lookAt);
      camera.updateMatrixWorld();
      if (mustSee.every((p) => { const q = p.clone().project(camera); return Math.abs(q.x) < 0.9 && q.y > -0.85; })) break;
    }
    // Then slide the picture down so the tray sits near the bottom edge, with more yard above.
    const low = Math.min(...mustSee.map((p) => p.clone().project(camera).y));
    camera.setViewOffset(w, h, 0, -Math.max(0, low + 0.82) * h / 2, w, h);
    const fog = scene.fog as THREE.Fog;
    fog.near = camera.position.distanceTo(lookAt) + 3;
    fog.far = fog.near + 12;
    // The fence sits at the edge of the view a few metres out.
    const depth = camera.position.z + 3;
    const halfW = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * camera.aspect * depth;
    yard.halfW = Math.min(6, halfW * 0.85);
    buildFence();
  }
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  resize();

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
  let petting: number | null = null; // pointer id stroking her
  let lastState: 'ready' | 'busy' | null = null;
  const report = () => {
    const s = ready() ? 'ready' : 'busy';
    if (s !== lastState) o.onState?.((lastState = s));
  };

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
    const rb = world.createRigidBody(
      RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(pos.x, pos.y, pos.z)
        .setRotation(item.mesh.quaternion)
        .setLinvel(Math.max(-3.5, Math.min(3.5, side * 2.2)), lift, -forward)
        .setAngvel({ x: -6 - Math.random() * 6, y: (Math.random() - 0.5) * 6, z: (Math.random() - 0.5) * 6 })
        .setLinearDamping(0.1)
        .setAngularDamping(0.6)
        .setCcdEnabled(true),
    );
    world.createCollider(RAPIER.ColliderDesc.cuboid(item.half.x, item.half.y, item.half.z).setFriction(0.8).setRestitution(0.25).setDensity(1), rb);
    item.rb = rb;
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
    const side = (Math.random() - 0.5) * Math.min(2, yard.halfW);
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
    shut(false);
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
  function settleToSlot(item: Item, dur = 0.3) {
    item.mode = 'settling';
    tween(item.mesh, item.slot.clone(), new THREE.Quaternion(), dur, () => (item.mode = 'tray'));
  }

  /** The résumé hangs from her mouth facing you, heading up, like a sign. */
  function hangSign() {
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(v3(0, 0, -1), v3(1, 0, 0), v3(0, -1, 0)));
    // Top edge between her jaws: the sheet is 0.4 long at 0.8 scale, so its centre sits 0.15 lower.
    tween(paper.group, v3(0.03, -0.15 / DOG, 0), q, 0.01);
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
    const rb = world.createRigidBody(
      RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(p.x, Math.max(p.y, item.half.y + 0.05), p.z)
        .setRotation(item.mesh.quaternion)
        .setLinvel(-5.5, 2.2, -1.2)
        .setAngvel({ x: -3, y: 8, z: 9 })
        .setAngularDamping(0.5)
        .setCcdEnabled(true),
    );
    world.createCollider(RAPIER.ColliderDesc.cuboid(item.half.x, item.half.y, item.half.z).setFriction(0.8).setRestitution(0.3).setDensity(1), rb);
    item.rb = rb;
    item.mode = 'shoved';
    item.rest = 0;
  }

  // ---- Zoë's brain
  const mouthWorld = () => rig.mouth.getWorldPosition(v3());
  function steer(dt: number, target: V3, top: number, arrive = 0.25) {
    const dx = target.x - zo.pos.x, dz = target.z - zo.pos.z;
    const dist = Math.hypot(dx, dz);
    const want = yawOf(dx, dz);
    const diff = wrap(want - zo.heading);
    const maxTurn = (zo.speed > 3 ? 3.2 : 5) * dt;
    const turn = Math.max(-maxTurn, Math.min(maxTurn, diff));
    zo.heading = wrap(zo.heading + turn);
    zo.turn = turn / dt;
    // Slow for sharp turns and on arrival.
    const goal = Math.min(top, Math.max(0.6, (dist - arrive) * 3)) * (Math.abs(diff) > 1.4 ? 0.35 : 1);
    zo.speed += (goal - zo.speed) * (1 - Math.exp(-dt * 3.5));
    zo.pos.x += Math.cos(zo.heading) * zo.speed * dt;
    zo.pos.z -= Math.sin(zo.heading) * zo.speed * dt;
    return dist;
  }
  // The VR headset's spot on her face (placeHeadset), and where it flew from.
  const worn = new THREE.Object3D();
  placeHeadset(worn, lay.size);
  const wearFrom = { p: v3(), q: new THREE.Quaternion(), s: 1 };
  function carry(thing: THREE.Object3D) {
    rig.mouth.attach(thing);
    // Held across the jaws: long side sideways.
    tween(thing, v3(0.02, -0.02, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, Math.PI / 2, 0)), still ? 0.01 : 0.18);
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
      sleepRig ??= makeSleepRig();
    }
    zo.stretch = 0;
    switch (zo.state) {
      case 'settle': {
        // Circle down onto her belly; her eyes close once she's down.
        zo.speed *= Math.exp(-dt * 8);
        // She always lies down facing you.
        const want = yawOf(camera.position.x - zo.pos.x, camera.position.z - zo.pos.z);
        zo.heading = still ? want : wrap(zo.heading + wrap(want - zo.heading) * (1 - Math.exp(-dt * 5)));
        zo.sleep = still ? 1 : Math.min(1, zo.t / SETTLE);
        if (zo.t > (still ? 0 : SETTLE * 0.8)) shut(true);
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
        zo.sleep = Math.max(0, 1 - t / 0.6);
        zo.bow = t > 0.5 && t < 1.4 ? 1 : 0;
        zo.stretch = t > 1.4 && t < 2.1 ? 1 : 0;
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
        if (!still) zo.heading = wrap(zo.heading + wrap(want - zo.heading) * (1 - Math.exp(-dt * 3)));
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
        zo.heading = wrap(zo.heading + wrap(want - zo.heading) * (1 - Math.exp(-dt * 3)));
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
        if (!still) zo.heading = wrap(zo.heading + wrap(want - zo.heading) * (1 - Math.exp(-dt * 2)));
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
        const p = it.rb.translation();
        const v = it.rb.linvel();
        // While it's in the air, run to where it will come down; then to where it is.
        const target = v3(p.x, 0, p.z);
        const h = p.y - it.half.y;
        if (h > 0.08) {
          const t = (v.y + Math.sqrt(Math.max(0, v.y * v.y + 2 * GRAVITY * h))) / GRAVITY;
          target.set(p.x + v.x * t, 0, p.z + v.z * t);
        }
        const dist = steer(dt, target, RUN, 0.45 * DOG);
        const m = mouthWorld();
        // Close enough to her mouth on the way down: she jumps and catches it.
        if (!still && p.y > 0.3 && v.y < 1 && m.distanceTo(v3(p.x, p.y, p.z)) < 0.45) {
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
        if (zo.t > (still ? 0.35 : 0.22) && it && !zo.carrying && !(it.mode === 'carried' && it.mesh.parent === rig.mouth)) {
          if (it.rb) {
            world.removeRigidBody(it.rb);
            it.rb = null;
          }
          if (fetches + 1 === PAYOFF && still) {
            // Reduced motion: no running off, she simply has the résumé instead.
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
            carry(it.mesh);
            zo.carrying = it;
            if (it === paperItem) spice++;
          }
        }
        if (zo.t > (still ? 1.3 : 0.45)) {
          // The résumé, thrown back at her: each time she's a little less patient about it.
          const resume = !!paperItem && zo.carrying === paperItem;
          // Third fetch: she has an idea, and runs off screen with it.
          const payoff = !still && fetches + 1 === PAYOFF && !paperItem;
          // Fourth résumé throw: the finale. She runs off with it, then pops up in your face.
          zo.finale = resume && spice >= 4;
          if (payoff || (zo.finale && !still)) {
            const side = zo.pos.x >= 0 ? 1 : -1;
            zo.offTo.set(side * (yard.halfW + 4), 0, -2.5);
          }
          zo.laps = 2;
          // The VR headset, once the résumé is down: she puts it on (KEV-441).
          const wear = zo.carrying === items[2] && !!paperItem;
          zo.state = wear ? 'wear' : payoff || (zo.finale && !still) ? 'runOff' : zo.finale ? 'charge' : still ? 'drop' : resume && spice === 3 ? 'zoomies' : 'return';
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
          // ...where she swaps it for the résumé. The object drops back into the tray.
          const it = zo.carrying!;
          zo.carrying = null;
          scene.attach(it.mesh);
          it.mesh.position.copy(it.slot).setY(it.slot.y + 1.5);
          it.mesh.quaternion.identity();
          settleToSlot(it, 0.5);
          paper.group.visible = true;
          rig.mouth.add(paper.group);
          paper.group.position.set(0.02, -0.02, 0);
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
        // Back behind the résumé, then a big play bow at it.
        const spot = v3(middle.x, 0, lay.trayZ - 0.85);
        const dist = zo.bow > 0 ? 0 : steer(dt, spot, TROT * 1.4, 0.02);
        if (dist < 0.1 || zo.bow > 0) {
          zo.speed *= Math.exp(-dt * 8);
          const want = faceVisitor();
          zo.heading = wrap(zo.heading + wrap(want - zo.heading) * (1 - Math.exp(-dt * 6)));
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
      case 'return': {
        // First delivery: stand behind the middle of the tray to make room there.
        const delivering = paper.group.parent === rig.mouth && !paperItem;
        const target = delivering ? v3(middle.x, 0, lay.trayZ - 0.8) : v3(zo.carrying!.slot.x * 0.6 + 0.25, 0, lay.trayZ - 0.75);
        const dist = steer(dt, target, RUN * 0.85, 0.05);
        if (dist < 0.12) {
          zo.state = 'drop';
          zo.t = 0;
        }
        break;
      }
      case 'drop': {
        zo.speed *= Math.exp(-dt * 10);
        // Turn to the visitor to hand it over.
        if (!still) {
          const want = faceVisitor();
          zo.heading = wrap(zo.heading + wrap(want - zo.heading) * (1 - Math.exp(-dt * 6)));
        }
        const delivering = paper.group.parent === rig.mouth && !paperItem;
        if (delivering) {
          // Lunge at the VR headset and flick it away with her nose, then lay the résumé down
          // in its place. Her right is world -x while she faces you, so she swings to her right.
          zo.handing = true;
          if (!still) {
            const t = zo.t;
            const fwd = v3(Math.cos(zo.heading), 0, -Math.sin(zo.heading));
            if (t > 0.25 && t < 0.42) zo.pos.addScaledVector(fwd, dt * 2.2); // lunge in
            else if (t > 0.6 && t < 0.8) zo.pos.addScaledVector(fwd, -dt * 1.8); // step back
            zo.look = t < 0.25 ? 0 : t < 0.4 ? 0.45 : t < 0.6 ? -0.7 : -0.7 * Math.max(0, 1 - (t - 0.6) / 0.3);
            zo.dipNow = (t > 0.25 && t < 0.65 ? 0.55 : 0) || (t > 0.85 ? 1 : 0); // nose down, then set it down
          }
          if (zo.t > (still ? 0 : 0.42) && !zo.nudged) {
            zo.nudged = true; // contact
            shove(items[2]);
          }
          if (zo.t > (still ? 0.01 : 1.0)) {
            zo.look = 0;
            const spot = middle.clone().setY(paper.half.y + 0.003);
            setDown(paper.group, spot, new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0.12, 0)), () => {
              paperItem = { mesh: paper.group, body: paper.body, half: paper.half, slot: spot.clone(), rb: null, blob: blob(0.5, 0.4), mode: 'tray', spin: 0 };
              items.push(paperItem);
              if (still) o.onResume?.(); // otherwise she announces it with a play bow (admire)
            });
            fetches++;
            thrown = null;
          }
        } else if (zo.t > (still ? 0.01 : 0.3) && zo.carrying) {
          const item = zo.carrying;
          zo.carrying = null;
          item.mode = 'settling';
          setDown(item.mesh, item.slot.clone(), new THREE.Quaternion(), () => (item.mode = 'tray'));
          if (item === paperItem) o.onSpice?.(spice);
          fetches++;
          thrown = null;
        }
        if (zo.t > (still ? 0.3 : fetches === PAYOFF ? 1.35 : 0.6) && !zo.carrying && paper.group.parent !== rig.mouth) {
          zo.laps = 1;
          zo.handing = false;
          zo.dipNow = 0;
          zo.state = fetches === PAYOFF && !still ? 'zoomies' : still ? 'home' : 'goHome';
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
          zo.state = zo.carrying ? 'return' : fetches === PAYOFF ? 'admire' : 'goHome';
          zo.bow = 0;
          zo.t = 0;
        }
        break;
      }
      case 'charge': {
        // The finale: her head rises into the picture from the bottom, résumé in mouth, filling
        // the screen; she lunges and boops the glass; then the résumé page opens.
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
          wearFrom.s = h.mesh.scale.x;
          for (let i = tweens.length - 1; i >= 0; i--) if (tweens[i].obj === h.mesh) tweens.splice(i, 1);
        }
        if (h.mode === 'worn') {
          const k = smooth(Math.min(1, (t - 0.3) / 0.45));
          h.mesh.position.lerpVectors(wearFrom.p, worn.position, k).y += Math.sin(Math.PI * k) * 0.25;
          h.mesh.quaternion.copy(wearFrom.q).slerp(worn.quaternion, k);
          h.mesh.scale.setScalar(wearFrom.s + (worn.scale.x - wearFrom.s) * k);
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
  }

  /** Places her so her face fills the picture, looking straight into the camera. */
  function closeUp(rise: number, lunge: number) {
    const C = camera.position;
    const aim = v3(0, -0.2, 0.5).unproject(camera).sub(C).normalize(); // just below the middle
    // Her mouth this far away fits her head above and the résumé hanging below.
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
  let lastHeading = zo.heading;
  function frame(now?: number) {
    raf = requestAnimationFrame(frame);
    timer.update(now);
    const dt = Math.min(0.05, timer.getDelta());
    if (!still) world.step();
    think(dt);
    report();

    // Thrown object follows its body; tray objects turn slowly to show themselves off.
    for (const it of items) {
      if (it.rb) {
        const p = it.rb.translation(), q = it.rb.rotation();
        it.mesh.position.set(p.x, p.y, p.z);
        it.mesh.quaternion.set(q.x, q.y, q.z, q.w);
        if (it.mode === 'shoved') {
          // Once it has come to rest, it stays there: its new spot.
          const v = it.rb.linvel();
          it.rest = Math.hypot(v.x, v.y, v.z) < 0.05 ? (it.rest ?? 0) + dt : 0;
          if (it.rest > 0.4) {
            world.removeRigidBody(it.rb);
            it.rb = null;
            it.slot = it.mesh.position.clone();
            it.mode = 'tray';
            it.noSpin = true;
          }
        }
      } else if (it.mode === 'tray' && !still && !it.noSpin) {
        it.spin += dt * 0.5;
        it.mesh.quaternion.setFromAxisAngle(THREE.Object3D.DEFAULT_UP, Math.sin(it.spin) * 0.5);
      }
      const wp = it.mesh.getWorldPosition(v3());
      it.blob.visible = it.mesh.visible && it.mode !== 'carried' && it.mode !== 'worn';
      it.blob.position.set(wp.x, 0.004, wp.z);
      const s = Math.max(0.3, 1 - wp.y * 0.25);
      it.blob.scale.set(lay.size * 1.2 * s, lay.size * s, 1);
    }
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
    const dipping = !zo.caught && (zo.state === 'grab' || (zo.state === 'drop' && zo.t < 0.45));
    // Waiting for a throw, her head follows you (or what you're holding); otherwise straight ahead.
    let look = zo.look;
    if (zo.state === 'home' || zo.state === 'waitOut' || zo.state === 'pet') {
      const d = drag ? drag.item.mesh.position : camera.position;
      look = wrap(yawOf(d.x - zo.pos.x, d.z - zo.pos.z) - zo.heading);
    }
    const wag =
      zo.state === 'pet' || zo.state === 'zoomies' ? 1
      : zo.state === 'waitOut' ? (drag ? 0.7 : 0.25) // slow, hopeful wag
      : zo.state === 'home' ? (spice >= 2 ? 0.12 : drag ? 1 : 0.6) // after a couple of résumé throws, she's not amused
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
      carry: !!zo.carrying || paper.group.parent === rig.mouth,
      look,
      lean: Math.max(-0.3, Math.min(0.3, -zo.turn * zo.speed * 0.03)),
      dip: still ? 0 : Math.max(dipping && !zo.handing ? 1 : 0, zo.dipNow),
      pet: zo.state === 'pet' ? 1 : 0,
      still,
    };
    rig.animate(dt, motion);
    if (sleepRig?.root.visible) {
      sleepRig.root.position.copy(rig.root.position);
      sleepRig.root.rotation.copy(rig.root.rotation);
      sleepRig.animate(dt, motion);
    }
    dogBlob.visible = zo.state !== 'charge';
    dogBlob.position.set(zo.pos.x, 0.004, zo.pos.z);
    dogBlob.rotation.z = zo.heading;
    if (o.onAnchor) {
      // The bubble only shows while she's with you, not while she's running about.
      const a = anchor();
      const calm = ['home', 'waitOut', 'pet', 'drop', 'charge', 'admire', 'goHome', 'settle', 'sleep', 'stretch'].includes(zo.state);
      o.onAnchor(a.x, a.y, calm);
    }
    renderer.render(scene, camera);
  }
  frame();

  return {
    throwOne,
    debug: () => ({ paper: paper.group.position.toArray(), onGround: paper.group.parent === scene, visible: paper.group.visible, scale: paper.group.scale.toArray(), state: zo.state, fetches, speed: zo.speed, quiet: zo.quiet, headset: items[2].mode,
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
      sleepRig?.dispose();
      world.free();
      scene.traverse((m) => {
        if (m instanceof THREE.Mesh && m.geometry !== blobGeo) m.geometry.dispose();
      });
      blobGeo.dispose();
      for (const m of [fill, ink, groundMat, blobMat, grassMat]) m.dispose();
      ramp.dispose();
      renderer.dispose();
    },
  };
}
