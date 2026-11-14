// "The pile" (KEV-416): an invisible glass box that fills up with cel-shaded objects from
// Kevan's life when the page loads. Everything is built from three.js primitives and drawn
// with instancing (one draw call per part, for all copies). Rapier does the physics; bodies
// fall asleep once the pile settles, and the runtime stops drawing until someone pokes it.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d';
import type { HeroScene, SceneOptions } from './types';
import { FILM_KINDS } from './film-parts';
import { PROJECTS_KINDS } from './projects-parts';
import { zoe } from './zoe';
import { AXIS_ROT, PILE_KINDS, type ColliderDef, type Kind } from './pile-parts';
export * from './pile-parts';

export const INK = 0x1b1b24;
// One shared physics start-up for the hero pile and the dioramas. KEV-427: the non-compat Rapier
// build fetches its .wasm as a separate, cacheable file (vite-plugin-wasm) and is ready as soon as
// this module is imported, so there's nothing left to start; scenes still await this one entry.
export const initRapier = (): Promise<void> => Promise.resolve();
/** Dev review aid: ?gallery lays out one of each object in a still grid instead of the pile. */
const GALLERY = typeof location !== 'undefined' && new URLSearchParams(location.search).has('gallery');

const FOV_HALF = THREE.MathUtils.degToRad(16); // the runtime's camera has a 32° fov
const DIST = 11; // camera distance from the middle of the box
const HALF_D = 1.2; // half depth of the box (deep enough for the larger objects to lie flat)
const GRAVITY = 22;

// ---------------------------------------------------------------- the scene

export function toonRamp() {
  // Three flat bands: shadow, mid, light.
  const tex = new THREE.DataTexture(new Uint8Array([105, 180, 255]), 3, 1, THREE.RedFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

interface Obj {
  kind: number;
  slot: number;
  body: RAPIER.RigidBody;
  /** Fill checks in a row this object has been still; one paused mid-bounce doesn't count as resting. */
  still: number;
}

export interface PileOptions extends SceneOptions {
  /** Objects to drop; defaults to the hero mix. The /projects banners pass their chapter's set (KEV-422). */
  kinds?: readonly ((t: number) => Kind)[];
  /** How full the box gets before filling stops, as a fraction of the view's height. */
  fillTo?: number;
  /** Fill speed multiplier: how many objects may be falling at once, relative to the hero. */
  rate?: number;
  /** Most objects in the box (desktop, phone). Flat objects need more to build up a pile. */
  cap?: [desktop: number, phone: number];
  /** Object size multiplier. */
  scale?: number;
}

export default async function createPile({ mobile, reducedMotion, kinds: only, fillTo = 0.7, rate = 1, cap, scale = 1 }: PileOptions): Promise<HeroScene> {
  await initRapier();

  // Objects scale with the box; on phones the box is narrow, so each object reads big.
  const S = (mobile ? 2.0 : 1.85) * scale;
  const CAP = cap ? cap[mobile ? 1 : 0] : mobile ? 60 : 160;
  const OUTLINE = 0.024 / S;

  const scene = new THREE.Scene();
  const ramp = toonRamp();
  const fill = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp });
  fill.toneMapped = false;
  const ink = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
  ink.toneMapped = false;

  const hemi = new THREE.AmbientLight(0xffffff, 1.25);
  const sun = new THREE.DirectionalLight(0xffffff, 2.6);
  sun.position.set(-4, 7, 6);
  scene.add(hemi, sun);

  const kinds = (only ? [...only] : [
    ...PILE_KINDS,
    // Film and Personal projects chapter objects stay out of the pile: ?gallery only, for review.
    ...(GALLERY ? [...FILM_KINDS, ...PROJECTS_KINDS, zoe] : []),
  ]).map((k) => k(OUTLINE));
  const perKind = Math.ceil(CAP / kinds.length);
  const scaleM = new THREE.Matrix4().makeScale(S, S, S);

  // One instanced mesh per part (and one for its outline, sharing the same matrices).
  const meshes = kinds.map((k) =>
    k.parts.map((p) => {
      const m = new THREE.InstancedMesh(p.geo, fill, perKind);
      m.count = 0;
      m.frustumCulled = false;
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.setColorAt(0, new THREE.Color());
      scene.add(m);
      let outline: THREE.InstancedMesh | null = null;
      if (p.shell) {
        outline = new THREE.InstancedMesh(p.shell, ink, perKind);
        outline.instanceMatrix = m.instanceMatrix;
        outline.count = 0;
        outline.frustumCulled = false;
        scene.add(outline);
      }
      return { fill: m, outline, local: new THREE.Matrix4().multiplyMatrices(scaleM, p.matrix) };
    }),
  );
  const counts = kinds.map(() => 0);

  // ---- physics
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  world.timestep = 1 / 60;
  const walls = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  let wallColliders: RAPIER.Collider[] = [];
  const box = { halfW: 3, floor: -3.5, top: 3 };

  function buildWalls(aspect: number) {
    const tan = Math.tan(FOV_HALF);
    const backHalfH = (DIST + HALF_D) * tan;
    // Side walls sit at the edge of the view at the back of the box, so the pile runs off-screen.
    box.halfW = backHalfH * aspect;
    box.floor = -backHalfH - 0.15;
    box.top = (DIST - HALF_D) * tan; // top edge of the view at the front of the box
    for (const c of wallColliders) world.removeCollider(c, false);
    const W = box.halfW;
    const H = 40;
    const add = (hx: number, hy: number, hz: number, x: number, y: number, z: number, friction = 0.6) =>
      world.createCollider(
        RAPIER.ColliderDesc.cuboid(hx, hy, hz)
          .setTranslation(x, y, z)
          .setFriction(friction)
          .setFrictionCombineRule(RAPIER.CoefficientCombineRule.Min),
        walls,
      );
    // Front and back walls are frictionless: a long object turned across the box's depth would
    // otherwise wedge between them and hang in mid-air at the top of the view.
    wallColliders = [
      add(W + 2, 1, HALF_D + 2, 0, box.floor - 1, 0),
      add(1, H, HALF_D + 2, -W - 1, box.floor + H, 0),
      add(1, H, HALF_D + 2, W + 1, box.floor + H, 0),
      add(W + 2, H, 1, 0, box.floor + H, -HALF_D - 1, 0),
      add(W + 2, H, 1, 0, box.floor + H, HALF_D + 1, 0),
    ];
    // Wake everything so nothing is left floating past a wall that moved.
    world.forEachRigidBody((b) => b.wakeUp());
  }

  const objs: Obj[] = [];
  const bodyToObj = new Map<number, Obj>();
  const tmpColor = new THREE.Color();
  const rand = (a: number, b: number) => a + Math.random() * (b - a);
  const pick = <T>(xs: T[]) => xs[Math.floor(Math.random() * xs.length)];
  // Shuffled order so the mix stays even.
  let bag: number[] = [];
  const nextKind = () => {
    if (!bag.length) bag = kinds.map((_, i) => i).sort(() => Math.random() - 0.5);
    return bag.pop()!;
  };

  function spawn(y: number, at?: { ki: number; x: number }) {
    const ki = at ? at.ki : nextKind();
    if (counts[ki] >= perKind) return;
    const k = kinds[ki];
    const slot = counts[ki]++;
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(0, 6.3), rand(0, 6.3), rand(0, 6.3)));
    const body = world.createRigidBody(
      at
        ? RAPIER.RigidBodyDesc.fixed().setTranslation(at.x, y, 0).setRotation(new THREE.Quaternion().setFromEuler(new THREE.Euler(0.45, -0.6 + Number(new URLSearchParams(location.search).get('yaw') || 0), 0)))
        : RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(dropX(), y, rand(-HALF_D + 0.3, HALF_D - 0.3))
        .setRotation(q)
        .setLinvel(0, -rand(1, 4), 0)
        .setAngvel({ x: rand(-3, 3), y: rand(-3, 3), z: rand(-3, 3) })
        .setLinearDamping(0.05)
        .setAngularDamping(0.4),
    );
    for (const c of k.colliders) {
      const pos = { x: c.pos[0] * S, y: c.pos[1] * S, z: c.pos[2] * S };
      const desc =
        c.kind === 'box'
          ? RAPIER.ColliderDesc.cuboid(c.half[0] * S, c.half[1] * S, c.half[2] * S)
          : RAPIER.ColliderDesc.cylinder(c.halfH * S, c.r * S).setRotation(new THREE.Quaternion().setFromEuler(AXIS_ROT[c.axis]));
      world.createCollider(desc.setTranslation(pos.x, pos.y, pos.z).setFriction(0.7).setRestitution(0.12).setDensity(1), body);
    }
    // Colours: one choice per key, so a camera's ring and shutter button match.
    const chosen: Record<string, number> = {};
    for (const [key, list] of Object.entries(k.variants)) chosen[key] = pick(list);
    k.parts.forEach((p, pi) => {
      const hex = typeof p.color === 'number' ? p.color : chosen[p.color];
      const m = meshes[ki][pi];
      m.fill.setColorAt(slot, tmpColor.setHex(hex));
      m.fill.instanceColor!.needsUpdate = true;
      m.fill.count = counts[ki];
      if (m.outline) m.outline.count = counts[ki];
    });
    const o = { kind: ki, slot, body, still: 0 };
    objs.push(o);
    bodyToObj.set(body.handle, o);
    writeMatrix(o);
  }

  const bodyM = new THREE.Matrix4();
  const partM = new THREE.Matrix4();
  const pv = new THREE.Vector3();
  const pq = new THREE.Quaternion();
  const one = new THREE.Vector3(1, 1, 1);
  const dirty = new Set<number>();
  function writeMatrix(o: Obj) {
    const t = o.body.translation();
    const r = o.body.rotation();
    bodyM.compose(pv.set(t.x, t.y, t.z), pq.set(r.x, r.y, r.z, r.w), one);
    for (const m of meshes[o.kind]) {
      partM.multiplyMatrices(bodyM, m.local);
      m.fill.setMatrixAt(o.slot, partM);
    }
    dirty.add(o.kind);
  }
  function flush() {
    for (const ki of dirty) for (const m of meshes[ki]) m.fill.instanceMatrix.needsUpdate = true;
    dirty.clear();
  }

  // ---- filling: drop objects in from above until the settled pile reaches the top
  // Few objects in the air at once: with big objects, a large airborne batch overshoots the
  // target height and buries the hero.
  const maxInFlight = Math.round((mobile ? 5 : 14) * rate);
  const perFrame = 1;
  let filling = true;
  // The width is split into columns about one object wide. New objects drop into the lower
  // columns, and filling stops once every column's resting pile reaches the top of the view.
  let colTop: number[] = [];
  const columns = () => Math.min(16, Math.max(3, Math.round((2 * box.halfW) / (0.9 * S))));
  function fillStep() {
    if (!filling || !built) return; // KEV-425: no walls until the first real resize
    if (GALLERY) {
      // One of each kind, in kind order, left to right then top to bottom.
      // ?gallery=portafilter,bike shows just the objects whose names contain those words.
      const want = (new URLSearchParams(location.search).get('gallery') || '').split(',').filter(Boolean);
      const show = kinds.map((k, i) => [k, i] as const).filter(([k]) => !want.length || want.some((w) => k.name.includes(w)));
      const cols = Math.min(4, show.length);
      const rows = Math.ceil(show.length / cols);
      const w = 2 * box.halfW * 0.8;
      const h = (box.top - box.floor) * 0.82;
      show.forEach(([, ki], n) => {
        const c = n % cols, r = Math.floor(n / cols);
        spawn(box.top - h * 0.1 - (h / rows) * (r + 0.5), { ki, x: -w / 2 + (w / cols) * (c + 0.5) });
      });
      flush();
      filling = false;
      return;
    }
    const K = columns();
    colTop = new Array(K).fill(box.floor);
    let inFlight = 0;
    for (const o of objs) {
      const v = o.body.linvel();
      const speed = Math.hypot(v.x, v.y, v.z);
      o.still = speed < 0.6 ? o.still + 1 : 0;
      if (o.still >= 10) {
        const t = o.body.translation();
        const c = Math.min(K - 1, Math.max(0, Math.floor(((t.x + box.halfW) / (2 * box.halfW)) * K)));
        colTop[c] = Math.max(colTop[c], t.y);
      } else if (speed >= 0.6) inFlight++;
    }
    // Stop at about two-thirds of the view: with big objects a full-height pile jams against the
    // top edge, never settles, and keeps the page drawing.
    const target = box.floor + fillTo * (box.top - box.floor);
    const avgTop = colTop.reduce((a, b) => a + b, 0) / colTop.length;
    if (objs.length >= CAP || avgTop > target) {
      filling = false;
      return;
    }
    for (let i = 0; i < perFrame && inFlight + i < maxInFlight; i++) spawn(box.top + rand(1.2, 3.5));
  }

  /** x for a new object: the lower of two random columns, jittered within it. */
  function dropX() {
    const K = colTop.length || columns();
    const a = Math.floor(Math.random() * K);
    const b = Math.floor(Math.random() * K);
    const c = (colTop[a] ?? 0) <= (colTop[b] ?? 0) ? a : b;
    const w = (2 * box.halfW) / K;
    const r = 0.5 * S;
    return Math.min(box.halfW - r, Math.max(-box.halfW + r, -box.halfW + w * (c + Math.random())));
  }

  function settle() {
    // Reduced motion: build the pile up front, out of sight, and show it already at rest.
    for (let guard = 0; filling && guard < 400; guard++) {
      fillStep();
      for (let s = 0; s < 4; s++) step();
    }
    for (let s = 0; s < 240 && !allAsleep(); s++) step();
    for (const o of objs) writeMatrix(o);
    flush();
  }

  // Rapier only sleeps a whole touching group at once, and in a pile everything touches, so a
  // few jittery objects would keep the whole pile awake (and the page drawing). Once nearly
  // every object is still for a moment, put them all to sleep together. Anything that escapes
  // the box goes back in from the top.
  let calmSteps = 0;
  function calmDown() {
    let awake = 0;
    let restless = 0;
    for (const o of objs) {
      const b = o.body;
      const t = b.translation();
      if (t.y < box.floor - 2 || Math.abs(t.x) > box.halfW + 3 || Math.abs(t.z) > HALF_D + 3) {
        b.setTranslation({ x: dropX(), y: box.top + rand(1.2, 3), z: 0 }, true);
        b.setLinvel({ x: 0, y: -2, z: 0 }, true);
        b.setAngvel({ x: 0, y: 0, z: 0 }, true);
      }
      if (b.isSleeping()) continue;
      awake++;
      const v = b.linvel();
      const w = b.angvel();
      if (v.x * v.x + v.y * v.y + v.z * v.z > 0.09 * S * S || w.x * w.x + w.y * w.y + w.z * w.z > 0.36) restless++;
    }
    calmSteps = awake && !filling && restless <= Math.max(3, objs.length * 0.05) ? calmSteps + 1 : 0;
    if (calmSteps > 40) {
      for (const o of objs) o.body.sleep();
      calmSteps = 0;
    }
  }
  function step() {
    world.step();
    calmDown();
  }

  function allAsleep() {
    for (const o of objs) if (!o.body.isSleeping()) return false;
    return true;
  }

  let acc = 0;
  let aspect = 16 / 9;
  let built = false;

  // ---- poking
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  function poke(camera: THREE.PerspectiveCamera, canvas: HTMLCanvasElement, clientX: number, clientY: number, strength: number, reachMul = 1.3) {
    const rect = canvas.getBoundingClientRect();
    ndc.set(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const o = ray.ray.origin;
    const d = ray.ray.direction;
    const hit = world.castRay(new RAPIER.Ray(o, d), 100, true, undefined, undefined, undefined, walls);
    if (!hit) return false;
    const p = { x: o.x + d.x * hit.timeOfImpact, y: o.y + d.y * hit.timeOfImpact, z: o.z + d.z * hit.timeOfImpact };
    // Kick everything near the touch point outward and up; the one you hit gets the most.
    const reach = reachMul * S;
    for (const obj of objs) {
      const t = obj.body.translation();
      const dx = t.x - p.x, dy = t.y - p.y, dz = t.z - p.z;
      const dist = Math.hypot(dx, dy, dz);
      if (dist > reach) continue;
      const f = (1 - dist / reach) * strength * obj.body.mass();
      const n = Math.max(dist, 0.001);
      obj.body.applyImpulse({ x: (dx / n) * f * 2.5, y: f * 5 + Math.max(0, dy / n) * f * 2, z: (dz / n) * f * 1.5 - d.z * f }, true);
      const spin = 0.05 * Math.min(strength, 1) + 0.08 * Math.max(0, strength - 1);
      obj.body.applyTorqueImpulse({ x: rand(-1, 1) * f * spin, y: rand(-1, 1) * f * spin, z: rand(-1, 1) * f * spin }, true);
    }
    return true;
  }

  return {
    scene,
    poses: [{ pos: [0, 0, DIST], target: [0, 0, 0] }],
    fixed: true,
    resize(camera, w, h) {
      camera.position.set(0, 0, DIST);
      camera.lookAt(0, 0, 0);
      const a = w / h;
      if (built && Math.abs(a - aspect) < 0.02) return;
      aspect = a;
      buildWalls(aspect);
      if (!built) {
        built = true;
        if (reducedMotion) settle();
      }
    },
    attach({ camera, canvas, story, wake }) {
      const zone = story.querySelector<HTMLElement>('.intro') ?? story;
      let down = false;
      let last = 0;
      const ok = (e: PointerEvent) => !(e.target instanceof Element && e.target.closest('a, button'));
      // Gallery: dragging turns (left/right) and tilts (up/down) every object in place.
      let yaw = Number(new URLSearchParams(location.search).get('yaw') || 0);
      let pitch = 0;
      let lx = 0, ly = 0;
      const turn = (dx: number, dy: number) => {
        yaw += dx * 0.01;
        pitch = Math.max(-1.5, Math.min(1.5, pitch + dy * 0.01));
        const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(0.45 + pitch, -0.6 + yaw, 0));
        for (const o of objs) { o.body.setRotation(q, false); writeMatrix(o); }
        flush();
        wake();
      };
      const onDown = (e: PointerEvent) => {
        if (e.button !== 0 || !ok(e)) return;
        down = true;
        lx = e.clientX; ly = e.clientY;
        if (GALLERY) return;
        // A click is a blast: wide reach, hard kick, lots of spin. Dragging stays a gentle stir.
        if (poke(camera, canvas, e.clientX, e.clientY, 3.5, 3)) wake();
      };
      const onMove = (e: PointerEvent) => {
        if (down && GALLERY) { turn(e.clientX - lx, e.clientY - ly); lx = e.clientX; ly = e.clientY; return; }
        if (!down || e.timeStamp - last < 50) return;
        last = e.timeStamp;
        if (poke(camera, canvas, e.clientX, e.clientY, 0.45)) wake();
      };
      const onUp = () => { down = false; };
      zone.addEventListener('pointerdown', onDown);
      zone.addEventListener('pointermove', onMove);
      addEventListener('pointerup', onUp);
      addEventListener('pointercancel', onUp);
      return () => {
        zone.removeEventListener('pointerdown', onDown);
        zone.removeEventListener('pointermove', onMove);
        removeEventListener('pointerup', onUp);
        removeEventListener('pointercancel', onUp);
      };
    },
    awake() {
      return filling || !allAsleep();
    },
    update({ delta }) {
      const t0 = performance.now();
      if (!reducedMotion) fillStep();
      acc = Math.min(acc + delta, 3 / 60);
      let steps = 0;
      while (acc >= 1 / 60) {
        step();
        acc -= 1 / 60;
        steps++;
      }
      world.forEachActiveRigidBody((b) => {
        const o = bodyToObj.get(b.handle);
        if (o) writeMatrix(o);
      });
      flush();
      if (import.meta.env.DEV) {
        // Dev only: CPU cost per physics step (ms), for checking phone headroom.
        const w = window as unknown as { __pile?: { ms: number[]; count: number; filling: boolean } };
        w.__pile ??= { ms: [], count: 0, filling: true };
        w.__pile.filling = filling;
        const sp = objs.filter((o) => !o.body.isSleeping()).map((o) => { const v = o.body.linvel(); const a = o.body.angvel(); return [Math.hypot(v.x, v.y, v.z), Math.hypot(a.x, a.y, a.z)]; });
        sp.sort((x, y) => x[0] - y[0]);
        Object.assign(w.__pile, { awakeCount: sp.length, linMed: sp[sp.length >> 1]?.[0], linMax: sp.at(-1)?.[0], angMed: sp.map((x) => x[1]).sort((x, y) => x - y)[sp.length >> 1] });
        if (steps) w.__pile.ms.push((performance.now() - t0) / steps);
        if (w.__pile.ms.length > 120) w.__pile.ms.shift();
        w.__pile.count = objs.length;
      }
    },
    dispose() {
      world.free();
      for (const list of meshes) for (const m of list) {
        m.fill.geometry.dispose();
        m.outline?.geometry.dispose();
        m.fill.dispose();
      }
      fill.dispose();
      ink.dispose();
      ramp.dispose();
    },
  };
}
