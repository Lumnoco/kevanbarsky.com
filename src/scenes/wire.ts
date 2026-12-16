// MIN-mode hero (KEV-417): the pile's objects drawn like a CAD plan, hidden lines removed, in
// rows tilted 45° that drift slowly in alternating directions. No physics, no lighting: flat
// fills and lines. The objects come from pile-parts.ts, so both modes show the same things.
// Settings live in wire-config.ts; /dev/wire tunes them live through `update`.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { PILE_KINDS } from './pile-parts';
import { WIRE_DEFAULTS, type WireConfig } from './wire-config';

export interface WireOptions {
  reducedMotion: boolean;
  config?: WireConfig;
  /** Objects to draw; defaults to the hero pile. The /projects banners pass their chapter's set (KEV-422). */
  kinds?: readonly Make[];
}

const STRENGTH = 0.38; // line colour: this far from the background toward the ink, so it stays faint
const LIGHT_STRENGTH = 0.62; // light mode: this far from the paper toward the fir accent
const LINE_PX = 1.1; // silhouette thickness on screen
const MIN_PART_PX = 2.5; // parts smaller than this (bounding radius on screen) are left out
const ROW = new THREE.Vector2(Math.SQRT1_2, Math.SQRT1_2); // along a row: up and to the right
const ACROSS = new THREE.Vector2(-Math.SQRT1_2, Math.SQRT1_2);
const DEG = Math.PI / 180;
// Trampoline hover: the cursor is a ball pressing into a rubber sheet. Objects near it sink into
// the page (drawn smaller and under their neighbours), slide toward the dip and tilt so they lean
// into it. Each one rides a spring, so it settles with a small wobble. Tuned by `cfg.dip`.
const DIP_DEPTH = 300; // px into the page, so sunk objects draw under their neighbours

type Make = (typeof PILE_KINDS)[number];
interface Drawing {
  name: string;
  fill: THREE.BufferGeometry; // solid body in the background colour: hides lines behind it
  shell: THREE.BufferGeometry; // slightly fatter body, back faces only: the silhouette
  edges: THREE.BufferGeometry; // creases: box corners, rims, seams
}

/** Every object's name, in pile order (for the dev panel). */
export const wireNames = () => PILE_KINDS.map((make) => {
  const k = make(0);
  k.parts.forEach((p) => { p.geo.dispose(); p.shell?.dispose(); });
  return k.name;
});

/** Builds one object's drawing, centred, with its bounding sphere scaled to `size` px. */
function drawing(make: Make, size: number): Drawing {
  // Measure first, so the silhouette can be a fixed thickness in pixels whatever the object's size.
  const probeKind = make(0);
  const probe = mergeGeometries(probeKind.parts.map((p) => p.geo.clone().applyMatrix4(p.matrix).deleteAttribute('uv').deleteAttribute('normal')))!;
  probe.computeBoundingSphere();
  const { center, radius } = probe.boundingSphere!;
  probe.dispose();
  probeKind.parts.forEach((p) => { p.geo.dispose(); p.shell?.dispose(); });
  const k = size / radius;

  const kind = make(LINE_PX / k);
  // Keep every part big enough to read at this size (the GPU's PCIe edge, heatsink fins, fan
  // blades), and drop only specks like the bunny's nose. Outlined-or-not is no guide: the pile
  // leaves many real details without an ink outline.
  const parts = kind.parts.filter((p) => {
    p.geo.computeBoundingSphere();
    return p.geo.boundingSphere!.radius * k >= MIN_PART_PX;
  });
  const merge = (list: THREE.BufferGeometry[]) => {
    const g = mergeGeometries(list.map((x) => { x.deleteAttribute('uv'); x.deleteAttribute('normal'); return x; }))!;
    g.translate(-center.x, -center.y, -center.z);
    g.scale(k, k, k);
    return g;
  };
  const fill = merge(parts.map((p) => p.geo.clone().applyMatrix4(p.matrix)));
  const shell = merge(parts.map((p) => (p.shell ?? p.geo).clone().applyMatrix4(p.matrix)));
  const edges = merge(parts.map((p) => new THREE.EdgesGeometry(p.geo, 25).applyMatrix4(p.matrix)));
  kind.parts.forEach((p) => { p.geo.dispose(); p.shell?.dispose(); });
  return { name: kind.name, fill, shell, edges };
}

export function startWire(canvas: HTMLCanvasElement, { reducedMotion, config = WIRE_DEFAULTS, kinds = PILE_KINDS }: WireOptions) {
  const mobile = matchMedia('(max-width: 760px)').matches;
  let cfg = config;
  const cell = () => (mobile ? cfg.cellMobile : cfg.cell);

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -4000, 4000);

  const paper = new THREE.MeshBasicMaterial({ polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  const outline = new THREE.MeshBasicMaterial({ side: THREE.BackSide });
  const line = new THREE.LineBasicMaterial();
  for (const m of [paper, outline, line]) m.toneMapped = false;
  const setInk = () => {
    const css = getComputedStyle(document.documentElement);
    const bg = new THREE.Color(css.getPropertyValue('--bg').trim() || '#f6f5f1');
    const ink = new THREE.Color(css.getPropertyValue('--ink').trim() || '#18181d');
    const accent = new THREE.Color(css.getPropertyValue('--accent').trim() || '#1f5a3d');
    paper.color.copy(bg);
    // Light lines on a dark page read much stronger, so dark mode gets fainter ones. KEV-534: on
    // paper, grey lines all but vanished, so light mode draws them in the fir accent instead.
    const dark = bg.getHSL({ h: 0, s: 0, l: 0 }).l < 0.5;
    if (dark) outline.color.copy(bg).lerp(ink, STRENGTH * 0.55);
    else outline.color.copy(bg).lerp(accent, LIGHT_STRENGTH);
    line.color.copy(outline.color);
    requestRender();
  };

  // Drawings depend only on size; rebuilt when it changes.
  let drawings: Drawing[] = [];
  let builtSize = -1;
  function buildDrawings() {
    const size = cell() * cfg.size;
    if (size === builtSize) return;
    drawings.forEach((d) => { d.fill.dispose(); d.shell.dispose(); d.edges.dispose(); });
    drawings = kinds.map((make) => drawing(make, size));
    builtSize = size;
  }
  /** The repeating sequence: `order` first, then anything it leaves out, minus `hidden`. */
  function sequence() {
    const byName = new Map(drawings.map((d) => [d.name, d]));
    const names = [...cfg.order.filter((n) => byName.has(n)), ...drawings.map((d) => d.name).filter((n) => !cfg.order.includes(n))];
    return names.filter((n) => !cfg.hidden.includes(n)).map((n) => byName.get(n)!);
  }

  interface Item { slot: THREE.Group; sink: number; vel: number }
  let rows: { y: number; dir: number; offset: number; items: Item[] }[] = [];
  let length = 0; // row length in px; items wrap around it
  let W = 0;
  let H = 0;

  function layout() {
    scene.clear();
    rows = [];
    buildDrawings();
    const seq = sequence();
    if (!seq.length) return;
    const C = cell();
    // Rows run diagonally, so together they have to cover the screen's diagonal both ways.
    const span = Math.hypot(W, H) + C * 2;
    const perRow = Math.ceil(span / C);
    const rowCount = Math.ceil(span / C);
    length = perRow * C;
    const view = new THREE.Euler(cfg.view * DEG, 0, 0);
    rows = Array.from({ length: rowCount }, (_, r) => {
      const items = Array.from({ length: perRow }, (_, i) => {
        // Shift each row's sequence so the same object doesn't line up down the columns.
        const d = seq[(((i + r * cfg.rowShift) % seq.length) + seq.length) % seq.length];
        const [pitch, roll, yaw] = cfg.poses[d.name] ?? [0, 0, 0];
        const body = new THREE.Group();
        body.rotation.set(pitch * DEG, yaw * DEG, roll * DEG, 'YXZ');
        body.add(new THREE.Mesh(d.shell, outline), new THREE.Mesh(d.fill, paper), new THREE.LineSegments(d.edges, line));
        const g = new THREE.Group(); // the view angle, shared by every object
        g.rotation.copy(view);
        g.add(body);
        const slot = new THREE.Group(); // the dent's sink, slide and lean, outside the view angle
        slot.add(g);
        scene.add(slot);
        return { slot, sink: 0, vel: 0 };
      });
      return { y: (r - (rowCount - 1) / 2) * C, dir: r % 2 ? 1 : -1, offset: (r * C) / 3, items };
    });
    place(0);
  }

  const p = new THREE.Vector2();
  const toBall = new THREE.Vector2();
  const axis = new THREE.Vector3();
  const ball = { x: 0, y: 0, on: 0, target: 0 }; // cursor in scene px; `on` eases in and out
  function place(dt: number) {
    const C = cell();
    ball.on += (ball.target - ball.on) * Math.min(1, dt * 6);
    const dip = cfg.dip;
    const sigma = Math.max(1, dip.radius / 2);
    for (const row of rows) {
      row.offset = (row.offset + row.dir * cfg.speed * dt + length) % length;
      row.items.forEach((it, i) => {
        const x = ((i * C + row.offset) % length) - length / 2;
        p.copy(ROW).multiplyScalar(x).addScaledVector(ACROSS, row.y);
        toBall.set(ball.x - p.x, ball.y - p.y);
        const dist = toBall.length();
        const want = dip.radius > 0 ? ball.on * Math.exp(-(dist * dist) / (2 * sigma * sigma)) : 0;
        it.vel += ((want - it.sink) * dip.spring - it.vel * dip.damp) * dt;
        it.sink += it.vel * dt;
        const s = it.sink;
        if (dist > 0.001) toBall.divideScalar(dist);
        // Slide toward the ball only as far as the ball itself, so objects don't overshoot it.
        const pull = Math.min(dip.pull * s, dist);
        // Lower on screen = nearer the viewer, so overlapping drawings stack the right way.
        it.slot.position.set(p.x + toBall.x * pull, p.y + toBall.y * pull, -p.y - DIP_DEPTH * s);
        it.slot.scale.setScalar(1 - dip.scale * s);
        // Lean so the side facing the ball goes down into the page.
        axis.set(-toBall.y, toBall.x, 0);
        it.slot.quaternion.setFromAxisAngle(axis, dip.tilt * DEG * s * Math.min(1, dist / 40));
      });
    }
  }

  function resize() {
    W = canvas.clientWidth || innerWidth;
    H = canvas.clientHeight || innerHeight;
    renderer.setSize(W, H, false);
    Object.assign(camera, { left: -W / 2, right: W / 2, top: H / 2, bottom: -H / 2 });
    camera.updateProjectionMatrix();
    layout();
    requestRender();
  }

  let raf = 0;
  let last = 0;
  let running = false;
  function frame(now: number) {
    raf = 0;
    const dt = last ? Math.min(0.05, (now - last) / 1000) : 0;
    last = now;
    if (running && !reducedMotion) place(dt);
    renderer.render(scene, camera);
    if (running && !reducedMotion) raf = requestAnimationFrame(frame);
  }
  function requestRender() {
    if (!raf) raf = requestAnimationFrame(frame);
  }
  function setRunning(on: boolean) {
    running = on;
    last = 0;
    requestRender();
  }

  // Only animate while the hero is on screen and the tab is visible.
  let visible = true;
  const io = new IntersectionObserver(([e]) => { visible = e.isIntersecting; setRunning(visible && !document.hidden); });
  io.observe(canvas);
  const onVis = () => setRunning(visible && !document.hidden);
  document.addEventListener('visibilitychange', onVis);
  const scheme = matchMedia('(prefers-color-scheme: dark)');
  scheme.addEventListener('change', setInk);
  addEventListener('resize', resize);
  // Mouse only: phones have no hover, and the dent shouldn't fight scrolling.
  const hover = matchMedia('(hover: hover) and (pointer: fine)').matches && !reducedMotion;
  const onMove = (e: PointerEvent) => {
    if (e.pointerType !== 'mouse') return;
    const r = canvas.getBoundingClientRect();
    const inside = e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    ball.x = e.clientX - r.left - r.width / 2;
    ball.y = r.height / 2 - (e.clientY - r.top);
    ball.target = inside ? 1 : 0;
  };
  const onLeave = () => { ball.target = 0; };
  if (hover) {
    addEventListener('pointermove', onMove, { passive: true });
    document.documentElement.addEventListener('pointerleave', onLeave);
  }

  setInk();
  resize();
  setRunning(true);
  canvas.classList.add('ready');

  const stop = () => {
    cancelAnimationFrame(raf);
    io.disconnect();
    document.removeEventListener('visibilitychange', onVis);
    scheme.removeEventListener('change', setInk);
    removeEventListener('resize', resize);
    removeEventListener('pointermove', onMove);
    document.documentElement.removeEventListener('pointerleave', onLeave);
    drawings.forEach((d) => { d.fill.dispose(); d.shell.dispose(); d.edges.dispose(); });
    [paper, outline, line].forEach((m) => m.dispose());
    renderer.dispose();
  };
  /** Apply new settings live (dev panel). Speed and the dip alone don't need a new layout. */
  const update = (next: WireConfig) => {
    const shape = (c: WireConfig) => JSON.stringify({ ...c, speed: 0, dip: null });
    const onlySpeed = shape(next) === shape(cfg);
    cfg = next;
    if (!onlySpeed) layout();
    requestRender();
  };
  return Object.assign(stop, { update, setInk });
}
