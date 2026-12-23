// What each object does on the Projects rows (KEV-557): one signature move, plus a slight turn on its
// vertical axis. No layout in here. The row gives a move the loaded model and the group it stands in, then
// calls start(), stop(), and update(seconds) until it returns false (= exactly at rest, nothing to draw).
// Same shape as Move and MakeMove in moves.ts, the layout's side of it (KEV-555).
//
// Nothing jumps: every moving value is a Spring, which carries its speed along when its target changes, so
// starting or stopping halfway through is as smooth as at the ends.
import * as THREE from 'three';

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

/** By the model's name in models.ts. */
export const OBJECT_MOVES: Record<string, MakeMove> = {
  slate: slateMove, drone: droneMove, 'telephoto lens': telephotoMove, 'cinema camera': cinemaMove, 'still camera': stillMove, 'plasma light': plasmaMove,
  headset: headsetMove, phone: phoneMove, terminal: terminalMove, clipboard: clipboardMove, 'laser scanner': scannerMove, monitor: monitorMove,
};
