// The Projects rows (KEV-555): real gear standing side by side on the row's bottom line, in front of the
// group's name in giant outlined letters (the letters are plain HTML, see src/pages/projects/index.astro).
// Pieces drop in once, left to right, when the row scrolls into view. After that a piece moves only while
// the pointer is on it (each one's move is in moves.ts), and nothing draws in between. Phones and tablets
// have no pointer, so there the pieces take turns while the row is on screen.
//
// This file never touches the page, so it can run in a background worker, where getting the 3D ready can't freeze
// scrolling and taps (KEV-558). row-host.ts is the page's side: it reports sizes, scrolling, and the pointer.
//
// One 3D renderer serves all three rows and copies its picture into each row's own flat canvas. So the
// reflections and materials are prepared once, and phones hold one 3D context instead of three.
//
// World units: 1 = 100 CSS pixels. x runs along the row, y is up from the line, z = 0 is the front edge.
import * as THREE from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import * as M from './models';
import { MOVES, type Move } from './moves';
import { takeTurns, TURNS } from './take-turns';
import { tuned, type Tune } from './tune';

const UP = Math.PI / 2; // tips something that lies flat up onto its edge
const PX = 100;
const PAD = 16; // CSS pixels the canvas reaches past each end of the row, so edges and shadows aren't cut
const MAX_SCALE = 5.3; // world units per metre; every piece in a row is true to size next to the others
const SHARE = 0.45; // on narrower windows the gear shrinks with the row, so it never outgrows the letters
const SHARES: Record<string, number> = { tinker: 0.33 }; // Tinker's word fills the row, so its gear stays below the T's crossbar
const ALONE = 4.2; // the same for a piece standing alone over its project on Tinker's page: one scale for all of them, so they stay true to size
const GAP = 0.06; // least space between pieces
const FALL = 0.45, LAND = 0.5, STAGGER = 0.11; // seconds: the drop, the bounce, and the wait between pieces

interface Piece extends Tune {
  model: M.ModelDef;
  yaw?: number;
  pitch?: number;
  /** Turn before tipping up, instead of after. */
  turnFirst?: boolean;
  /** Also shown on phones and at the top of the group's own page, where only three fit. */
  phone?: boolean;
  /** Where its middle stands, as a share of the row's width. Without it, pieces are spaced evenly. Not used on phones. */
  at?: number;
}

// To try other angles, places, speeds, and turns: /dev/rows on the dev server (KEV-560).
// Left to right. A piece at the end of a row points into it, never off the page (Kevan). Build and Film end before the row does, so their tallest piece stands at the right, clear of the letters.
const ROWS: Record<string, Piece[]> = {
  build: [
    { model: M.HEADSET, yaw: 0.35, phone: true },
    { model: M.PHONE, yaw: 0.15, pitch: UP },
    { model: M.TERMINAL, yaw: 0.3, phone: true },
    { model: M.CLIPBOARD, pitch: UP },
    { model: M.SCANNER, yaw: 0.25 },
    { model: M.MONITOR, yaw: -0.12, phone: true },
  ],
  film: [ // angles and places picked by Kevan with the sliders (KEV-560)
    { model: M.TELEPHOTO, yaw: 0.611 },
    { model: M.CINEMA_CAMERA, yaw: 1.03, phone: true },
    { model: M.STILL_CAMERA, yaw: 0.035, phone: true, at: 0.418 },
    { model: M.SLATE, pitch: UP, at: 0.531 },
    { model: M.DRONE, yaw: -0.489, at: 0.715 },
    { model: M.PLASMA_LIGHT, yaw: -0.366, phone: true, at: 0.887 },
  ],
  // The word is as wide as the row, so each piece has a letter to stand at: the two tall ones under the T's crossbar and at the k,
  // whose stem rises above it, the low ones at the letters in between.
  tinker: [
    { model: M.ESPRESSO_MACHINE, yaw: 0.36, phone: true, at: 0.108 },
    { model: M.SEWING_MACHINE, phone: true, at: 0.334 },
    { model: M.MINI_RACK, yaw: -0.3, at: 0.572 },
    { model: M.HANDLEBARS, yaw: 0.36, phone: true, at: 0.765 }, // this way round: the other way its screen catches the light and turns white
    { model: M.SPEAKER, yaw: -0.5, at: 0.944 },
  ],
};

// Shown only alone, over its project on Tinker's own page, and never in the row (KEV-573).
const EXTRA: Record<string, Piece[]> = {
  tinker: [{ model: M.CARDBOARD_BOX, yaw: -0.7 }], // her end and the long side both in view
};

/** Height above the line after landing: a bounce, then a smaller one. */
const landBounce = (s: number) => (s < 0.58 ? 0.2 * Math.sin((Math.PI * s) / 0.58) : 0.07 * Math.sin((Math.PI * (s - 0.58)) / 0.42));

/** What a row needs to know about the page around it. Sizes are in CSS pixels. */
export interface View {
  width: number;
  height: number;
  dpr: number;
  /** Narrower than the page's phone breakpoint: only three pieces fit. */
  phone: boolean;
}
export interface RowOptions {
  /** This one piece of the row alone, by its model's name, in the middle of the canvas and faded in (Tinker's own page, KEV-567). */
  only?: string;
  /** The small row at the top of a group's own page (KEV-567). Always the three phone pieces, as wide as the canvas allows, faded in instead of dropped. */
  few?: boolean;
  /** Less motion asked for: nothing drops and nothing plays. */
  still: boolean;
  /** No mouse: the pieces take turns. */
  touch: boolean;
  /** A phone or tablet: smaller pictures. */
  mobile: boolean;
}
/** How the page steers a row once it is ready. Everything here also crosses to the worker as a message. */
export interface Row {
  /** The page around it changed size. */
  view(v: View): void;
  /** How much of the row is on screen, 0 to 1. */
  seen(on: boolean, share: number): void;
  /** The whole tab is hidden, or back. */
  hidden(yes: boolean): void;
  /** The mouse, from the row's left end and up from its line, or nothing when it left. */
  point(x?: number, y?: number): void;
}
type Canvas = HTMLCanvasElement | OffscreenCanvas;

/** The renderer every row shares. */
async function makeStudio(mobile: boolean) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, canvas: typeof document === 'undefined' ? new OffscreenCanvas(1, 1) : undefined });
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.setPixelRatio(1); // sizes below are in real pixels
  await M.breathe();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const env = pmrem.fromScene(room, 0.03).texture;
  room.dispose();
  pmrem.dispose();
  await M.breathe();

  // Print and edges thinner than a pixel flash as they move. Drawing at exactly twice the size and shrinking
  // it removes about two thirds of that (KEV-553). Slow computers fall back to the normal size, see judge().
  let sharp = true, frames = 0, slow = 0;
  const size = new THREE.Vector2();
  return {
    renderer, env, mobile,
    ratio: (dpr: number) => Math.min(dpr, mobile ? 1.5 : 2),
    /** Draws a scene and copies it into a row's canvas, which is `across` CSS pixels wide. */
    draw(scene: THREE.Scene, camera: THREE.Camera, out: CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D, across: number) {
      const { width, height } = out.canvas;
      const w = width * (sharp ? 2 : 1), h = height * (sharp ? 2 : 1);
      renderer.getSize(size);
      // Only ever grows: resizing between rows on every frame would be slow.
      if (size.x < w || size.y < h) { size.set(Math.max(size.x, w), Math.max(size.y, h)); renderer.setSize(size.x, size.y, false); }
      renderer.setViewport(0, 0, w, h);
      renderer.setScissor(0, 0, w, h);
      renderer.setScissorTest(true);
      renderer.render(scene, camera);
      out.clearRect(0, 0, width, height);
      out.drawImage(renderer.domElement, 0, size.y - h, w, h, 0, 0, width, height);
      // The last piece's shadow runs past the end of the row: fade it out there instead of cutting it off.
      const edge = PAD * (across ? width / across : 1), fade = out.createLinearGradient(width - edge, 0, width, 0);
      fade.addColorStop(0, 'transparent');
      fade.addColorStop(1, 'black');
      out.globalCompositeOperation = 'destination-out';
      out.fillStyle = fade;
      out.fillRect(width - edge, 0, edge, height);
      out.globalCompositeOperation = 'source-over';
    },
    /** Takes the time between two moving frames. Judges 30 at a time: mostly under 45 a second = too slow. */
    judge(ms: number) {
      if (!sharp || ++frames <= 10) return;
      if (ms > 22) slow++;
      if (frames < 40) return;
      if (slow > 15) { sharp = false; renderer.setSize(1, 1, false); }
      frames = 10;
      slow = 0;
    },
  };
}
/** What /dev/rows can read and change in a row. Dev server only. */
export interface RowTune {
  still: boolean;
  turns: typeof TURNS;
  /** The pieces on screen as they stand now; `at` is a share of the row's width. */
  pieces(): (Required<Tune> & { name: string; yaw: number; at: number })[];
  /** Every piece's settings as written in ROWS. */
  own(): (Tune & { name: string; yaw?: number; at?: number })[];
  set(name: string, values: Tune & { yaw?: number; at?: number }): void;
  /** A piece's name: it plays until told otherwise. 'turns': they take turns, as on phones. Nothing: all rest. */
  play(what?: string): void;
}

let studio: ReturnType<typeof makeStudio> | undefined;

/** Turns a piece to its resting angle. */
const face = (p: Piece, inner: THREE.Object3D) => inner.rotation.set(p.pitch ?? 0, p.yaw ?? 0, 0, p.turnFirst ? 'XYZ' : 'YXZ');
/** Puts a piece's middle over its place, its underside on the line, and its front edge at z = 0. `b`: its box before that. */
function settle(inner: THREE.Object3D, stand: THREE.Object3D, b: THREE.Box3) {
  const w = b.max.x - b.min.x, h = b.max.y - b.min.y, d = b.max.z - b.min.z;
  inner.position.set(-(b.min.x + b.max.x) / 2, -b.min.y, -(b.min.z + b.max.z) / 2);
  stand.position.z = -d / 2;
  return { w, h, d };
}
/** Every corner of a model, before it is turned. */
function corners(inner: THREE.Object3D) {
  const out: THREE.Vector3[] = [];
  inner.updateWorldMatrix(false, true);
  inner.traverse((o) => {
    if (o instanceof THREE.Mesh) for (let i = 0; i < o.geometry.attributes.position.count; i++) out.push(o.getVertexPosition(i, new THREE.Vector3()).applyMatrix4(o.matrixWorld));
  });
  return out;
}

interface Item { group: THREE.Group; w: number; h: number; d: number; move?: Move; moving: boolean }

/** Starts one row. Resolves once it is drawn and ready to drop in. */
export async function startLineup(canvas: Canvas, name: string, opts: RowOptions, view: View): Promise<Row> {
  const { only, still } = opts;
  const pieces = only ? [...ROWS[name], ...(EXTRA[name] ?? [])].filter((p) => p.model.name === only) : ROWS[name];
  if (!pieces.length) throw new Error(`No ${only} in the ${name} row.`);
  const three = () => !only && (opts.few || view.phone);
  const { renderer, env, mobile, ratio, draw, judge } = await (studio ??= makeStudio(opts.mobile));
  const out = canvas.getContext('2d') as CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;

  const scene = new THREE.Scene();
  scene.environment = env;
  scene.environmentIntensity = 0.75;
  const camera = new THREE.OrthographicCamera();
  const sun = new THREE.DirectionalLight(0xffffff, 2.6);
  sun.castShadow = true;
  sun.shadow.normalBias = 0.02;
  sun.shadow.mapSize.set(mobile ? 2048 : 4096, mobile ? 1024 : 2048);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.ShadowMaterial({ opacity: 0.32 }));
  floor.rotation.x = -UP;
  floor.receiveShadow = true;
  scene.add(sun, sun.target, new THREE.AmbientLight(0xffffff, 0.3), floor);

  // Pieces are loaded the first time they're needed, so phones download only their three.
  const items = new Map<Piece, Item>();
  const points = new Map<Piece, THREE.Vector3[]>(); // dev only, for /dev/rows: each model's own shape, to measure it again at another angle
  const shown = () => pieces.filter((p) => !three() || p.phone);
  async function load() {
    const need = shown().filter((p) => !items.has(p));
    const models = await M.loadModels(need.map((p) => p.model));
    need.forEach((p, i) => {
      if (items.has(p)) return;
      // group: its place in the row, with its front edge at z = 0. stand: turns or lifts it there (moves.ts).
      const inner = new THREE.Group(), stand = new THREE.Group(), group = new THREE.Group();
      inner.add(models[i]);
      if (import.meta.env.DEV) points.set(p, corners(inner));
      face(p, inner);
      stand.add(inner);
      group.add(stand);
      const size = settle(inner, stand, new THREE.Box3().setFromObject(group, true));
      const make = still ? undefined : MOVES[p.model.name];
      items.set(p, { group, ...size, move: make && tuned(make(models[i], stand), stand, p), moving: false });
    });
  }

  let row: Item[] = [];
  let top = 0; // how high a piece starts, just out of sight
  function layout() {
    const { width: cw, height: ch } = view;
    if (!cw || !ch) return;
    const r = ratio(view.dpr);
    canvas.width = Math.round(cw * r);
    canvas.height = Math.round(ch * r);
    const w = (cw - 2 * PAD) / PX, h = ch / PX, pad = PAD / PX;
    top = h + 1;

    // Share the width: every piece at one scale, and the spare room split evenly between them.
    row.forEach((o) => scene.remove(o.group));
    const here = shown().filter((p) => items.has(p));
    row = here.map((p) => items.get(p)!);
    const sum = row.reduce((n, o) => n + o.w, 0);
    const k = only ? ALONE : Math.min(MAX_SCALE, three() ? Infinity : w * (SHARES[name] ?? SHARE), (w - GAP * (row.length - 1)) / sum);
    const gap = (w - sum * k) / Math.max(1, row.length - 1);
    let x = 0;
    for (const [i, o] of row.entries()) {
      const at = only ? 0.5 : three() ? undefined : here[i].at;
      o.group.scale.setScalar(k);
      o.group.position.set(at === undefined ? x + (o.w * k) / 2 : at * w, 0, 0);
      x += o.w * k + gap;
      scene.add(o.group);
    }

    // Nearly level, and no perspective, so every piece is seen from the same angle.
    Object.assign(camera, { left: -w / 2 - pad, right: w / 2 + pad, top: h / 2, bottom: -h / 2, near: 0.1, far: 100 });
    camera.position.set(w / 2, h / 2 + Math.sin(0.1) * 30, Math.cos(0.1) * 30);
    camera.lookAt(w / 2, h / 2, 0);
    camera.updateProjectionMatrix();

    // The shadow picture covers exactly the gear, whatever the row's width, so shadows stay equally fine.
    sun.position.set(w / 2 - 4, 9, 6);
    sun.target.position.set(w / 2, 0, 0);
    const s = sun.shadow.camera, deep = Math.max(...row.map((o) => o.d)) * k;
    s.position.copy(sun.position);
    s.lookAt(sun.target.position);
    s.updateMatrixWorld();
    const seen = new THREE.Box3(), v = new THREE.Vector3(), inv = s.matrixWorld.clone().invert();
    for (const px of [0, w]) for (const py of [0, 3]) for (const pz of [-deep, 0]) seen.expandByPoint(v.set(px, py, pz).applyMatrix4(inv));
    Object.assign(s, { left: seen.min.x - 0.2, right: seen.max.x + 0.2, bottom: seen.min.y - 0.2, top: seen.max.y + 0.2, near: 0.5, far: 30 });
    s.updateProjectionMatrix();
    sun.shadow.radius = Math.min(8, (5 * sun.shadow.mapSize.x) / (s.right - s.left) / 227); // same softness at any size
  }

  /** Puts every piece where it is `t` seconds into the drop. Returns whether anything is still moving. */
  function pose(t: number) {
    let busy = false;
    row.forEach((o, i) => {
      const s = t - i * STAGGER;
      let y = 0, tilt = 0;
      if (s < FALL) {
        const u = Math.max(0, s / FALL);
        y = top * (1 - u * u);
        tilt = (i % 2 ? 1 : -1) * 0.25 * (1 - u);
      } else if (s < FALL + LAND) y = landBounce((s - FALL) / LAND);
      if (s < FALL + LAND) busy = true;
      o.group.position.y = y;
      o.group.rotation.z = tilt;
    });
    return busy;
  }

  // ---- drawing: only while the row is on screen and something is moving
  let state: 'waiting' | 'dropping' | 'home' = still || opts.few || only ? 'home' : 'waiting';
  let clock = 0, last = 0, raf = 0, onScreen = false, away = false;
  let draws = 0; // for the dev-only checks below
  function frame(now: number) {
    draws++;
    raf = 0;
    if (last) judge(now - last);
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 0;
    last = now;
    if (state === 'dropping') {
      clock += dt;
      if (!pose(clock)) { state = 'home'; turns?.show(onScreen); }
    }
    for (const o of row) if (o.moving) o.moving = o.move!.update(dt);
    if (turning) turning = turns!.update(dt);
    draw(scene, camera, out, view.width);
    run();
  }
  function run() {
    if (onScreen && !away && (state === 'dropping' || turning || row.some((o) => o.moving))) raf ||= requestAnimationFrame(frame);
    else last = 0;
  }
  function refresh() {
    layout();
    pose(state === 'home' ? Infinity : clock);
    draw(scene, camera, out, view.width);
  }

  // ---- no mouse: the pieces take turns
  let inTurn = opts.touch;
  let turns: ReturnType<typeof takeTurns> | undefined, turning = false;
  function seat() {
    turns?.end();
    if (turning) for (const o of row) if (o.move) o.moving = true; // whoever was playing eases back
    turning = false;
    turns = undefined;
    if (still || !inTurn) return;
    turns = takeTurns(row.flatMap((o) => o.move ?? []), () => { turning = true; run(); });
    if (state === 'home') turns.show(onScreen);
  }

  // ---- hover: one piece at a time plays its move. A mouse only; a tap opens the link.
  let over: Item | undefined;
  function point(o: Item | undefined) {
    if (o === over) return;
    over?.move?.stop();
    over = o;
    if (o?.move) { o.move.start(); o.moving = true; }
    run();
  }
  await load();
  layout();
  seat();
  // Get the graphics work done while the canvas is still hidden, one piece per frame. Left alone, each piece
  // is prepared the moment it first appears, and phones freeze in the middle of the drop (KEV-553).
  pose(Infinity);
  await Promise.race([renderer.compileAsync(scene, camera).catch(() => {}), new Promise((r) => setTimeout(r, 6000))]);
  for (const o of row) o.group.visible = false;
  for (const o of row) {
    await M.breathe();
    o.group.visible = true;
    draw(scene, camera, out, view.width);
    o.group.visible = false;
  }
  await M.breathe();
  for (const o of row) o.group.visible = true;
  refresh();

  const announce = () => { if (import.meta.env.DEV && typeof window !== 'undefined') dispatchEvent(new Event('row-ready')); };
  if (import.meta.env.DEV && typeof window !== 'undefined') { // not in the worker, which the sliders can't reach into
    // The sliders at /dev/rows (KEV-560).
    const tune: RowTune = {
      still, turns: TURNS,
      pieces: () => shown().filter((p) => items.has(p)).map((p) => ({ name: p.model.name, yaw: p.yaw ?? 0, at: items.get(p)!.group.position.x / ((view.width - 2 * PAD) / PX), speed: p.speed ?? 1, swing: p.swing ?? 1 })),
      own: () => pieces.map((p) => ({ name: p.model.name, yaw: p.yaw, at: p.at, speed: p.speed, swing: p.swing })),
      set(name, values) {
        const p = pieces.find((q) => q.model.name === name), o = p && items.get(p);
        if (!p) return;
        const was = p.yaw;
        Object.assign(p, values);
        if (o && p.yaw !== was) {
          const stand = o.group.children[0], inner = stand.children[0], box = new THREE.Box3(), v = new THREE.Vector3();
          face(p, inner);
          for (const c of points.get(p)!) box.expandByPoint(v.copy(c).applyQuaternion(inner.quaternion));
          Object.assign(o, settle(inner, stand, box));
        }
        refresh();
      },
      play(what) {
        point(undefined);
        if (inTurn !== (what === 'turns')) { inTurn = what === 'turns'; seat(); }
        if (what !== 'turns') point(row.find((o) => o === items.get(pieces.find((p) => p.model.name === what)!)));
        run();
      },
    };
    // Dev only: __build.at(0.6) shows the drop at 0.6 seconds, __build.at(9) shows it finished.
    (window as unknown as Record<string, unknown>)[`__${only ?? name}`] = { at(t: number) { clock = t; state = pose(t) ? 'dropping' : 'home'; draw(scene, camera, out, view.width); return state; }, draws: () => draws, moving: () => pieces.filter((p) => { const m = items.get(p); return m && (m.group.children[0].rotation.y || m.group.children[0].position.y); }).map((p) => p.model.name), tune };
    announce();
  }

  return {
    view(v) {
      const was = view;
      if (v.width === was.width && v.height === was.height && v.dpr === was.dpr && v.phone === was.phone) return;
      view = v;
      refresh();
      if (v.phone !== was.phone) load().then(() => { refresh(); seat(); run(); announce(); }).catch((err) => console.warn(`Row ${name}: some pieces didn’t load.`, err));
    },
    seen(on, share) {
      onScreen = on;
      if (state === 'waiting' && share >= 0.4) state = 'dropping';
      if (state === 'home') turns?.show(on);
      run();
    },
    hidden(yes) { away = yes; run(); },
    point(x, y) {
      if (x === undefined || y === undefined) { point(undefined); return; }
      if (state !== 'home') return;
      point(row.find((o) => Math.abs(x / PX - o.group.position.x) < (o.w * o.group.scale.x) / 2 && y / PX < (o.h + o.group.children[0].position.y) * o.group.scale.x)); // follows a piece that lifts
    },
  };
}
