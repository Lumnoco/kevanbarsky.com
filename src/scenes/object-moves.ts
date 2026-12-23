// What each object does on the Projects rows (KEV-557): one signature move, plus a slight turn on its
// vertical axis. No layout in here. The row gives a move the loaded model and the group it stands in, then
// calls start(), stop(), and update(seconds) until it returns false (= exactly at rest, nothing to draw).
// Same shape as Move and MakeMove in moves.ts, the layout's side of it (KEV-555).
//
// Nothing jumps: every moving value is a Spring, which carries its speed along when its target changes, so
// starting or stopping halfway through is as smooth as at the ends.
import * as THREE from 'three';
import { COLS, LAP, panel, ROWS } from './rack-dogs.ts';

export interface Move {
  start(): void;
  /** Eases back to rest from wherever it is. */
  stop(): void;
  /** Moves on by `dt` seconds. False once everything is back exactly where it began (the slate keeps its last timecode). */
  update(dt: number): boolean;
}
/** `stand` holds the whole object: y is up, its origin is under the object's middle, and one unit is one metre of the object. */
export type MakeMove = (model: THREE.Object3D, stand: THREE.Object3D) => Move;

/** A value that eases to a target and never overshoots from a standstill (critically damped, exact for any frame time). */
export class Spring {
  x = 0;
  v = 0;
  /** `pace`: higher is quicker; it is about there after 5 / pace seconds. */
  step(target: number, pace: number, dt: number) {
    const d = this.x - target, c = this.v + pace * d, e = Math.exp(-pace * dt);
    this.x = target + (d + c * dt) * e;
    this.v = (this.v - pace * c * dt) * e;
    return this.x;
  }
  /** Close enough to the target that nobody could see the difference: goes exactly there. */
  settle(target: number, near: number) {
    if (Math.abs(this.x - target) > near || Math.abs(this.v) > near * 10) return false;
    this.x = target;
    this.v = 0;
    return true;
  }
}

const part = (model: THREE.Object3D, name: string) => {
  const o = model.getObjectByName(name);
  if (!o) throw new Error(`The model has no part called ${name}. Was it built with groups in finish()?`);
  return o;
};

/** A strip or a disc that fades out from its start (to black) or its middle (to clear): no picture to download. */
function falloff(size: number, round: boolean) {
  const h = round ? size : 1, data = new Uint8Array(size * h * 4);
  for (let y = 0; y < h; y++) for (let x = 0; x < size; x++) {
    const d = round ? Math.min(1, Math.hypot(x + 0.5 - size / 2, y + 0.5 - size / 2) / (size / 2)) : x / (size - 1);
    const v = round ? (1 - d) ** 2.5 : 0.12 + 0.88 * (1 - d) ** 1.6;
    data.set(round ? [255, 255, 255, 255 * v] : [255 * v, 255 * v, 255 * v, 255], (y * size + x) * 4);
  }
  const t = new THREE.DataTexture(data, size, h);
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

// ---- slate: the sticks open and the timecode counts up while you point at it; when you leave, they clap shut and it
//      freezes on that frame, as on a real slate. It never counts down: the next time, it goes on from there

const FPS = 24;
const OPEN = 0.38; // radians, about 22 degrees
const CLAP = 45; // how hard the stick is brought down, radians per second per second: shut in about an eighth of a second
const TAKE = ((10 * 60 + 24) * 60 + 16) * FPS + 8; // 10:24:16:08, as modelled
const SEGMENTS = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg'];
// Millimetres, the same numbers as in blender/models/slate.py: digit size, stroke, lean, and where each digit sits.
const HALF_W = (14.6 - 2.9) / 2, HALF_H = (29 - 2.9) / 2, LEAN = 0.05;
const digitX = (i: number) => 12.4 + Math.floor(i / 2) * 49.1 + (i % 2) * 24.4 - 98.25;
const DOT = { x: 11.4, y: -12.9, r: 2 };
const STROKES: Record<string, [number, number, number, number]> = {
  a: [-HALF_W, HALF_H, HALF_W, HALF_H], g: [-HALF_W, 0, HALF_W, 0], d: [-HALF_W, -HALF_H, HALF_W, -HALF_H],
  f: [-HALF_W, 0, -HALF_W, HALF_H], b: [HALF_W, 0, HALF_W, HALF_H], e: [-HALF_W, -HALF_H, -HALF_W, 0], c: [HALF_W, -HALF_H, HALF_W, 0],
};

/** Frames since midnight to the eight digits HHMMSSFF. */
export function timecode(frame: number) {
  const s = Math.floor(frame / FPS);
  return [Math.floor(s / 3600) % 24, Math.floor(s / 60) % 60, s % 60, frame % FPS].map((n) => String(n).padStart(2, '0')).join('');
}

/** Which stroke of which digit a point on the display belongs to ('3c'), or 'dot'. x and y in mm from the display's middle. */
export function strokeAt(x: number, y: number) {
  let digit = 0;
  for (let i = 0; i < 8; i++) if (Math.hypot(x - digitX(i) - DOT.x, y - DOT.y) < DOT.r) return 'dot';
  for (let i = 1; i < 8; i++) if (Math.abs(x - digitX(i)) < Math.abs(x - digitX(digit))) digit = i;
  const u = x - digitX(digit);
  let best = '', least = Infinity;
  for (const [name, [ax, ay, bx, by]] of Object.entries(STROKES)) {
    const px = u - y * LEAN, t = THREE.MathUtils.clamp(((px - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1);
    const d = Math.hypot(px - ax - t * (bx - ax), y - ay - t * (by - ay));
    if (d < least) { least = d; best = name; }
  }
  return `${digit}${best}`;
}

/** Turns the modelled display into one that can show any time: the same triangles in the same two materials (lit and unlit),
 *  only listed in a different order. Returns the function that shows eight digits. */
function display(digits: THREE.Object3D) {
  digits.updateWorldMatrix(true, true);
  const old: THREE.Mesh<THREE.BufferGeometry, THREE.Material>[] = [];
  digits.traverse((o) => { if (o instanceof THREE.Mesh) old.push(o); });
  const lit = old.find((m) => m.material.name === 'led')!, unlit = old.find((m) => m.material.name === 'ledoff')!;
  const position: number[] = [], normal: number[] = [], strokes = new Map<string, number[]>(), on: number[] = [], off: number[] = [];
  const toDigits = digits.matrixWorld.clone().invert(), p = new THREE.Vector3(), mid = new THREE.Vector3();
  for (const mesh of [lit, unlit]) {
    const g = mesh.geometry, at = toDigits.clone().multiply(mesh.matrixWorld);
    for (let i = 0; i < g.index!.count; i += 3) {
      const first = position.length / 3;
      mid.set(0, 0, 0);
      for (let k = 0; k < 3; k++) {
        const v = g.index!.getX(i + k);
        p.fromBufferAttribute(g.attributes.position, v);
        position.push(p.x, p.y, p.z);
        mid.addScaledVector(p.applyMatrix4(at), 1000 / 3);
        p.fromBufferAttribute(g.attributes.normal, v);
        normal.push(p.x, p.y, p.z);
      }
      const name = strokeAt(mid.x, -mid.z);
      const list = name === 'dot' ? (mesh === lit ? on : off) : strokes.get(name) ?? strokes.set(name, []).get(name)!;
      list.push(first, first + 1, first + 2);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
  const index = new THREE.BufferAttribute(new Uint16Array(position.length / 3), 1);
  index.setUsage(THREE.DynamicDrawUsage);
  g.setIndex(index);
  const mesh = new THREE.Mesh(g, [lit.material as THREE.Material, unlit.material as THREE.Material]);
  mesh.castShadow = mesh.receiveShadow = true;
  lit.parent!.add(mesh);
  old.forEach((m) => { m.removeFromParent(); m.geometry.dispose(); });

  let shown = '';
  return (text: string) => {
    if (text === shown) return;
    shown = text;
    const yes = [...on], no = [...off];
    for (const [name, list] of strokes) (SEGMENTS[+text[+name[0]]].includes(name[1]) ? yes : no).push(...list);
    index.set([...yes, ...no]);
    index.needsUpdate = true;
    g.clearGroups();
    g.addGroup(0, yes.length, 0);
    g.addGroup(yes.length, no.length, 1);
  };
}

export const slateMove: MakeMove = (model, stand) => {
  const show = display(part(model, 'digits')), turn = new Spring();
  const clapper = part(model, 'clapper'), stick = new Spring();
  let on = false, frames = 0, rate = 0; // frames counted so far, and how many a second
  show(timecode(TAKE));
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      if (on || stick.x) { // speeds up to 24 frames a second, and runs until the sticks meet
        const was = rate;
        rate = FPS + (rate - FPS) * Math.exp(-5 * dt);
        frames += ((was + rate) / 2) * dt;
      }
      if (on) stick.step(OPEN, 5, dt);
      else { // the one thing on the rows that snaps (Kevan, KEV-557): it speeds up all the way down and stops dead
        stick.v -= CLAP * dt;
        stick.x += stick.v * dt;
      }
      if (stick.x <= 0) {
        stick.x = stick.v = 0;
        if (!on) rate = 0;
      }
      clapper.rotation.y = stick.x;
      stand.rotation.y = turn.step(on ? 0.24 : 0, 3.2, dt);
      const home = !on && !stick.x && turn.settle(0, 1e-4);
      if (home) stand.rotation.y = 0;
      show(timecode(TAKE + Math.floor(frames)));
      return !home;
    },
  };
};

// ---- drone: its lights come on, motors spin up, it lifts into a low hover, and the camera looks about; then it lands and the motors run down

const PROPS: [string, number][] = [['prop-front-left', 1], ['prop-front-right', -1], ['prop-rear-left', -1], ['prop-rear-right', 1]]; // and which way each turns
const FULL = 60; // radians a second
const LIFT = 0.03; // metres
const TAU = Math.PI * 2;

/** What a spinning propeller looks like: each ring of the circle covered by the share of it the two blades sweep, orange at the tips. */
function blurDisc(blade: THREE.MeshStandardMaterial, tip: THREE.MeshStandardMaterial) {
  // [distance from the axis, blade width] in mm, from SPAN in blender/models/drone.py
  const span = [[9.5, 8], [21, 14.5], [28, 20], [36, 22.5], [50, 21.6], [68, 19], [86, 16.2], [102, 13.6], [106.4, 12.9], [106.6, 12.9], [112.5, 11.8], [117, 9.6], [119.6, 0]];
  const n = 72, position: number[] = [], color: number[] = [], index: number[] = [];
  span.forEach(([r, w], i) => {
    const c = r > 106.5 ? tip.color : blade.color, a = Math.min(1, ((2 * w) / (TAU * r)) * 1.7); // a little over true, so it reads at this size
    for (let j = 0; j <= n; j++) {
      position.push((r / 1000) * Math.cos((TAU * j) / n), 0.001 + 0.0024 * (r / 119) ** 2, (r / 1000) * Math.sin((TAU * j) / n));
      color.push(c.r, c.g, c.b, a);
      if (i && j) { const k = i * (n + 1) + j; index.push(k, k - 1, k - n - 1, k - 1, k - n - 2, k - n - 1); }
    }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(color, 4));
  g.setIndex(index);
  g.computeVertexNormals();
  return g;
}

export const droneMove: MakeMove = (model, stand) => {
  const camera = part(model, 'camera');
  // The blades fade into the blur as they speed up. Only these four materials do; the hubs stay solid.
  const blades: THREE.Mesh[] = [], fading = new Map<string, THREE.MeshStandardMaterial>();
  const props = PROPS.map(([name, way]) => {
    const node = part(model, name);
    node.traverse((o) => {
      if (!(o instanceof THREE.Mesh) || !['blade', 'orange', 'mark', 'nick'].includes(o.material.name)) return;
      const own = fading.get(o.material.name) ?? (o.material.clone() as THREE.MeshStandardMaterial);
      own.transparent = true; // from the start, so nothing has to be prepared again halfway
      fading.set(own.name, (o.material = own));
      blades.push(o);
    });
    return { node, way };
  });
  const look = fading.get('blade')!, blur = new THREE.MeshStandardMaterial({ roughness: look.roughness, vertexColors: true, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
  const shape = blurDisc(look, fading.get('orange')!);
  const discs = props.map(({ node }) => {
    const disc = new THREE.Mesh(shape, blur);
    disc.position.copy(node.position);
    disc.visible = false;
    node.parent!.add(disc);
    return disc;
  });

  // Lights: steady red in front, steady green at the back (Kevan, KEV-557). Off at rest.
  const power = new Spring(), lights: ((x: number) => void)[] = [], p = new THREE.Vector3();
  model.updateWorldMatrix(true, true);
  const lamps: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>[] = [];
  model.traverse((o) => { if (o instanceof THREE.Mesh && ['led-red', 'led-green'].includes(o.material.name)) lamps.push(o); });
  for (const lamp of lamps) {
    const lit = lamp.material.emissive.clone(), points = lamp.geometry.attributes.position;
    lamp.material.color.multiplyScalar(0.15); // unlit
    const shine = new THREE.SpriteMaterial({ map: falloff(64, true), color: lit, transparent: true, opacity: 0, depthWrite: false });
    const toModel = model.matrixWorld.clone().invert().multiply(lamp.matrixWorld);
    const glows = [-1, 1].map((side) => { // one round each light
      const box = new THREE.Box3();
      for (let i = 0; i < points.count; i++) if (Math.sign(p.fromBufferAttribute(points, i).applyMatrix4(toModel).x) === side) box.expandByPoint(p);
      const s = new THREE.Sprite(shine);
      box.getCenter(s.position);
      s.position.x += side * 0.002;
      if (lamp.material.name === 'led-red') s.position.z += 0.012; // the rear ones stay behind their legs, so the green shows round them
      s.scale.setScalar(0.075);
      model.add(s);
      return s;
    });
    lights.push((x) => {
      lamp.material.emissive.copy(lit).multiplyScalar(x);
      shine.opacity = 0.9 * x;
      glows.forEach((s) => { s.visible = x > 0; });
    });
  }
  const light = () => lights.forEach((f) => f(power.x));
  light();

  const speed = new Spring(), angle = new Spring(), lift = new Spring(), turn = new Spring();
  let on = false, stopping = false, target = 0, clock = 0;
  return {
    start() { on = true; stopping = false; },
    stop() { on = false; },
    update(dt) {
      clock += dt;
      lift.step(on && speed.x > FULL * 0.6 ? 1 : 0, 2.6, dt);
      turn.step(on ? 0.26 : 0, on ? 2 : 2.4, dt);

      if (!on && !stopping && lift.x < 0.12) { // nearly down: pick where the blades will come to a stop, which is where they were modelled
        stopping = true;
        angle.x = ((angle.x % TAU) + TAU) % TAU;
        angle.v = speed.x;
        target = angle.x < 1.2 && speed.x < 2 ? 0 : Math.ceil((angle.x + angle.v / 2.6) / TAU) * TAU;
      }
      if (stopping) {
        angle.step(target, 2.6, dt);
        speed.x = angle.v;
        speed.v = 0;
      } else {
        const before = speed.x;
        speed.step(on && power.x < 0.8 ? 0 : FULL, 3.2, dt); // lights first, then the motors
        angle.x += ((before + speed.x) / 2) * dt;
      }

      power.step(on || speed.x > 6 ? 1 : 0, 7, dt); // off once it has landed and the blades have nearly stopped
      const home = stopping && [power.settle(0, 1e-3), angle.settle(target, 1e-3), lift.settle(0, 1e-4), turn.settle(0, 1e-4)].every(Boolean);
      if (home) { speed.x = angle.x = clock = 0; }
      props.forEach(({ node, way }) => { node.rotation.y = way * angle.x; });
      const fade = THREE.MathUtils.smoothstep(speed.x, 9, 30);
      fading.forEach((m) => { m.opacity = 1 - fade; });
      light();
      blades.forEach((m) => { m.visible = fade < 1; m.castShadow = fade < 0.5; });
      blur.opacity = fade;
      discs.forEach((d) => { d.visible = fade > 0; });

      stand.rotation.y = turn.x;
      stand.position.y = lift.x * (LIFT + 0.0022 * Math.sin(clock * 1.9));
      camera.rotation.x = lift.x * (0.1 + 0.1 * Math.sin(clock * 0.95)); // positive looks down
      return !home;
    },
  };
};

// ---- telephoto: the zoom ring turns back and forth between its marks while the focus ring follows the other way

const deg = THREE.MathUtils.degToRad;

export const telephotoMove: MakeMove = (model, stand) => {
  const zoom = part(model, 'zoom-ring'), focus = part(model, 'focus-ring');
  const hold = new Spring(), turn = new Spring();
  let on = false, clock = 0;
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      clock += dt;
      hold.step(on ? 1 : 0, 2.8, dt);
      turn.step(on ? 0.26 : 0, 2.4, dt); // brings the front glass into view
      const home = !on && [hold.settle(0, 1e-4), turn.settle(0, 1e-4)].every(Boolean);
      if (home) clock = 0;
      zoom.rotation.z = hold.x * deg(46 - 34 * Math.cos(clock * 1.5)); // 70 mm is at 0 degrees, 200 mm at 80
      focus.rotation.z = -hold.x * deg(34 + 26 * Math.sin(clock * 1.1));
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- cinema camera: the magazine's two knobs turn with the film spools behind them, while the lens motors pull focus and iris

// Radians a second, + is clockwise seen from the row. The feed (top) and take-up turn opposite ways, because film joins both on the same
// side: the Millennium manual's "99" loading, p. 51. The emptier spool turns faster.
const SPOOLS: [string, number][] = [['spool-top', -5], ['spool-bottom', 6.5]];

// Each motor's gear drives a toothed ring on the lens: [gear, ring, teeth on the ring for each on the gear, how far the ring turns, pace].
const PULLS: [string, string, number, number, number][] = [
  ['focus-motor', 'focus-ring', 47.4 / 17.5, 0.42, 1.3], ['iris-motor', 'iris-ring', 43.6 / 21.2, 0.3, 0.8],
];

export const cinemaMove: MakeMove = (model, stand) => {
  const turn = new Spring(), hold = new Spring();
  const pulls = PULLS.map(([gear, ring, ratio, far, pace]) => ({ gear: part(model, gear), ring: part(model, ring), ratio, far, pace }));
  let clock = 0;
  const spools = SPOOLS.map(([name, rate]) => ({ node: part(model, name), full: Math.abs(rate), way: Math.sign(rate), angle: 0, target: 0, speed: new Spring() }));
  let on = false;
  return {
    start() { on = true; },
    stop() {
      if (!on) return;
      on = false;
      // Run on to a whole turn, so each ends as it was modelled, or ease back if it had barely started.
      for (const s of spools) s.target = s.angle < 0.6 ? 0 :
        Math.ceil((s.angle + s.speed.x / 2) / TAU) * TAU;
    },
    update(dt) {
      turn.step(on ? -0.2 : 0, 2.2, dt); // lens a little toward us
      clock += dt;
      hold.step(on ? 1 : 0, 2.6, dt);
      let home = !on && [turn.settle(0, 1e-4), hold.settle(0, 1e-4)].every(Boolean);
      for (const p of pulls) {
        const x = hold.x * p.far * Math.sin(clock * p.pace);
        p.ring.rotation.z = x;
        p.gear.rotation.z = -x * p.ratio; // gears turn against each other
      }
      for (const s of spools) {
        const before = s.speed.x, left = s.target - s.angle;
        s.speed.step(on ? s.full : THREE.MathUtils.clamp(left * 2, -s.full, s.full), on ? 2.5 : 16, dt);
        s.angle += ((before + s.speed.x) / 2) * dt;
        if (!on && Math.abs(s.target - s.angle) < 1e-3 && Math.abs(s.speed.x) < 1e-2) s.angle = s.target = s.speed.x = s.speed.v = 0;
        else home = false;
        s.node.rotation.x = s.way * (s.angle % TAU);
      }
      if (home) clock = 0;
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- still camera: the crank's handle folds out, then winds the film on, one full turn a frame; then it folds away again

const BREATH = 0.35; // seconds between turns
const HINGE = new THREE.Vector3(0, Math.cos(0.09), -Math.sin(0.09)); // the handle lies a little off level

export const stillMove: MakeMove = (model, stand) => {
  const crank = part(model, 'crank'), handle = part(model, 'crank-handle'), fold = new Spring(), angle = new Spring(), turn = new Spring();
  let on = false, winding = false, wait = 0;
  return {
    start() { on = true; },
    stop() { on = false; }, // a turn that has begun is finished, as you would with the real one
    update(dt) {
      fold.step(on || winding ? 1 : 0, 4.5, dt);
      if (!winding && on && fold.x > 0.985 && (wait -= dt) <= 0) winding = true;
      if (winding) {
        angle.step(TAU, 3.4, dt);
        if (angle.settle(TAU, 2e-3)) { angle.x = 0; winding = false; wait = BREATH; }
      }
      turn.step(on ? 0.26 : 0, 2.4, dt); // brings the crank's side into view
      const home = !on && !winding && [fold.settle(0, 1e-4), turn.settle(0, 1e-4)].every(Boolean);
      if (home) wait = 0;
      handle.quaternion.setFromAxisAngle(HINGE, Math.PI * fold.x);
      crank.rotation.x = angle.x; // clockwise, as the manual's arrows show
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- plasma light: the bulb strikes and warms up to blue, and the reflector fills with it

const BULB = new THREE.Vector3(0, 0.184, 0.06); // metres, from blender/models/plasma_light.py
const GLOW = new THREE.Color(0.05, 0.3, 1);

export const plasmaMove: MakeMove = (model, stand) => {
  const materials = new Map<string, THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>>();
  model.updateWorldMatrix(true, true);
  model.traverse((o) => { if (o instanceof THREE.Mesh) materials.set(o.material.name, o); });
  // The reflector is lit by how far each point is from the bulb. Not a real light: that would shine through onto the drone next to it.
  const mirror = materials.get('mirror')!, wire = materials.get('hexmesh')!.material, place = mirror.geometry.attributes.position;
  const toModel = model.matrixWorld.clone().invert().multiply(mirror.matrixWorld), p = new THREE.Vector3(), uv = new Float32Array(place.count * 2);
  for (let i = 0; i < place.count; i++) uv[i * 2] = Math.min(1, p.fromBufferAttribute(place, i).applyMatrix4(toModel).distanceTo(BULB) / 0.18);
  mirror.geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  mirror.material.emissiveMap = falloff(64, false);
  for (const m of [mirror.material, wire]) { m.emissive.copy(GLOW); m.emissiveIntensity = 0; }

  const core = new THREE.Mesh(new THREE.SphereGeometry(0.0128, 24, 16), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.55, 0.8, 1), transparent: true, opacity: 0, depthWrite: false }));
  core.renderOrder = 2; // inside the glass, behind the wire screen
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: falloff(64, true), color: new THREE.Color(0.15, 0.45, 1), transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
  halo.scale.setScalar(0.17);
  halo.renderOrder = 4;
  for (const o of [core, halo]) { o.position.copy(BULB); model.add(o); }

  const glow = new Spring(), turn = new Spring(), silver = mirror.material.color.clone(), blue = new THREE.Color(0.2, 0.42, 1);
  let on = false;
  const light = (x: number) => {
    core.material.opacity = Math.min(1, x * 2.5); // the bulb comes first, then the reflector fills
    halo.material.opacity = 0.9 * x;
    mirror.material.emissiveIntensity = 0.95 * x * x;
    mirror.material.color.lerpColors(silver, blue, 0.75 * x); // what it reflects turns blue too
    wire.emissiveIntensity = 0.8 * x;
    core.visible = halo.visible = x > 0;
  };
  light(0);
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      glow.step(on ? 1 : 0, on ? 2 : 2.6, dt);
      turn.step(on ? -0.26 : 0, 2.2, dt); // faces us
      const home = !on && [glow.settle(0, 1e-3), turn.settle(0, 1e-4)].every(Boolean);
      light(glow.x);
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- headset: the digital crown turns, and the glass sways so the room's lights slide across it

const CROWN_AXIS = new THREE.Vector3(-0.4586, 0.8228, -0.3359); // out through the crown's face, printed by blender/models/headset.py

export const headsetMove: MakeMove = (model, stand) => {
  const crown = part(model, 'crown'), hold = new Spring(), turn = new Spring();
  let on = false, clock = 0;
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      clock += dt;
      hold.step(on ? 1 : 0, 2.6, dt);
      turn.step(on ? 0.14 : 0, 2.4, dt); // brings the crown's side toward us
      const home = !on && [hold.settle(0, 1e-4), turn.settle(0, 1e-4)].every(Boolean);
      if (home) clock = 0;
      crown.quaternion.setFromAxisAngle(CROWN_AXIS, hold.x * 1.6 * Math.sin(clock * 1.7)); // both ways, as it adjusts how much of the room you see
      stand.rotation.y = turn.x + hold.x * 0.13 * Math.sin(clock * 1.1);
      return !home;
    },
  };
};

/** Something that turns round and round, then runs on (or back) to a whole turn, so it ends exactly as it was modelled. */
class Wheel {
  angle = 0;
  speed = new Spring();
  private target = 0;
  run(rate: number, pace: number, dt: number) {
    const before = this.speed.x;
    this.speed.step(rate, pace, dt);
    this.angle += ((before + this.speed.x) / 2) * dt;
  }
  /** Picks where to stop: `onward` never turns back, otherwise the nearest whole turn. */
  aim(onward = false) {
    const ahead = (this.angle + this.speed.x / 2) / TAU;
    this.target = (onward ? Math.ceil(ahead) : Math.round(ahead)) * TAU;
  }
  /** No faster than `most`. True once it is there. */
  home(most: number, dt: number) {
    this.run(THREE.MathUtils.clamp((this.target - this.angle) * 2, -most, most), 16, dt);
    if (Math.abs(this.target - this.angle) > 1e-3 || Math.abs(this.speed.x) > 1e-2) return false;
    this.angle = this.target = this.speed.x = this.speed.v = 0;
    return true;
  }
}

// ---- phone: the blocks on its screen turn, as if you dragged them

// The four cubes as blender/models/phone.py draws them: [x, y, z] of the corner nearest us, in cubes. x runs back to the right, z back to the left.
const CUBES: [number, number, number][] = [[0, 0, 0], [1, 0, 0], [0, 0, 1], [0.5, 1, 0.5]]; // the last one is blue
const CUBE = 0.012, ACROSS = CUBE * Math.cos(Math.PI / 6), BACK = CUBE / 2, DOWN = 0.014; // metres on the screen
const FACES = ['sctop', 'scleft', 'scright', 'sbtop', 'sbleft', 'sbright'];

/** Swaps the modelled picture of the cubes for one that can be seen from any side. Returns the function that turns it. */
function turningBlocks(blocks: THREE.Object3D) {
  const old: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>[] = [];
  blocks.traverse((o) => { if (o instanceof THREE.Mesh) old.push(o); });
  const materials = FACES.map((n) => old.find((m) => m.material.name === n)!.material.clone());
  const shades = materials.map((m) => m.color.clone()), glows = materials.map((m) => m.emissive.clone());
  // Four corners each for the top, left and right of three red cubes, then of the blue one.
  const spot = (cube: number, face: number) => (cube < 3 ? face * 3 + cube : 9 + face) * 4;
  const at = new THREE.Float32BufferAttribute(new Float32Array(48 * 3), 3), index: number[] = [];
  at.setUsage(THREE.DynamicDrawUsage);
  for (let i = 0; i < 48; i += 4) index.push(i, i + 1, i + 2, i, i + 2, i + 3);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', at);
  g.setAttribute('normal', new THREE.Float32BufferAttribute(Array.from({ length: 48 }, () => [0, 1, 0]).flat(), 3));
  g.setIndex(index);
  let from = 0;
  [18, 18, 18, 6, 6, 6].forEach((n, i) => { g.addGroup(from, n, i); from += n; });
  const mesh = new THREE.Mesh(g, materials);
  mesh.frustumCulled = false;
  mesh.receiveShadow = true;
  blocks.add(mesh);
  old.forEach((m) => { m.removeFromParent(); m.geometry.dispose(); });

  return (angle: number) => {
    const cos = Math.cos(angle), sin = Math.sin(angle);
    const put = (i: number, x: number, y: number, z: number) => { // turns round the middle of the pile, then flattens onto the screen
      const a = 1 + (x - 1) * cos - (z - 1) * sin, b = 1 + (x - 1) * sin + (z - 1) * cos;
      at.setXYZ(i, (a - b) * ACROSS, 0.00026 + (y - a - b) * 0.00001, -((a + b) * BACK + y * CUBE - DOWN)); // a hair of depth decides what is in front
    };
    // Two sides of a cube show at any time. `step` = how many quarter turns the left one is from the side that faces left at rest.
    const quarter = Math.PI / 2, step = Math.floor((angle + Math.PI / 4) / quarter), lean = angle - step * quarter; // -45 to 45 degrees
    CUBES.forEach(([x, y, z], c) => {
      const ring = [[x, z + 1], [x, z], [x + 1, z], [x + 1, z + 1]]; // round the cube, starting at the far end of the left side
      ring.forEach(([p, q], k) => put(spot(c, 0) + k, p, y + 1, q));
      for (const side of [0, 1]) {
        const k = (((side - step) % 4) + 4) % 4, [p, q] = ring[k], [r, s] = ring[(k + 1) % 4], i = spot(c, 1 + side);
        put(i, p, y + 1, q); put(i + 1, p, y, q); put(i + 2, r, y, s); put(i + 3, r, y + 1, s);
      }
    });
    at.needsUpdate = true;
    // A side's shade follows the way it faces, so it changes smoothly while it comes round.
    const t = lean / quarter;
    for (const k of [1, 4]) {
      for (const [m, x] of [[k, t], [k + 1, 1 + t]]) {
        materials[m].color.lerpColors(shades[k], shades[k + 1], THREE.MathUtils.clamp(x, 0, 1));
        materials[m].emissive.lerpColors(glows[k], glows[k + 1], THREE.MathUtils.clamp(x, 0, 1));
      }
    }
  };
}

export const phoneMove: MakeMove = (model, stand) => {
  const show = turningBlocks(part(model, 'blocks')), wheel = new Wheel(), turn = new Spring();
  let on = false;
  show(0);
  return {
    start() { on = true; },
    stop() { if (on) wheel.aim(); on = false; },
    update(dt) {
      turn.step(on ? -0.26 : 0, 2.4, dt);
      let home = !on && turn.settle(0, 1e-4);
      if (on) wheel.run(1.3, 3, dt);
      else home = wheel.home(1.5, dt) && home;
      show(wheel.angle);
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- terminal: types a line at the prompt, then the cursor blinks; when you leave, it backspaces to the empty prompt

const KEYS = [0.45, 0.13, 0.17, 0.12, 0.24, 0.2, 0.14, 0.19]; // seconds before each key of "walk zoë", as uneven as a person's typing
const BLINK = 0.5; // seconds on, seconds off

export const terminalMove: MakeMove = (model, stand) => {
  const letters = KEYS.map((_, i) => model.getObjectByName(`type-${i}`)); // the space has nothing to show
  const cursor = part(model, 'cursor'), cells = letters.map((o, i) => (o ?? letters[i - 1]!).position.clone());
  const space = letters.indexOf(undefined), last = cells.length - 1;
  cells[space].lerpVectors(cells[space - 1], cells[space + 1], 0.5);
  cells.push(cells[last].clone().multiplyScalar(2).sub(cells[last - 1]));
  const turn = new Spring();
  let on = false, typed = 0, wait = KEYS[0], idle = 0;
  const show = () => {
    letters.forEach((o, i) => { if (o) o.visible = i < typed; });
    cursor.position.copy(cells[typed]);
    cursor.visible = Math.floor(idle / BLINK) % 2 === 0;
  };
  show();
  return {
    start() { on = true; wait = KEYS[typed] ?? 0; },
    stop() { on = false; wait = 0.15; },
    update(dt) {
      turn.step(on ? 0.18 : 0, 2.4, dt); // this way: the other way the glass catches a ceiling light and washes out
      idle += dt;
      wait -= dt;
      if (wait <= 0 && (on ? typed < letters.length : typed > 0)) {
        typed += on ? 1 : -1;
        wait = on ? KEYS[typed] ?? 0 : 0.055;
        idle = 0; // the cursor stays lit while it moves
      }
      if (!on && !typed) idle = 0;
      show();
      const home = !on && !typed && turn.settle(0, 1e-4);
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- clipboard: the last box gets its tick, a short stroke down and a flick up; it fades once you leave

export const clipboardMove: MakeMove = (model, stand) => {
  const node = part(model, 'tick'), ink = new Spring(), turn = new Spring();
  let mesh!: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;
  node.traverse((o) => { if (o instanceof THREE.Mesh) mesh = o; });
  mesh.material = mesh.material.clone();
  mesh.material.transparent = true;
  // The pen only ever moves to the right, so putting the triangles in that order lets it be drawn bit by bit.
  const g = mesh.geometry, x = g.attributes.position, triangles: [number, number[]][] = [];
  for (let i = 0; i < g.index!.count; i += 3) {
    const t = [0, 1, 2].map((k) => g.index!.getX(i + k));
    triangles.push([t.reduce((n, v) => n + x.getX(v), 0), t]);
  }
  g.setIndex(triangles.sort((a, b) => a[0] - b[0]).flatMap(([, t]) => t));
  let on = false, pen = 0;
  const show = () => {
    const done = THREE.MathUtils.smootherstep(pen, 0.45, 1.15); // seconds: the pen comes down, and lifts
    g.setDrawRange(0, Math.round(done * triangles.length) * 3);
    mesh.material.opacity = ink.x;
    node.visible = done > 0 && ink.x > 0;
  };
  show();
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      if (on) pen += dt;
      ink.step(on ? 1 : 0, on ? 12 : 2.6, dt);
      turn.step(on ? 0.24 : 0, 2.4, dt);
      const home = !on && [ink.settle(0, 1e-3), turn.settle(0, 1e-4)].every(Boolean);
      if (home) pen = 0;
      show();
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- laser scanner: the mirror drum spins up, then the housing turns slowly on its base; when you leave, it goes back to where it parks

const SWEEP = 0.27; // how fast it goes back and forth
// Half a turn is a whole scan: the beam covers 270 degrees up and over, so it sees both sides at once (Surphaser's data sheet:
// 360 x 270 degrees in 4.5 minutes). The real mirror is a blur; this is as fast as it can go here and still look like turning.
const HALF_TURN = Math.PI / 2, MIRROR = 15;

export const scannerMove: MakeMove = (model) => {
  const housing = part(model, 'housing'), drum = part(model, 'drum'), mirror = new Wheel(), body = new Spring();
  let on = false, clock = 0;
  return {
    start() { on = true; clock = Math.acos(THREE.MathUtils.clamp(1 - body.x / HALF_TURN, -1, 1)) / SWEEP; }, // carries on from where it is
    stop() { if (on) mirror.aim(true); on = false; },
    update(dt) {
      let home = !on;
      if (on) {
        mirror.run(MIRROR, 2.5, dt);
        if (mirror.speed.x > MIRROR * 0.6) clock += dt;
        body.step(HALF_TURN * (1 - Math.cos(clock * SWEEP)), 4, dt);
      } else {
        home = mirror.home(MIRROR, dt);
        const v = THREE.MathUtils.clamp(-body.x * 2.2, -1.1, 1.1);
        body.v = v + (body.v - v) * Math.exp(-8 * dt);
        body.x += body.v * dt;
        home = body.settle(0, 1e-3) && home;
      }
      if (home) clock = 0;
      drum.rotation.x = mirror.angle % TAU;
      housing.rotation.y = body.x; // the base stays put, as it does on its tripod, so this is its turn
      return !home;
    },
  };
};

// ---- monitor: the divider slides left and the blocky picture turns crisp, then it slides back

const FAR = -0.266; // metres: just past the ball

export const monitorMove: MakeMove = (model, stand) => {
  const divider = part(model, 'divider'), slide = new Spring(), turn = new Spring();
  const only = (name: string) => { const out: THREE.Mesh<THREE.BufferGeometry, THREE.Material>[] = []; part(model, name).traverse((o) => { if (o instanceof THREE.Mesh) out.push(o); }); return out; };
  // The blocks lie over the crisp picture. Every block is one plain colour, so cutting them off is just moving the corners that stick out.
  const blocks = only('blocky').map((mesh) => {
    const p = mesh.geometry.attributes.position, own = new Float32Array(p.count * 3);
    for (let i = 0; i < p.count; i++) own.set([p.getX(i), p.getY(i), p.getZ(i)], i * 3);
    const at = new THREE.BufferAttribute(own.slice(), 3);
    at.setUsage(THREE.DynamicDrawUsage);
    mesh.geometry.setAttribute('position', at);
    return { mesh, own, at };
  });
  const label = only('video-label');
  for (const m of label) { m.material = m.material.clone(); m.material.transparent = true; }
  let on = false, clock = 0, was = 0;
  const show = (x: number) => {
    divider.position.x = x;
    const seen = THREE.MathUtils.smoothstep(x, -0.17, -0.09); // the VIDEO label is gone before the divider reaches it
    for (const m of label) { m.material.opacity = seen; m.visible = seen > 0; }
    if (x === was) return;
    was = x;
    for (const { mesh, own, at } of blocks) {
      const cut = x ? (x - mesh.position.x) / mesh.scale.x : Infinity;
      for (let i = 0; i < own.length; i += 3) at.array[i] = Math.min(own[i], cut);
      at.needsUpdate = true;
    }
  };
  show(0);
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      clock = on ? clock + dt : 0;
      slide.step(on && clock % 6 < 3.4 ? FAR : 0, 2.8, dt);
      turn.step(on ? -0.18 : 0, 2.2, dt); // this way: the other way the glass flashes white
      const home = !on && [slide.settle(0, 1e-5), turn.settle(0, 1e-4)].every(Boolean);
      show(slide.x);
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- speaker: the woofer pumps to a beat (no sound), and its rubber surround stretches with it

const BEAT = 60 / 80; // seconds; 80 beats a minute
const PUSH = 0.7; // how much of each beat the cone is moving: out and back in one round push, then a short rest
const THROW = 0.005; // metres. Kevan found 10 mm at 112 beats a minute too aggressive (KEV-561)
const FIXED = 0.0615, MOVES_WITH_CONE = 0.0502; // metres from the middle: the surround's two edges

export const speakerMove: MakeMove = (model, stand) => {
  const woofer = part(model, 'woofer'), home0 = woofer.position.z, turn = new Spring();
  const rubber: { at: THREE.BufferAttribute; z: Float32Array; give: Float32Array }[] = [];
  part(model, 'surround').traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    const p = o.geometry.attributes.position, own = new Float32Array(p.count * 3), z = new Float32Array(p.count), give = new Float32Array(p.count);
    for (let i = 0; i < p.count; i++) {
      own.set([p.getX(i), p.getY(i), p.getZ(i)], i * 3);
      z[i] = p.getZ(i);
      const r = Math.hypot(p.getX(i) * o.scale.x + o.position.x, p.getY(i) * o.scale.y + o.position.y);
      give[i] = (1 - THREE.MathUtils.smoothstep(r, MOVES_WITH_CONE, FIXED)) / o.scale.z;
    }
    const at = new THREE.BufferAttribute(own, 3);
    at.setUsage(THREE.DynamicDrawUsage);
    o.geometry.setAttribute('position', at);
    rubber.push({ at, z, give });
  });
  const hold = new Spring();
  let on = false, clock = 0;
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      clock += dt;
      hold.step(on ? 1 : 0, 3, dt); // the first beats grow, the last ones fade
      turn.step(on ? 0.14 : 0, 2, dt); // more side on, so in and out can be seen
      const home = !on && [hold.settle(0, 1e-3), turn.settle(0, 1e-4)].every(Boolean);
      if (home) clock = 0;
      const beat = (clock / BEAT) % 1, x = beat < PUSH ? THROW * hold.x * Math.sin((Math.PI * beat) / PUSH) ** 2 : 0;
      woofer.position.z = home0 + x;
      for (const { at, z, give } of rubber) {
        for (let i = 0; i < z.length; i++) at.array[i * 3 + 2] = z[i] + give[i] * x;
        at.needsUpdate = true;
      }
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- portafilter: ground coffee falls into the empty basket and heaps up over the rim; when you leave, it sinks away again

// Metres, from blender/models/portafilter.py. The row is seen almost level, so only what stands above the rim shows: hence the heap.
const BASKET = 0.0292, BOTTOM = 0.0012, RIM = 0.0268, SLOPE = 0.5, HEAP = 0.0125; // SLOPE: ground coffee piles up at about 27 degrees
const DROP = 0.075, PULL = 0.9; // it falls from this far above the rim, slower than real gravity so it can be seen
const FILL = 3.2; // seconds
const CRUMBS = 90;

/** How high the heap's tip stands above the basket's floor for a share (0 to 1) of all the coffee: first a cone, then the basket fills. */
export function heapTip(share: number) {
  const cone = SLOPE * BASKET, top = RIM + HEAP - BOTTOM, whole = cone / 3 + (top - cone), v = share * whole;
  return v < cone / 3 ? Math.cbrt(v * 3 * cone * cone) : v - cone / 3 + cone;
}

export const portafilterMove: MakeMove = (model, stand) => {
  let seed = 5;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const brown = () => new THREE.Color(0.075, 0.036, 0.018).multiplyScalar(0.65 + 0.8 * rnd());
  const RINGS = 16, ROUND = 56, n = 1 + RINGS * ROUND, at = new Float32Array(n * 3), color = new Float32Array(n * 3), bump = new Float32Array(n), index: number[] = [];
  for (let i = 0; i < n; i++) {
    const r = i ? (BASKET * Math.ceil(i / ROUND)) / RINGS : 0, a = (TAU * ((i - 1) % ROUND)) / ROUND;
    at.set([r * Math.cos(a), 0, r * Math.sin(a)], i * 3);
    brown().toArray(color, i * 3);
    bump[i] = (rnd() - 0.5) * 0.0016;
    if (!i) continue;
    const next = i % ROUND ? i + 1 : i - ROUND + 1;
    if (i <= ROUND) index.push(0, next, i);
    else index.push(i - ROUND, next, i, i - ROUND, next - ROUND, next);
  }
  const g = new THREE.BufferGeometry(), place = new THREE.BufferAttribute(at, 3);
  place.setUsage(THREE.DynamicDrawUsage);
  g.setAttribute('position', place);
  g.setAttribute('color', new THREE.BufferAttribute(color, 3));
  g.setIndex(index);
  const coffee = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, flatShading: true });
  const heap = new THREE.Mesh(g, coffee);
  heap.frustumCulled = false;
  heap.receiveShadow = true;
  const crumbs = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(1), new THREE.MeshStandardMaterial({ roughness: 0.95, flatShading: true }), CRUMBS);
  crumbs.frustumCulled = false;
  // Each crumb: where it lands, its size, and the seconds until it starts falling.
  const grains = Array.from({ length: CRUMBS }, (_, i) => {
    const r = 0.013 * Math.sqrt(rnd()), a = TAU * rnd();
    crumbs.setColorAt(i, brown());
    return { x: r * Math.cos(a), z: r * Math.sin(a), size: 0.0007 + 0.0011 * rnd(), wait: 0, t: -1 };
  });
  model.add(heap, crumbs);

  const full = new Spring(), turn = new Spring(), m = new THREE.Matrix4();
  let on = false, filling = 0;
  const height = (r: number) => Math.max(0, heapTip(full.x) - SLOPE * r);
  const show = () => {
    heap.visible = full.x > 0;
    if (heap.visible) {
      for (let i = 0; i < n; i++) {
        const h = height(Math.hypot(at[i * 3], at[i * 3 + 2]));
        at[i * 3 + 1] = h ? BOTTOM + h + bump[i] * Math.min(1, h / 0.003) : BOTTOM - 0.0004;
      }
      place.needsUpdate = true;
    }
    crumbs.visible = false;
    grains.forEach((c, i) => {
      const y = RIM + DROP - 0.5 * PULL * c.t * c.t, s = c.t < 0 ? 0 : c.size * Math.min(1, c.t / 0.12); // grows out of nothing
      if (s) crumbs.visible = true;
      crumbs.setMatrixAt(i, m.makeScale(s, s, s).setPosition(c.x, y, c.z));
    });
    crumbs.instanceMatrix.needsUpdate = true;
  };
  show();
  return {
    start() { on = true; for (const c of grains) if (c.t < 0) c.wait = 0.15 + 0.45 * rnd(); },
    stop() { on = false; },
    update(dt) {
      let falling = false;
      for (const c of grains) {
        if (c.t < 0) {
          if (on && filling < 0.94 && (c.wait -= dt) <= 0) c.t = 0;
        } else if ((c.t += dt) && RIM + DROP - 0.5 * PULL * c.t * c.t < BOTTOM + height(Math.hypot(c.x, c.z))) { c.t = -1; c.wait = 0.1 * rnd(); }
        if (c.t >= 0) falling = true;
      }
      if (on) {
        if (falling && grains.some((c) => c.t > 0.3) || filling) filling = Math.min(1, filling + dt / FILL);
        full.step(filling, 9, dt);
      } else {
        full.step(0, 3, dt);
        filling = full.x; // comes back from where it is
      }
      turn.step(on ? 0.2 : 0, 2.4, dt);
      const home = !on && !falling && [full.settle(0, 1e-5), turn.settle(0, 1e-4)].every(Boolean);
      if (home) filling = 0;
      show();
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- espresso machine: a shot pours into the glass while the iPad draws its chart and counts; when you leave, the glass empties again

// Metres and seconds of the shot, from blender/models/espresso_machine.py.
const SHOT = 28, YIELD = 36, FIRST_DROP = 5; // the shot on the screen: seconds, grams, and when coffee starts to fall
const POUR = 3.4; // seconds here for the whole shot, so it is done within a turn on phones
const WIPE = 0.35; // seconds for the last shot's lines to fade before the new ones are drawn
const SPOUT = 0.2035, FULL_GLASS = 0.027, CREMA = 0.005; // where it leaves the basket; 36 grams in this glass, foam included
const CELL = 0.005296; // from one figure to the next
const STREAM_ROUND = 14, STREAM_LONG = 30;

/** How full the glass is (0 to 1), `t` seconds into the shot: slow first drops, then steady. */
export function poured(t: number) {
  const x = THREE.MathUtils.clamp((t - FIRST_DROP) / (SHOT - FIRST_DROP), 0, 1), slow = 0.12;
  return x < slow ? (x * x) / (2 * slow) / (1 - slow / 2) : (x - slow / 2) / (1 - slow / 2);
}

/** Four figures with one decimal that can show any number, over the modelled one. Every figure has a cell of its own, so nothing shifts. */
function counter(model: THREE.Object3D, name: string) {
  const own = part(model, name), glyphs = [...'0123456789.'].map((c) => part(model, `figure-${c === '.' ? 'dot' : c}`));
  const places = [0.5, 1.5, 2.25, 3].map((x) => { // the middle of each cell; the dot's is half as wide
    const place = new THREE.Group();
    place.position.copy(own.position);
    place.position.x += (x - 0.5) * CELL;
    for (const g of glyphs) { const copy = g.clone(); copy.position.set(0, 0, 0); place.add(copy); }
    own.parent!.add(place);
    return place;
  });
  return (value: number | undefined) => { // undefined: the modelled one
    own.visible = value === undefined;
    const text = value?.toFixed(1).padStart(4) ?? '';
    places.forEach((place, i) => { place.visible = !own.visible; place.children.forEach((g, k) => { g.visible = '0123456789.'[k] === text[i]; }); });
  };
}

export const espressoMove: MakeMove = (model, stand) => {
  const glass = part(model, 'glass'), chart = part(model, 'chart'), playhead = part(model, 'playhead'), clock = counter(model, 'clock'), grams = counter(model, 'grams');
  const inside = (node: THREE.Object3D) => {
    let mesh!: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;
    node.traverse((o) => { if (o instanceof THREE.Mesh) mesh = o; });
    mesh.material = mesh.material.clone();
    mesh.material.transparent = true;
    return mesh;
  };
  // Time runs to the right, so with the triangles in that order the lines can be drawn bit by bit.
  const lines = inside(chart), head = inside(playhead), g = lines.geometry, x = g.attributes.position, triangles: [number, number[]][] = [];
  for (let i = 0; i < g.index!.count; i += 3) {
    const t = [0, 1, 2].map((k) => g.index!.getX(i + k));
    triangles.push([Math.max(...t.map((v) => x.getX(v))) * lines.scale.x + lines.position.x, t]);
  }
  g.setIndex(triangles.sort((a, b) => a[0] - b[0]).flatMap(([, t]) => t));
  const long = triangles[triangles.length - 1][0], from = playhead.position.x;

  // Coffee and the foam on it: two plain discs, stretched to the level.
  const round = new THREE.CylinderGeometry(1, 0.985, 1, 40).translate(0, 0.5, 0);
  const brew = new THREE.Mesh(round, new THREE.MeshStandardMaterial({ color: new THREE.Color(0.045, 0.016, 0.006), roughness: 0.25 }));
  const foam = new THREE.Mesh(round, new THREE.MeshStandardMaterial({ color: new THREE.Color(0.42, 0.2, 0.07), roughness: 0.6 }));
  // The stream: the drops under the basket draw together into one thread.
  const at = new THREE.BufferAttribute(new Float32Array(STREAM_ROUND * STREAM_LONG * 3), 3), index: number[] = [];
  at.setUsage(THREE.DynamicDrawUsage);
  for (let i = 0; i < STREAM_LONG - 1; i++) for (let k = 0; k < STREAM_ROUND; k++) {
    const a = i * STREAM_ROUND + k, b = i * STREAM_ROUND + ((k + 1) % STREAM_ROUND);
    index.push(a, b, a + STREAM_ROUND, b, b + STREAM_ROUND, a + STREAM_ROUND);
  }
  const thread = new THREE.BufferGeometry(), out = new Float32Array(STREAM_ROUND * STREAM_LONG * 3);
  for (let i = 0; i < STREAM_LONG * STREAM_ROUND; i++) out.set([Math.cos((TAU * (i % STREAM_ROUND)) / STREAM_ROUND), 0, Math.sin((TAU * (i % STREAM_ROUND)) / STREAM_ROUND)], i * 3);
  thread.setAttribute('position', at);
  thread.setAttribute('normal', new THREE.BufferAttribute(out, 3));
  thread.setIndex(index);
  const stream = new THREE.Mesh(thread, new THREE.MeshStandardMaterial({ color: new THREE.Color(0.2, 0.075, 0.02), roughness: 0.3 }));
  stream.frustumCulled = false;
  for (const o of [brew, foam, stream]) { o.position.copy(glass.position); o.castShadow = o.receiveShadow = true; glass.parent!.add(o); }

  const level = new Spring(), flow = new Spring(), turn = new Spring(), mark = new Spring();
  let on = false, drawing = false, shot = SHOT, ink = 1, fallen = 0, time = 0, read = 0;
  const show = () => {
    const x = long * (shot / SHOT); // `chart` starts where the shot does
    let n = triangles.length;
    if (drawing) for (n = 0; n < triangles.length && triangles[n][0] <= x; n++);
    g.setDrawRange(0, n * 3);
    lines.material.opacity = ink;
    playhead.position.x = from + (drawing || mark.x ? x : 0);
    head.material.opacity = mark.x;
    playhead.visible = mark.x > 0;

    const high = level.x * FULL_GLASS, cap = Math.min(CREMA, high * 0.45), wide = 0.0223 + high * 0.02;
    brew.visible = foam.visible = high > 1e-5;
    brew.scale.set(wide, Math.max(1e-6, high - cap), wide);
    foam.position.y = glass.position.y + high - cap;
    foam.scale.set(wide * 1.002, Math.max(1e-6, cap), wide * 1.002);

    stream.visible = flow.x > 0.02 && fallen > 0;
    if (!stream.visible) return;
    const top = SPOUT - glass.position.y, drop = Math.min(fallen, top - Math.max(0.0004, high - 0.0005));
    for (let i = 0; i < STREAM_LONG; i++) {
      const share = i / (STREAM_LONG - 1), d = drop * share ** 1.6, wave = 1 + 0.12 * Math.sin(d * 260 - time * 21);
      const r = flow.x * (0.0016 * wave + 0.0095 * Math.max(0, 1 - d / 0.017) ** 2.2) * (fallen < top ? Math.min(1, (1 - share) * 6 + 0.15) : 1);
      for (let k = 0; k < STREAM_ROUND; k++) at.setXYZ(i * STREAM_ROUND + k, r * out[k * 3], top - d, r * out[k * 3 + 2]);
    }
    at.needsUpdate = true;
  };
  clock(undefined);
  grams(undefined);
  show();
  return {
    start() { on = true; },
    stop() { on = false; },
    update(dt) {
      time += dt;
      if (drawing) {
        shot = Math.min(SHOT, shot + (SHOT / POUR) * (on ? 1 : 3) * dt); // if you leave early, the chart runs on to its end
        if (shot === SHOT && !on) drawing = false;
      } else if (on) {
        ink = Math.max(0, ink - dt / WIPE);
        if (!ink) { drawing = true; shot = 0; ink = 1; read = 0; }
      } else ink = Math.min(1, ink + dt / WIPE);
      const running = drawing && shot < SHOT;
      if (!running) { clock(undefined); grams(undefined); }
      else if ((read -= dt) <= 0) { read = 0.1; clock(shot); grams(YIELD * poured(shot)); }

      const pouring = on && drawing && shot > FIRST_DROP && level.x < 0.97;
      flow.step(pouring ? 1 : 0, pouring ? 8 : 7, dt);
      fallen = flow.x > 0.02 ? fallen + (0.12 + 3 * fallen) * dt : 0; // speeds up as it falls, slower than real so it can be seen
      const aim = on && drawing ? poured(shot) : 0;
      if (aim < level.x || fallen > 0.1) level.step(aim, aim ? 9 : 2.6, dt);
      mark.step(running ? 1 : 0, 9, dt);
      turn.step(on ? 0.1 : 0, 2.2, dt); // no further: the screen would turn grey under the ceiling light
      const home = !on && !drawing && ink === 1 && [level.settle(0, 1e-4), flow.settle(0, 1e-3), mark.settle(0, 1e-3), turn.settle(0, 1e-4)].every(Boolean);
      if (home) time = fallen = 0;
      show();
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- sewing machine: the handwheel spins, and drives the needle and the thread take-up lever as the real shaft does

const STITCHES = 19; // radians a second, 3 stitches: far slower than the real 5,500 a minute, which would only be a blur
const STROKE = 0.0307; // metres the needle bar travels
const SWING = 0.82; // radians the take-up lever does

/** Where needle and lever are for an angle of the shaft: metres below the needle's highest point, and radians below the lever's modelled place.
 *  The lever peaks just after the needle does, sinks slowly, and comes up quickly to pull the stitch tight. */
export function stitch(angle: number) {
  const lever = (t: number) => { const p = t - deg(35); return (SWING * (1 - Math.cos(p - deg(38.5) * ((1 - Math.cos(p)) / 2)))) / 2; };
  return { needle: (STROKE * (1 - Math.cos(angle))) / 2, lever: lever(angle) - lever(0) };
}

export const sewingMove: MakeMove = (model, stand) => {
  const wheel = part(model, 'handwheel'), needle = part(model, 'needle-bar'), lever = part(model, 'take-up'), top = needle.position.y;
  const shaft = new Wheel(), turn = new Spring();
  let on = false;
  return {
    start() { on = true; },
    stop() { if (on) shaft.aim(true); on = false; }, // stops with the needle up
    update(dt) {
      turn.step(on ? -0.2 : 0, 2.2, dt); // brings the handwheel's face round
      let home = !on && turn.settle(0, 1e-4);
      if (on) shaft.run(STITCHES, 1.8, dt);
      else home = shaft.home(STITCHES, dt) && home;
      const now = stitch(shaft.angle % TAU);
      wheel.rotation.x = shaft.angle % TAU; // the top comes toward the operator: counterclockwise from the wheel's side (Juki's manual, p. 14)
      needle.position.y = top - now.needle;
      lever.rotation.x = now.lever;
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- handlebars: on the bike computer the map runs under the rider along the route, over the Fremont Bridge to Gas Works Park, and the speed
//      follows. The bars steer through the route's corners, with a touch of the brakes

// Everything on the map is in the app's own screen pixels, as in blender/maps/fremont.py: 246 across the screen, y down.
const RIDE: [number, number][] = [ // from the rider's place to the end of the route, every 4 pixels
  [63.04, 205.77], [59.69, 203.59], [56.34, 201.41], [53.11, 199.05], [50.16, 196.37], [47.66, 193.25], [45.22, 190.08], [43.24, 186.64], [42.5, 182.74],
  [40.15, 179.68], [39.44, 176.01], [39.44, 172.01], [39.46, 168.01], [39.56, 164.01], [39.57, 160.01], [39.56, 156.01], [39.55, 152.01], [39.54, 148.01],
  [39.53, 144.01], [39.51, 140.01], [39.98, 136.62], [43.88, 137.49], [47.79, 138.35], [51.69, 139.23], [55.59, 140.12], [59.49, 141.02], [63.39, 141.91],
  [67.3, 142.7], [71.2, 143.6], [75.1, 144.49], [79, 145.38], [82.9, 146.25], [86.81, 147.09], [90.73, 147.93], [94.64, 148.77], [98.54, 149.64],
  [102.44, 150.53], [106.34, 151.41], [110.24, 152.29], [114.15, 153.16], [118.05, 154.03], [118.62, 157.51], [119.66, 160.72], [123.45, 161.99], [127.35, 162.87],
  [131.25, 163.75], [135.15, 164.63], [139.03, 165.64], [142.84, 166.82], [146.49, 168.46], [150.05, 170.28], [153.4, 172.46], [156.56, 174.91], [159.7, 177.38],
  [162.81, 179.9], [166.45, 181.53], [170.36, 182.26], [174.36, 182.35], [178.36, 182.37], [182.36, 182.42], [186.36, 182.47], [190.36, 182.52], [194.36, 182.55],
  [198.36, 182.56], [202.36, 182.58], [206.36, 182.59], [210.36, 182.58], [214.36, 182.57],
];
const PIXEL_X = 0.048 / 246, PIXEL_Y = 0.079 / 405; // metres
const MAP_EDGE = [0, 78, 246, 268]; // left, top, right, bottom
const FAR_SCALE = 0.4; // how much smaller than life `map-far` is stored
const PACE = 30; // pixels a second, about 25 times as fast as a bike
// Millimetres from each character's start to the next one's, printed by blender/models/bike_computer.py.
const ADVANCE: Record<string, number> = { 0: 7.051, 1: 4.379, 2: 6.927, 3: 6.68, 4: 7.484, 5: 6.667, 6: 6.643, 7: 6.136, 8: 6.692, 9: 6.568, '.': 3.34 };
const SHOWN = 28.4; // km/h, as modelled
const STEER = 0.24, SQUEEZE = 0.11; // radians the bars and the brake levers turn at most

export const handlebarsMove: MakeMove = (model, stand) => {
  const levers = [part(model, 'lever-left'), part(model, 'lever-right')];
  // Below, the computer's own frame: it lies flat on its back there, and the node `computer` tips it onto the bars.
  const near = part(model, 'map'), far = part(model, 'map-far'), rider = part(model, 'rider'), speed = part(model, 'speed');
  // Which way the route runs at each point, evened out over its neighbours and never jumping a whole turn.
  const step = 4, end = (RIDE.length - 1) * step;
  const bend = RIDE.map((_, i) => { const a = RIDE[Math.max(0, i - 2)], b = RIDE[Math.min(RIDE.length - 1, i + 2)]; return Math.atan2(b[1] - a[1], b[0] - a[0]); });
  for (let i = 1; i < bend.length; i++) bend[i] -= TAU * Math.round((bend[i] - bend[i - 1]) / TAU);
  const along = (s: number, f: (i: number) => number) => { const i = Math.min(RIDE.length - 2, Math.floor(s / step)), t = s / step - i; return f(i) * (1 - t) + f(i + 1) * t; };

  // The wide map is cut off at the edges of the map's place on the screen.
  const middle = far.position.clone(), [rx, ry] = RIDE[0], edge = new THREE.Vector4(
    middle.x + (MAP_EDGE[0] - rx) * PIXEL_X, middle.z + (MAP_EDGE[1] - ry) * PIXEL_Y, middle.x + (MAP_EDGE[2] - rx) * PIXEL_X, middle.z + (MAP_EDGE[3] - ry) * PIXEL_Y);
  far.scale.set(1 / FAR_SCALE, 1, 1 / FAR_SCALE);
  const sheets: { inFar: THREE.Matrix4; at: THREE.Matrix4 }[] = [];
  far.updateWorldMatrix(true, true);
  const toFar = far.matrixWorld.clone().invert();
  far.traverse((o) => {
    if (!(o instanceof THREE.Mesh)) return;
    const material = (o.material as THREE.MeshStandardMaterial).clone(), at = new THREE.Matrix4();
    material.onBeforeCompile = (shader) => {
      Object.assign(shader.uniforms, { mapAt: { value: at }, mapEdge: { value: edge } });
      shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\nuniform mat4 mapAt;\nvarying vec2 vMap;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvMap = (mapAt * vec4(position, 1.0)).xz;');
      shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec4 mapEdge;\nvarying vec2 vMap;')
        .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif (any(lessThan(vMap, mapEdge.xy)) || any(greaterThan(vMap, mapEdge.zw))) discard;');
    };
    material.customProgramCacheKey = () => 'map';
    o.material = material;
    o.castShadow = false; // its shadow wouldn't be cut off
    o.frustumCulled = false;
    sheets.push({ inFar: toFar.clone().multiply(o.matrixWorld), at });
  });

  // The speed: one copy of every digit for each place, showing one at a time.
  const glyphs = [...'0123456789.'].map((c) => part(model, `speed-${c === '.' ? 'dot' : c}`));
  const places = Array.from({ length: 4 }, () => {
    const place = new THREE.Group();
    place.position.copy(speed.position);
    for (const g of glyphs) { const copy = g.clone(); copy.position.set(0, 0, 0); place.add(copy); }
    speed.parent!.add(place);
    return place;
  });
  const write = (text: string) => {
    let x = 0;
    places.forEach((place, i) => {
      place.children.forEach((g, k) => { g.visible = '0123456789.'[k] === text[i]; });
      place.position.x = speed.position.x + x / 1000;
      x += ADVANCE[text[i]] ?? 0;
    });
  };

  const steer = new Spring(), brake = new Spring(), kmh = new Spring(), ride = new Spring(); // ride: pixels along the route
  let on = false, clock = 0, read = 0;
  kmh.x = SHOWN;
  const show = (moving: boolean) => {
    near.visible = speed.visible = !moving;
    far.visible = moving;
    for (const p of places) p.visible = moving;
    const s = THREE.MathUtils.clamp(ride.x, 0, end);
    far.position.set(middle.x - (along(s, (i) => RIDE[i][0]) - rx) * PIXEL_X, middle.y, middle.z - (along(s, (i) => RIDE[i][1]) - ry) * PIXEL_Y);
    rider.rotation.y = bend[0] - along(s, (i) => bend[i]);
    far.updateMatrix();
    for (const { inFar, at } of sheets) at.multiplyMatrices(far.matrix, inFar);
  };
  write(SHOWN.toFixed(1));
  show(false);
  return {
    start() { on = true; clock = 0; },
    stop() { on = false; },
    update(dt) {
      clock += dt;
      let aim = 0, slow = 0; // where the bars should point, and how hard to brake
      if (on) {
        const s = Math.min(ride.x, end), corner = Math.abs(along(Math.min(end, s + 14), (i) => bend[i]) - along(s, (i) => bend[i]));
        const want = PACE * (1 - 0.55 * Math.min(1, corner / 0.9)) * THREE.MathUtils.clamp((end - s) / 22, 0, 1); // brakes for corners, and stops at the park
        const v = want + (ride.v - want) * Math.exp(-3 * dt);
        slow = THREE.MathUtils.clamp(((ride.v - want) / PACE) * 3.5, 0, 1);
        ride.x = Math.min(end, ride.x + ((ride.v + v) / 2) * dt);
        ride.v = v;
        const going = ride.v / PACE;
        // Into the corner that is coming, and back out of it. On the map a growing angle is a right turn; seen from above, the bars then turn clockwise.
        const ahead = along(Math.min(end, s + 16), (i) => bend[i]) - along(Math.max(0, s - 6), (i) => bend[i]);
        aim = -STEER * Math.tanh(ahead * 1.3) * Math.min(1, going * 2) + 0.025 * going * Math.sin(clock * 1.7);
        if (clock > 0.6) kmh.step(going < 0.02 ? 0 : 30.6 * going + 1.7 * Math.sin(clock * 1.3) * going, 5, dt);
      } else {
        ride.step(0, 2.6, dt);
        kmh.step(SHOWN, 3, dt);
      }
      steer.step(aim, on ? 4 : 2.4, dt);
      brake.step(slow, 7, dt);
      const home = !on && [ride.settle(0, 0.02), steer.settle(0, 1e-4), brake.settle(0, 1e-3), kmh.settle(SHOWN, 0.02)].every(Boolean);
      if (home || (read -= dt) <= 0) { read = 0.4; write(Math.max(0, kmh.x).toFixed(1)); } // a new number now and then, like the real one
      show(!home);
      for (const lever of levers) lever.rotation.x = -SQUEEZE * brake.x; // toward the bar
      stand.rotation.y = steer.x;
      return !home;
    },
  };
};

// ---- shears: one slow snip. They stand on their handles, so they sink a little as the handles spread, and stay on the line

const GAPE = 0.3; // radians each half opens

export const shearsMove: MakeMove = (model, stand) => {
  const over = part(model, 'over'), under = part(model, 'under'), open = new Spring(), turn = new Spring(), at0 = model.position.clone();
  // How low they reach for each angle, measured on the model itself. `up` is the row's up, seen from the model.
  model.updateWorldMatrix(true, true);
  const up = new THREE.Vector3(0, 1, 0).applyQuaternion(model.getWorldQuaternion(new THREE.Quaternion()).invert()), p = new THREE.Vector3(), axis = new THREE.Vector3(0, 1, 0);
  const toModel = model.matrixWorld.clone().invert(), halves = [over, under].map((half) => {
    const points: THREE.Vector3[] = [], m = new THREE.Matrix4();
    half.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const q = o.geometry.attributes.position;
      m.multiplyMatrices(toModel, o.matrixWorld);
      for (let i = 0; i < q.count; i += 3) points.push(new THREE.Vector3().fromBufferAttribute(q, i).applyMatrix4(m));
    });
    const least = Math.min(...points.map((v) => v.dot(up)));
    return points.filter((v) => v.dot(up) < least + 0.035); // only the ends of the handles can touch the line
  });
  const STEPS = 24, low = Array.from({ length: STEPS + 1 }, (_, k) => Math.min(...halves.map((points, h) => {
    const a = ((h ? -1 : 1) * GAPE * k) / STEPS;
    return points.reduce((least, v) => Math.min(least, p.copy(v).applyAxisAngle(axis, a).dot(up)), Infinity);
  })));
  let on = false, clock = 0;
  return {
    start() { if (!on) clock = 0; on = true; },
    stop() { on = false; },
    update(dt) {
      clock += dt;
      open.step(on && clock < 1.5 ? 1 : 0, on && clock < 1.5 ? 3.4 : 2.8, dt);
      turn.step(on ? 0.2 : 0, 2.4, dt);
      const home = !on && [open.settle(0, 1e-4), turn.settle(0, 1e-4)].every(Boolean);
      over.rotation.y = GAPE * open.x;
      under.rotation.y = -GAPE * open.x;
      const k = THREE.MathUtils.clamp(open.x, 0, 1) * STEPS, i = Math.min(STEPS - 1, Math.floor(k));
      model.position.copy(at0).addScaledVector(up, low[0] - THREE.MathUtils.lerp(low[i], low[i + 1], k - i)); // the model isn't turned inside its holder, so its up is the holder's
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

// ---- Raspberry Pi: the cooler's fan spins up, and the status and network lights flicker. The board turns so the network socket's lights show

// [material, colour, how often it changes a second, how much of the time it is lit]. Which of the socket's lights does what on a Pi 5 isn't documented; this is a guess.
const LAMPS: [string, THREE.Color, number, number][] = [
  ['ledlens', new THREE.Color(0.12, 1, 0.2), 9, 0.6], ['green', new THREE.Color(0.12, 1, 0.2), 5, 0.85], ['amber', new THREE.Color(1, 0.5, 0.05), 11, 0.5],
];
const FAN = 24; // radians a second

export const piMove: MakeMove = (model, stand) => {
  const rotor = part(model, 'rotor'), wheel = new Wheel(), power = new Spring(), turn = new Spring(), p = new THREE.Vector3();
  model.updateWorldMatrix(true, true);
  const toModel = model.matrixWorld.clone().invert(), round = falloff(64, true);
  const lamps = LAMPS.map(([name, color, rate, share], n) => {
    let lamp!: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;
    model.traverse((o) => { if (o instanceof THREE.Mesh && o.material.name === name) lamp = o; });
    lamp.material = lamp.material.clone();
    lamp.material.emissive.copy(color);
    lamp.material.emissiveIntensity = 0;
    const box = new THREE.Box3(), points = lamp.geometry.attributes.position, m = toModel.clone().multiply(lamp.matrixWorld);
    for (let i = 0; i < points.count; i++) box.expandByPoint(p.fromBufferAttribute(points, i).applyMatrix4(m));
    const shine = new THREE.Sprite(new THREE.SpriteMaterial({ map: round, color, transparent: true, opacity: 0, depthWrite: false }));
    box.getCenter(shine.position).add(n ? p.set(0.0025, 0.002, 0) : p.set(0, 0.002, 0));
    shine.scale.setScalar(n ? 0.011 : 0.013);
    shine.visible = false;
    model.add(shine);
    return { lamp, shine, rate, share, n, lit: 0 };
  });
  let on = false, clock = 0;
  return {
    start() { on = true; },
    stop() { if (on) wheel.aim(true); on = false; },
    update(dt) {
      clock += dt;
      turn.step(on ? -0.28 : 0, 2.4, dt);
      power.step(on ? 1 : 0, 5, dt);
      let home = !on && [turn.settle(0, 1e-4), power.settle(0, 1e-3)].every(Boolean);
      if (on) wheel.run(FAN, 1.6, dt);
      else home = wheel.home(FAN, dt) && home;
      if (home) clock = 0;
      for (const l of lamps) {
        const dice = Math.sin(Math.floor(clock * l.rate) * 127.1 + l.n * 311.7) * 43758.5453, want = dice - Math.floor(dice) < l.share ? 1 : 0.12;
        l.lit = home ? 0 : want + (l.lit - want) * Math.exp(-35 * dt);
        l.lamp.material.emissiveIntensity = l.lit * power.x;
        l.shine.material.opacity = 0.9 * l.lit * power.x;
        l.shine.visible = l.shine.material.opacity > 0;
      }
      rotor.rotation.y = wheel.angle % TAU; // its blades lean back, so they trail
      stand.rotation.y = turn.x;
      return !home;
    },
  };
};

/** By the model's name in models.ts. */
// ---- mini rack: the lights come on and flicker, the fans spin up, the two computers breathe, and pixel Zoë and Polly go for a walk
//      across the LED panel. They always walk on until they are back where they stood

const PANEL_Y = 0.33315, LIGHT = 0.0022; // metres: the panel's middle, and from one of its lights to the next, both from blender/models/mini_rack.py
const TROT = 24, HURRY = 46; // lights a second
const LAMP_KINDS: [string, THREE.Color][] = [
  ['lamps-link-green', new THREE.Color(0.1, 1.5, 0.3)], ['lamps-busy-amber', new THREE.Color(1.9, 0.75, 0.06)],
  ['lamps-steady-green', new THREE.Color(0.1, 1.5, 0.3)], ['lamps-breathe-white', new THREE.Color(1.5, 1.6, 1.8)],
];
/** The same "random" number between 0 and 1 every time for the same two whole numbers. */
const chance = (a: number, b: number) => { const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return v - Math.floor(v); };

export const rackMove: MakeMove = (model, stand) => {
  model.updateWorldMatrix(true, true);
  const toModel = model.matrixWorld.clone().invert(), p = new THREE.Vector3(), c = new THREE.Color();
  /** Every mesh of a part, with its colours free to change: `find` says which light a point (in the model's frame) belongs to. */
  const colored = (name: string, find: (p: THREE.Vector3) => number) => {
    const out: { mesh: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>; rest: THREE.BufferAttribute; live: THREE.BufferAttribute; light: number[] }[] = [];
    part(model, name).traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      o.geometry = o.geometry.clone();
      o.material = o.material.clone();
      const at = toModel.clone().multiply(o.matrixWorld), q = o.geometry.attributes.position, rest = o.geometry.attributes.color as THREE.BufferAttribute;
      const live = new THREE.BufferAttribute(new Float32Array(q.count * 3), 3), light: number[] = [];
      live.setUsage(THREE.DynamicDrawUsage);
      for (let i = 0; i < q.count; i++) light.push(find(p.fromBufferAttribute(q, i).applyMatrix4(at)));
      out.push({ mesh: o, rest, live, light });
    });
    return out;
  };

  const screen = colored('screen', ({ x, y }) => Math.round((ROWS - 1) / 2 - (y - PANEL_Y) / LIGHT) * COLS + Math.round(x / LIGHT + (COLS - 1) / 2));
  const shades = new Map<string, THREE.Color>();
  let drawn = -1;
  const draw = (lights: number) => { // the picture only changes when the dogs have moved on by a whole light
    if (Math.floor(lights) === drawn) return;
    drawn = Math.floor(lights);
    const picture = panel(drawn).map((hex) => shades.get(hex) ?? shades.set(hex, new THREE.Color(hex)).get(hex)!);
    for (const { live, light } of screen) {
      light.forEach((n, i) => { const { r, g, b } = picture[n]; live.setXYZ(i, r, g, b); });
      live.needsUpdate = true;
    }
  };

  // The little lights: each has its own middle, brightness, and pace. All their glows together are one more thing to draw.
  const lamps: { at: THREE.Vector3; kind: number; lit: number }[] = [];
  const groups = LAMP_KINDS.map(([name], kind) => colored(name, (q) => {
    let n = lamps.findIndex((l) => l.kind === kind && l.at.distanceTo(q) < 0.0095);
    if (n < 0) n = lamps.push({ at: q.clone(), kind, lit: 0 }) - 1;
    return n;
  })).flat();
  const reach = lamps.map(() => new THREE.Box3());
  for (const { mesh, light } of groups) {
    const at = toModel.clone().multiply(mesh.matrixWorld);
    light.forEach((n, i) => reach[n].expandByPoint(p.fromBufferAttribute(mesh.geometry.attributes.position, i).applyMatrix4(at)));
  }
  const corners: number[] = [], uv: number[] = [], index: number[] = [];
  lamps.forEach((l, n) => {
    reach[n].getCenter(l.at);
    const r = l.kind === 3 ? 0.013 : 0.0085;
    for (const [x, y] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { corners.push(l.at.x + x * r, l.at.y + y * r, l.at.z + 0.0015); uv.push((x + 1) / 2, (y + 1) / 2); }
    index.push(...[0, 1, 2, 0, 2, 3].map((k) => n * 4 + k));
  });
  const glow = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ map: falloff(64, true), vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  const glowColor = new THREE.Float32BufferAttribute(new Float32Array(lamps.length * 12), 3);
  glow.geometry.setAttribute('position', new THREE.Float32BufferAttribute(corners, 3));
  glow.geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  glow.geometry.setAttribute('color', glowColor);
  glow.geometry.setIndex(index);
  glow.name = 'glow';
  glow.visible = false;
  model.add(glow);
  const unlit = groups.map(({ rest }) => new THREE.Color().fromBufferAttribute(rest, 0));

  const fans = [part(model, 'fan-left'), part(model, 'fan-right')].map((node) => ({ node, wheel: new Wheel() }));
  const power = new Spring(), bright = new Spring(), walk = new Spring(), turn = new Spring(); // walk: its speed is the dogs' pace
  let on = false, clock = 0, gone = 0, target = 0, awake = false; // gone: lights walked since they stood still
  /** Swaps the modelled colours for ones that can change, and back. */
  const wake = (yes: boolean) => {
    if (yes === awake) return;
    awake = yes;
    for (const { mesh, rest, live } of [...screen, ...groups]) mesh.geometry.setAttribute('color', yes ? live : rest);
    glow.visible = yes;
  };
  return {
    start() { on = true; },
    stop() {
      if (on) { for (const f of fans) f.wheel.aim(true); target = Math.ceil((gone + 3) / LAP) * LAP; }
      on = false;
    },
    update(dt) {
      clock += dt;
      wake(true);
      turn.step(on ? 0.1 : 0, 2.2, dt);
      power.step(on ? 1 : 0, on ? 3 : 2.4, dt);
      const left = target - gone;
      walk.step(on ? TROT : THREE.MathUtils.clamp(left * 2.4, 6, HURRY), 4, dt);
      gone = on ? gone + walk.x * dt : Math.min(target, gone + walk.x * dt);
      const there = !on && gone >= target;
      bright.step(on || !there ? 1 : 0, 4, dt);
      draw(gone);
      for (const { mesh } of screen) mesh.material.color.setScalar(1 + 0.9 * bright.x);

      lamps.forEach((l, n) => {
        const pace = 5 + 9 * chance(n, 1), beat = Math.floor(clock * pace + n); // each flickers at a pace of its own
        const want = l.kind === 1 ? (chance(beat, n) < 0.55 ? 1 : 0.08) : l.kind === 3 ? 0.55 - 0.45 * Math.cos(clock * 1.9 + n * 1.3) : 1;
        l.lit += (want - l.lit) * (1 - Math.exp(-dt * (l.kind === 1 ? 40 : 6)));
        c.copy(LAMP_KINDS[l.kind][1]).multiplyScalar(l.lit * power.x * 0.4);
        for (let k = 0; k < 4; k++) glowColor.setXYZ(n * 4 + k, c.r, c.g, c.b);
      });
      glowColor.needsUpdate = true;
      groups.forEach(({ live, light }, g) => {
        light.forEach((n, i) => { const l = lamps[n]; c.copy(unlit[g]).lerp(LAMP_KINDS[l.kind][1], THREE.MathUtils.clamp(l.lit * power.x, 0, 1)); live.setXYZ(i, c.r, c.g, c.b); });
        live.needsUpdate = true;
      });

      let home = there && [power.settle(0, 1e-3), bright.settle(0, 1e-3), turn.settle(0, 1e-4)].every(Boolean);
      fans.forEach(({ node, wheel }, n) => {
        if (on) wheel.run(n ? 9.4 : 8.6, 1.5, dt);
        else home = wheel.home(9, dt) && home;
        node.rotation.z = -(wheel.angle % TAU);
      });
      stand.rotation.y = turn.x;
      if (home) {
        clock = gone = target = walk.x = walk.v = 0;
        drawn = -1;
        for (const l of lamps) l.lit = 0;
        for (const { mesh } of screen) mesh.material.color.setScalar(1);
        wake(false);
      }
      return !home;
    },
  };
};

export const OBJECT_MOVES: Record<string, MakeMove> = {
  slate: slateMove, drone: droneMove, 'telephoto lens': telephotoMove, 'cinema camera': cinemaMove, 'still camera': stillMove, 'plasma light': plasmaMove,
  headset: headsetMove, phone: phoneMove, terminal: terminalMove, clipboard: clipboardMove, 'laser scanner': scannerMove, monitor: monitorMove,
  speaker: speakerMove, 'espresso machine': espressoMove, portafilter: portafilterMove, 'sewing machine': sewingMove, handlebars: handlebarsMove, 'mini rack': rackMove, shears: shearsMove, 'pi board': piMove,
};
