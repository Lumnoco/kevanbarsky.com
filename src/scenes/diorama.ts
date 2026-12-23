// Chapter dioramas (KEV-416): a desk of cel-shaded objects in a fixed layout. Shared by the
// Technology development kanban hub (hub.ts) and the Film production flat-lay (film.ts).
//
// Motion: everything rains onto the desk and bounces about (Rapier), then each piece hops into
// place with two springy bounces. Click/tap knocks pieces loose; after a short pause the scene
// cleans itself up, putting pieces back one after another.
//
// Light for phones: two draw calls per piece, and no frames once everything is in place or
// while the panel is off screen.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { breathe, loadModels, type ModelDef } from './models';
import { INK, builder, initRapier, toonRamp, type Kind } from './pile';

export const T_WORLD = 0.016; // ink thickness in world units, matched by eye to the hero pile
const GRAVITY = 22;
const STEP = 1 / 60;

const HOP = 0.5; // seconds in the air on the hop home
const LAND = 0.5; // seconds of springy bounce after landing
/** Height above the slot after landing: a bounce, then a smaller one. */
const landBounce = (s: number) => (s < 0.58 ? 0.2 * Math.sin((Math.PI * s) / 0.58) : 0.07 * Math.sin((Math.PI * (s - 0.58)) / 0.42));
const smooth = (u: number) => u * u * (3 - 2 * u);

type Mode = 'wait' | 'free' | 'tidy' | 'home';
interface Obj {
  group: THREE.Group;
  body: RAPIER.RigidBody;
  home: THREE.Vector3;
  homeQ: THREE.Quaternion;
  mode: Mode;
  startAt: number;
  from: THREE.Vector3;
  fromQ: THREE.Quaternion;
  t0: number;
  dur: number;
}

/** One kind of object merged into a single fill mesh (vertex colours) and a single ink mesh. */
export function bake(kind: Kind, choose: Record<string, number>, fill: THREE.Material, ink: THREE.Material) {
  const fills: THREE.BufferGeometry[] = [];
  const shells: THREE.BufferGeometry[] = [];
  const c = new THREE.Color();
  for (const p of kind.parts) {
    const g = p.geo.clone().applyMatrix4(p.matrix);
    c.setHex(typeof p.color === 'number' ? p.color : choose[p.color] ?? kind.variants[p.color]?.[0] ?? 0xffffff);
    const n = g.attributes.position.count;
    const col = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) col.set([c.r, c.g, c.b], i * 3);
    g.setAttribute('color', new THREE.BufferAttribute(col, 3));
    fills.push(g);
    if (p.shell) shells.push(p.shell.clone().applyMatrix4(p.matrix));
  }
  const group = new THREE.Group();
  group.add(new THREE.Mesh(mergeGeometries(fills), fill));
  if (shells.length) group.add(new THREE.Mesh(mergeGeometries(shells), ink));
  fills.forEach((g) => g.dispose());
  shells.forEach((g) => g.dispose());
  return group;
}

/** Lowest point of an object, from its colliders (local units). */
function bottomOf(kind: Pick<Kind, 'colliders'>) {
  let lo = Infinity;
  for (const c of kind.colliders) {
    const ext = c.kind === 'box' ? c.half[1] : c.axis === 'y' ? c.halfH : c.r;
    lo = Math.min(lo, c.pos[1] - ext);
  }
  return lo;
}

export interface BuildCtx {
  scene: THREE.Scene;
  /** A fixed (non-physics) piece of scenery, e.g. the board itself. */
  bakeStatic(kind: Kind, choose?: Record<string, number>): THREE.Group;
  /** A fixed piece of scenery made in Blender, with its underside on the desk. */
  addScenery(model: ModelDef, scale: number, x: number, z: number): void;
  /** A fixed physics box (world units, centre p). */
  solid(hx: number, hy: number, hz: number, p: THREE.Vector3): void;
  /** A piece whose home is world (x, baseY, z), resting on its lowest point, turned by yaw. */
  add(make: (t: number) => Kind, scale: number, x: number, z: number, choose?: Record<string, number>, baseY?: number, yaw?: number): void;
  /** The same, for a Blender-made model listed in the def's `models` (KEV-553). */
  addModel(model: ModelDef, scale: number, x: number, z: number, baseY?: number, yaw?: number): void;
}

export interface DioramaDef {
  /** Dev-only handle name: window.__<name>. */
  name: string;
  /** Desk area inside the invisible walls (world units). */
  /** The physics floor. `color` draws a visible desk under everything; leave it out (KEV-546,
   *  the /projects cards) for a transparent canvas, so the card colour behind shows through. */
  desk: { halfW: number; z0: number; z1: number; color?: number };
  /** The camera keeps all of these in view. */
  frame: THREE.Vector3[];
  look: THREE.Vector3;
  /** Realistic models to load first (KEV-553). Any turns on reflections, soft shadows and real materials for the scenery. */
  models?: ModelDef[];
  build(ctx: BuildCtx): void;
}

export interface Diorama {
  /** The chapter is (or isn't) the active one. Becoming active replays the drop. */
  setActive(on: boolean): void;
  dispose(): void;
}

export async function startDiorama(canvas: HTMLCanvasElement, def: DioramaDef, opts: { reducedMotion?: boolean } = {}): Promise<Diorama> {
  await initRapier();
  const loaded = await loadModels(def.models ?? []);
  const real = loaded.length > 0;
  const reducedMotion = opts.reducedMotion || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches;
  const DESK = def.desk;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  // The realistic pieces have print and edges thinner than a pixel, which flash as they move. Drawing at exactly
  // twice the size and letting the browser shrink it removes about two thirds of that (KEV-553; 3x is worse,
  // since the browser then skips pixels). Slow computers fall back to the normal size, see frame().
  const ratio = Math.min(devicePixelRatio, mobile ? 1.5 : 2);
  let sharp = real;
  renderer.setPixelRatio(sharp ? ratio * 2 : ratio);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;

  const scene = new THREE.Scene();
  const ramp = toonRamp();
  const fill = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp, vertexColors: true });
  fill.toneMapped = false;
  const ink = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
  ink.toneMapped = false;
  const sun = new THREE.DirectionalLight(0xffffff, 2.6);
  sun.position.set(-4, 7, 6);
  scene.add(new THREE.AmbientLight(0xffffff, real ? 0.3 : 1.25), sun);
  let envMap: THREE.WebGLRenderTarget | null = null;
  const surface = real ? new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.75 }) : fill;
  if (real) {
    await breathe();
    const pmrem = new THREE.PMREMGenerator(renderer);
    const room = new RoomEnvironment();
    envMap = pmrem.fromScene(room, 0.03);
    room.dispose();
    pmrem.dispose();
    await breathe();
    scene.environment = envMap.texture;
    scene.environmentIntensity = 0.75;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    sun.castShadow = true;
    sun.shadow.mapSize.setScalar(mobile ? 1024 : 2048);
    sun.shadow.radius = 5;
    sun.shadow.normalBias = 0.02;
    Object.assign(sun.shadow.camera, { left: -4.5, right: 4.5, top: 4.5, bottom: -4.5, near: 0.5, far: 22 });
  }
  if (DESK.color !== undefined) {
    const b = builder(T_WORLD);
    // Bleeds well off the panel on every side, so taller panels (KEV-417: the chapters fill the
    // screen height) never see past its edges. Looks only; the physics walls below are unchanged.
    b.box(DESK.halfW * 2 + 24, 0.12, DESK.z1 - DESK.z0 + 24, 0, -0.06, (DESK.z0 + DESK.z1) / 2, DESK.color);
    scene.add(bake({ name: 'desk', ...b, variants: {} }, {}, fill, ink));
  }

  // ---- physics: the desk, and invisible walls round it
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  world.timestep = STEP;
  const ground = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  const solid = (hx: number, hy: number, hz: number, p: THREE.Vector3) => {
    world.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setTranslation(p.x, p.y, p.z).setFriction(0.7).setRestitution(0.6), ground);
  };
  const cz = (DESK.z0 + DESK.z1) / 2, hz = (DESK.z1 - DESK.z0) / 2;
  solid(DESK.halfW + 1, 0.5, hz + 1, new THREE.Vector3(0, -0.5, cz));
  // The walls go up after the pieces are placed (below), so they can hug what the camera shows.

  const xAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(0, 0, Math.PI / 2));
  const zAxis = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, 0));
  const objs: Obj[] = [];
  const rand = (a: number, b: number) => a + Math.random() * (b - a);
  const yawQ = (yaw: number) => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);

  function add(make: (t: number) => Kind, scale: number, x: number, z: number, choose: Record<string, number> = {}, baseY = 0, yaw = 0) {
    const kind = make(T_WORLD / scale);
    place(bake(kind, choose, fill, ink), kind, scale, x, z, baseY, yaw);
  }
  function addModel(model: ModelDef, scale: number, x: number, z: number, baseY = 0, yaw = 0) {
    // The loaded scene moves as a whole, inside a group that physics drives.
    const group = new THREE.Group();
    group.add(loaded[def.models!.indexOf(model)].clone());
    place(group, model, scale, x, z, baseY, yaw);
  }
  function place(group: THREE.Group, kind: Pick<Kind, 'colliders'>, scale: number, x: number, z: number, baseY: number, yaw: number) {
    group.scale.setScalar(scale);
    scene.add(group);
    const home = new THREE.Vector3(x, baseY - bottomOf(kind) * scale, z);
    const body = world.createRigidBody(
      RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(home.x, home.y, home.z).setAngularDamping(0.3).setCcdEnabled(true),
    );
    for (const c of kind.colliders) {
      const desc = c.kind === 'box'
        ? RAPIER.ColliderDesc.cuboid(c.half[0] * scale, c.half[1] * scale, c.half[2] * scale)
        : RAPIER.ColliderDesc.cylinder(c.halfH * scale, c.r * scale).setRotation(c.axis === 'x' ? xAxis : c.axis === 'z' ? zAxis : new THREE.Quaternion());
      world.createCollider(
        desc.setTranslation(c.pos[0] * scale, c.pos[1] * scale, c.pos[2] * scale).setFriction(0.6).setRestitution(0.6)
          .setRestitutionCombineRule(RAPIER.CoefficientCombineRule.Max),
        body,
      );
    }
    objs.push({
      group, body, home, homeQ: yawQ(yaw), mode: 'home', startAt: 0,
      from: new THREE.Vector3(), fromQ: new THREE.Quaternion(), t0: 0, dur: 0,
    });
  }
  def.build({
    scene,
    bakeStatic: (kind, choose = {}) => { const g = bake(kind, choose, surface, ink);
      if (real) { // no ink outline; catch the shadows
        const [body, outline] = g.children as THREE.Mesh[];
        body.receiveShadow = true;
        if (outline) { g.remove(outline); outline.geometry.dispose(); }
      }
      scene.add(g);
      return g;
    },
    solid,
    add,
    addModel,
    addScenery(model, scale, x, z) {
      const g = loaded[def.models!.indexOf(model)];
      g.scale.setScalar(scale);
      g.position.set(x, 0, z);
      g.traverse((m) => { m.castShadow = false; }); // flat on the desk: it only catches shadows
      scene.add(g);
    },
  });

  // KEV-535: invisible walls at the edge of what the camera frames (widened only where a piece's
  // home sits closer to it), so knocked pieces bounce off the card's edge instead of vanishing
  // past it. Pieces knocked higher than the frame meet a soft ceiling (in the step loop).
  const fx = def.frame.map((c) => c.x), fz = def.frame.map((c) => c.z);
  let x0 = Math.min(...fx), x1 = Math.max(...fx), z0 = Math.min(...fz), z1 = Math.max(...fz);
  for (const o of objs) {
    x0 = Math.min(x0, o.home.x - 0.3); x1 = Math.max(x1, o.home.x + 0.3);
    z0 = Math.min(z0, o.home.z - 0.3); z1 = Math.max(z1, o.home.z + 0.3);
  }
  const ceiling = Math.max(...def.frame.map((c) => c.y)) + 0.5;
  {
    const H = 4, wcx = (x0 + x1) / 2, wcz = (z0 + z1) / 2, whx = (x1 - x0) / 2, whz = (z1 - z0) / 2;
    solid(0.2, H, whz + 0.4, new THREE.Vector3(x0 - 0.2, H, wcz));
    solid(0.2, H, whz + 0.4, new THREE.Vector3(x1 + 0.2, H, wcz));
    solid(whx + 0.4, H, 0.2, new THREE.Vector3(wcx, H, z0 - 0.2));
    solid(whx + 0.4, H, 0.2, new THREE.Vector3(wcx, H, z1 + 0.2));
  }

  // ---- camera: a three-quarter view from the front, fitted to the panel
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  const look = def.look;
  const dir = new THREE.Vector3(0, Math.sin(0.9), Math.cos(0.9));
  const ndc = new THREE.Vector3();
  function fit() {
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    let lo = 2, hi = 60;
    camera.near = 0.1;
    camera.updateProjectionMatrix();
    for (let i = 0; i < 24; i++) {
      const d = (lo + hi) / 2;
      camera.position.copy(dir).multiplyScalar(d).add(look);
      camera.lookAt(look);
      camera.updateMatrixWorld();
      const out = def.frame.some((c) => { ndc.copy(c).project(camera); return Math.abs(ndc.x) > 0.96 || Math.abs(ndc.y) > 0.94; });
      if (out) lo = d; else hi = d;
    }
    camera.position.copy(dir).multiplyScalar(hi).add(look);
    camera.lookAt(look);
    if (real) { camera.near = hi * 0.1; camera.updateProjectionMatrix(); } // finer depth, so close layers don't fight
    request();
  }

  // ---- motion
  const KIN = RAPIER.RigidBodyType.KinematicPositionBased;
  const DYN = RAPIER.RigidBodyType.Dynamic;
  let clock = 0;
  /** 'drop' = the opening chaos, 'loose' = knocked about, 'tidy' = pieces going home. */
  let phase: 'drop' | 'loose' | 'tidy' | 'done' = 'done';
  let phaseAt = 0;
  let calm = 0;

  function show() {
    for (const o of objs) {
      const t = o.body.translation();
      const r = o.body.rotation();
      o.group.position.set(t.x, t.y, t.z);
      o.group.quaternion.set(r.x, r.y, r.z, r.w);
      o.group.visible = o.mode !== 'wait';
    }
  }
  function goFree(o: Obj) {
    o.body.setEnabled(true); // a waiting body is disabled; put it back in the sim before it falls
    o.body.setBodyType(DYN, true);
    o.mode = 'free';
  }
  function settleNow() {
    for (const o of objs) {
      o.body.setEnabled(true);
      o.body.setBodyType(KIN, false);
      o.body.setTranslation(o.home, false);
      o.body.setRotation(o.homeQ, false);
      o.mode = 'home';
    }
    phase = 'done';
    show();
  }
  function drop() {
    clock = 0;
    phase = 'drop';
    phaseAt = 0;
    calm = 0;
    const order = objs.map((_, i) => i).sort(() => Math.random() - 0.5);
    order.forEach((idx, n) => {
      const o = objs[idx];
      o.startAt = n * 0.06 + rand(0, 0.04);
      o.mode = 'wait';
      o.body.setEnabled(true); // a replay can start while pieces are still waiting (disabled)
      o.body.setBodyType(DYN, false);
      o.body.setTranslation({ x: rand(x0 + 0.6, x1 - 0.6), y: rand(4.5, 7), z: rand(z0 + 0.6, z1 - 0.6) }, false); // inside the walls
      o.body.setRotation(new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(0, 6.3), rand(0, 6.3), rand(0, 6.3))), false);
      o.body.setLinvel({ x: rand(-2.5, 2.5), y: -rand(1, 4), z: rand(-1.5, 1.5) }, false);
      o.body.setAngvel({ x: rand(-12, 12), y: rand(-12, 12), z: rand(-12, 12) }, false);
      o.body.setEnabled(false);
    });
    show();
  }
  /**
   * Each loose piece hops out of the heap, top first, and bounces into its slot. After the opening
   * drop they go in a quick ripple; after a poke, one at a time, like someone putting things away.
   */
  function tidy(gap: number) {
    phase = 'tidy';
    const loose = objs.filter((o) => o.mode === 'free').sort((a, b) => b.body.translation().y - a.body.translation().y);
    loose.forEach((o, n) => {
      const t = o.body.translation();
      const r = o.body.rotation();
      o.from.set(t.x, t.y, t.z);
      o.fromQ.set(r.x, r.y, r.z, r.w);
      o.body.setBodyType(KIN, true);
      o.mode = 'tidy';
      o.t0 = clock + n * gap;
      o.dur = HOP + Math.min(0.2, o.from.distanceTo(o.home) * 0.06);
    });
  }

  const tp = new THREE.Vector3();
  const tq = new THREE.Quaternion();
  function step() {
    clock += STEP;
    for (const o of objs) if (o.mode === 'wait' && clock >= o.startAt) goFree(o);
    for (const o of objs) {
      if (o.mode !== 'tidy') continue;
      const t = clock - o.t0;
      if (t <= 0) continue;
      if (t < o.dur) {
        const u = t / o.dur;
        tp.lerpVectors(o.from, o.home, smooth(u));
        tp.y = THREE.MathUtils.lerp(o.from.y, o.home.y, u) + 4 * 0.9 * u * (1 - u);
        tq.slerpQuaternions(o.fromQ, o.homeQ, smooth(Math.min(1, u * 1.25)));
      } else {
        const s = Math.min(1, (t - o.dur) / LAND);
        tp.copy(o.home);
        tp.y += landBounce(s);
        tq.copy(o.homeQ);
        if (s >= 1) o.mode = 'home';
      }
      o.body.setNextKinematicTranslation(tp);
      o.body.setNextKinematicRotation(tq);
    }
    world.step();
    for (const o of objs) {
      if (o.mode !== 'free') continue;
      const t = o.body.translation();
      // Soft ceiling: a piece still rising above the frame turns back down. Pieces falling in at
      // the start come from above and are moving down, so they pass through.
      if (t.y > ceiling) {
        const v = o.body.linvel();
        if (v.y > 0) o.body.setLinvel({ x: v.x, y: -v.y * 0.4, z: v.z }, true);
      }
      if (t.y < -3) {
        o.body.setTranslation({ x: rand(-DESK.halfW * 0.55, DESK.halfW * 0.55), y: 5, z: cz + rand(-1, 1) }, true);
        o.body.setLinvel({ x: 0, y: -2, z: 0 }, true);
      }
    }
    if (phase === 'drop' || phase === 'loose') {
      const all = objs.every((o) => o.mode !== 'wait');
      if (all && !phaseAt) phaseAt = clock;
      const still = objs.every((o) => {
        if (o.mode !== 'free') return o.mode !== 'wait';
        const v = o.body.linvel(), w = o.body.angvel();
        return v.x * v.x + v.y * v.y + v.z * v.z < 0.05 && w.x * w.x + w.y * w.y + w.z * w.z < 0.3;
      });
      calm = still ? calm + 1 : 0;
      const since = clock - phaseAt;
      if (phase === 'drop' && all && ((calm > 18 && since > 0.6) || since > 2.8)) tidy(0.07);
      // After a poke: let the mess sit still for a beat, then clean up one piece at a time.
      if (phase === 'loose' && ((calm > 40 && since > 1) || since > 2.4)) tidy(0.22);
    } else if (phase === 'tidy' && objs.every((o) => o.mode === 'home')) {
      for (const o of objs) { o.body.setTranslation(o.home, false); o.body.setRotation(o.homeQ, false); }
      phase = 'done';
    }
  }
  const awake = () => phase !== 'done';

  // ---- poking: knock everything near the tap loose
  const ray = new THREE.Raycaster();
  const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.05);
  const hit = new THREE.Vector3();
  const v2 = new THREE.Vector2();
  function poke(e: MouseEvent) {
    const r = canvas.getBoundingClientRect();
    v2.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(v2, camera);
    if (!ray.ray.intersectPlane(plane, hit)) return;
    const reach = 1.3;
    let any = false;
    for (const o of objs) {
      if (o.mode === 'wait') continue;
      const t = o.body.translation();
      const dx = t.x - hit.x, dz = t.z - hit.z;
      const d = Math.hypot(dx, dz);
      if (d > reach) continue;
      any = true;
      const f = 1 - d / reach;
      const n = Math.max(d, 0.001);
      goFree(o);
      o.body.setLinvel({ x: (dx / n) * (1 + 2.5 * f) + rand(-0.4, 0.4), y: 4 + 4 * f, z: (dz / n) * (1 + 2.5 * f) + rand(-0.4, 0.4) }, true);
      o.body.setAngvel({ x: rand(-10, 10), y: rand(-10, 10), z: rand(-10, 10) }, true);
    }
    if (!any) return;
    if (phase !== 'drop') { phase = 'loose'; phaseAt = clock; calm = 0; }
    request();
  }
  canvas.addEventListener('click', poke);

  // ---- drawing: only while active, on screen, and something is moving
  let active = false;
  let onScreen = false;
  let raf = 0;
  let last = 0;
  let acc = 0;
  let frames = 0, slow = 0; // for the fallback: moving frames in a row, and how many were late
  const live = () => active && onScreen && !document.hidden;
  function frame(now: number) {
    raf = 0;
    const gap = last ? now - last : 0;
    const dt = Math.min(0.05, last ? gap / 1000 : STEP);
    // Skip the first frames (shaders are still compiling), then judge 30 at a time: mostly under 45 a second = too slow.
    if (sharp && gap && ++frames > 10) {
      if (gap > 22) slow++;
      if (frames === 40) {
        if (slow > 15) { sharp = false; renderer.setPixelRatio(ratio); }
        frames = 10;
        slow = 0;
      }
    }
    last = now;
    if (awake()) {
      acc = Math.min(acc + dt, 3 * STEP);
      while (acc >= STEP) { step(); acc -= STEP; }
      show();
    }
    renderer.render(scene, camera);
    if (awake() && live()) raf = requestAnimationFrame(frame);
    else last = 0;
  }
  function request() {
    if (!raf && live()) raf = requestAnimationFrame(frame);
  }

  /** Gets the graphics work done before anything moves (KEV-553). Left alone, each piece is prepared the moment it first
   *  appears, in the middle of the drop, and phones freeze every time. So: compile the shaders in the background, then draw
   *  the pieces one per frame (the canvas is still hidden), which spreads out sending them to the graphics chip. */
  async function warmUp() {
    const soon = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));
    await Promise.race([renderer.compileAsync(scene, camera).catch(() => {}), soon(6000)]);
    for (const o of objs) o.group.visible = false;
    for (const o of objs) {
      await breathe();
      o.group.visible = true;
      renderer.render(scene, camera);
      o.group.visible = false;
    }
    await breathe();
    show();
  }

  const io = new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; request(); });
  io.observe(canvas);
  const onVis = () => request();
  document.addEventListener('visibilitychange', onVis);
  const ro = new ResizeObserver(() => fit());
  ro.observe(canvas);

  settleNow();
  fit();
  if (real) await warmUp();
  canvas.classList.add('ready');
  if (import.meta.env.DEV) {
    // Dev only: advance the animation by hand (a hidden browser pane gets no animation frames).
    (window as unknown as Record<string, unknown>)[`__${def.name}`] = {
      advance(sec: number) { for (let i = 0; i < sec * 60; i++) step(); show(); renderer.render(scene, camera); return { phase, clock: +clock.toFixed(2) }; },
      drop() { drop(); },
      poke(x: number, y: number) { poke({ clientX: x, clientY: y } as MouseEvent); },
      modes() { return objs.map((o) => o.mode[0]).join(''); },
      render() { show(); renderer.render(scene, camera); },
    };
  }

  return {
    setActive(on) {
      if (on === active) return;
      active = on;
      if (on) {
        if (reducedMotion) settleNow();
        else drop();
        last = 0;
        request();
      }
    },
    dispose() {
      cancelAnimationFrame(raf);
      io.disconnect();
      ro.disconnect();
      document.removeEventListener('visibilitychange', onVis);
      canvas.removeEventListener('click', poke);
      world.free();
      scene.traverse((m) => { if (m instanceof THREE.Mesh) { m.geometry.dispose(); if (m.material !== fill && m.material !== ink) (m.material as THREE.Material).dispose(); } });
      fill.dispose(); ink.dispose(); surface.dispose(); envMap?.dispose(); ramp.dispose();
      renderer.dispose();
    },
  };
}
