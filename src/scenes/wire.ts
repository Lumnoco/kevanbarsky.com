// MIN-mode hero (KEV-417): the pile's objects drawn like a CAD isometric: each one resting in its
// natural pose, all seen from the same angle, hidden lines removed. They sit in rows tilted 45°
// that drift slowly in alternating directions. No physics, no lighting: flat fills and lines.
// The objects come from pile-parts.ts, so the two modes always show the same things.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { PILE_KINDS } from './pile-parts';

export interface WireOptions {
  reducedMotion: boolean;
}

const STRENGTH = 0.38; // line colour: this far from the background toward the ink, so it stays faint
const SPEED = 14; // px per second along a row
const LINE_PX = 1.1; // silhouette thickness on screen
// Classic isometric view: tipped 35.26° toward the viewer, turned 45°.
const ISO = new THREE.Euler(Math.atan(1 / Math.SQRT2), -Math.PI / 4, 0, 'XYZ');
const ROW = new THREE.Vector2(Math.SQRT1_2, Math.SQRT1_2); // along a row: up and to the right
const ACROSS = new THREE.Vector2(-Math.SQRT1_2, Math.SQRT1_2);

interface Drawing {
  fill: THREE.BufferGeometry; // solid body in the background colour: hides lines behind it
  shell: THREE.BufferGeometry; // slightly fatter body, back faces only: the silhouette
  edges: THREE.BufferGeometry; // creases: box corners, rims, seams
}

/** Builds one object's drawing, centred, with its bounding sphere scaled to `size` px. */
function drawing(make: (t: number) => ReturnType<(typeof PILE_KINDS)[number]>, size: number): Drawing {
  // Measure first, so the silhouette can be a fixed thickness in pixels whatever the object's size.
  const probe = mergeGeometries(make(0).parts.map((p) => p.geo.clone().applyMatrix4(p.matrix).deleteAttribute('uv').deleteAttribute('normal')))!;
  probe.computeBoundingSphere();
  const { center, radius } = probe.boundingSphere!;
  probe.dispose();
  const k = size / radius;

  const kind = make(LINE_PX / k);
  const main = kind.parts.filter((p) => p.shell);
  const parts = main.length ? main : kind.parts;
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
  return { fill, shell, edges };
}

export function startWire(canvas: HTMLCanvasElement, { reducedMotion }: WireOptions) {
  const mobile = matchMedia('(max-width: 760px)').matches;
  const CELL = mobile ? 104 : 148; // px between objects, along and across rows

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -2000, 2000);

  const drawings = PILE_KINDS.map((make) => drawing(make, CELL * 0.34));
  const paper = new THREE.MeshBasicMaterial({ polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 });
  const outline = new THREE.MeshBasicMaterial({ side: THREE.BackSide });
  const line = new THREE.LineBasicMaterial();
  for (const m of [paper, outline, line]) m.toneMapped = false;
  const setInk = () => {
    const css = getComputedStyle(document.documentElement);
    const bg = new THREE.Color(css.getPropertyValue('--bg').trim() || '#f6f5f1');
    const ink = new THREE.Color(css.getPropertyValue('--ink').trim() || '#18181d');
    paper.color.copy(bg);
    // Light lines on a dark page read much stronger, so dark mode gets fainter ones.
    const dark = bg.getHSL({ h: 0, s: 0, l: 0 }).l < 0.5;
    outline.color.copy(bg).lerp(ink, dark ? STRENGTH * 0.55 : STRENGTH);
    line.color.copy(outline.color);
    requestRender();
  };

  let rows: { y: number; dir: number; offset: number; items: THREE.Group[] }[] = [];
  let length = 0; // row length in px; items wrap around it

  function layout(w: number, h: number) {
    scene.clear();
    // Rows run diagonally, so together they have to cover the screen's diagonal both ways.
    const span = Math.hypot(w, h) + CELL * 2;
    const perRow = Math.ceil(span / CELL);
    const rowCount = Math.ceil(span / CELL);
    length = perRow * CELL;
    rows = Array.from({ length: rowCount }, (_, r) => {
      const items = Array.from({ length: perRow }, (_, i) => {
        // Shift each row's sequence so the same object doesn't line up down the columns.
        const d = drawings[(i + r * 7) % drawings.length];
        const g = new THREE.Group();
        g.add(new THREE.Mesh(d.shell, outline), new THREE.Mesh(d.fill, paper), new THREE.LineSegments(d.edges, line));
        g.rotation.copy(ISO);
        scene.add(g);
        return g;
      });
      return { y: (r - (rowCount - 1) / 2) * CELL, dir: r % 2 ? 1 : -1, offset: (r * CELL) / 3, items };
    });
    place(0);
  }

  const p = new THREE.Vector2();
  function place(dt: number) {
    for (const row of rows) {
      row.offset = (row.offset + row.dir * SPEED * dt + length) % length;
      row.items.forEach((g, i) => {
        const x = ((i * CELL + row.offset) % length) - length / 2;
        p.copy(ROW).multiplyScalar(x).addScaledVector(ACROSS, row.y);
        // Lower on screen = nearer the viewer, so overlapping drawings stack the right way.
        g.position.set(p.x, p.y, -p.y);
      });
    }
  }

  function resize() {
    const w = canvas.clientWidth || innerWidth;
    const h = canvas.clientHeight || innerHeight;
    renderer.setSize(w, h, false);
    Object.assign(camera, { left: -w / 2, right: w / 2, top: h / 2, bottom: -h / 2 });
    camera.updateProjectionMatrix();
    layout(w, h);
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

  setInk();
  resize();
  setRunning(true);
  canvas.classList.add('ready');

  return () => {
    cancelAnimationFrame(raf);
    io.disconnect();
    document.removeEventListener('visibilitychange', onVis);
    scheme.removeEventListener('change', setInk);
    removeEventListener('resize', resize);
    drawings.forEach((d) => { d.fill.dispose(); d.shell.dispose(); d.edges.dispose(); });
    [paper, outline, line].forEach((m) => m.dispose());
    renderer.dispose();
  };
}
