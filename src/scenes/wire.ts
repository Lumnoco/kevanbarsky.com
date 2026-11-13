// MIN-mode hero (KEV-417): the pile's objects as thin outlines, in rows tilted 45° that drift
// slowly in alternating directions. No physics, no lighting, no scroll library: just lines.
// The objects come from pile-parts.ts, so the two modes always show the same things.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { PILE_KINDS } from './pile-parts';

export interface WireOptions {
  reducedMotion: boolean;
}

const OPACITY = 0.32; // faint, so the name card stays easy to read
const SPEED = 14; // px per second along a row
const SPIN = 0.18; // radians per second each object turns about its own axis

/** One outline geometry per object, centred and scaled to a radius of 1. */
function outlines() {
  return PILE_KINDS.map((make) => {
    const kind = make(0);
    // Main shapes only (the ones the pile draws an ink outline for); tiny details are noise here.
    const main = kind.parts.filter((p) => p.shell);
    const parts = (main.length ? main : kind.parts).map((p) => {
      const e = new THREE.EdgesGeometry(p.geo, 25);
      e.applyMatrix4(p.matrix);
      return e;
    });
    const geo = mergeGeometries(parts)!;
    parts.forEach((g) => g.dispose());
    kind.parts.forEach((p) => { p.geo.dispose(); p.shell?.dispose(); });
    geo.computeBoundingSphere();
    const s = geo.boundingSphere!;
    geo.translate(-s.center.x, -s.center.y, -s.center.z);
    geo.scale(1 / s.radius, 1 / s.radius, 1 / s.radius);
    return geo;
  });
}

export function startWire(canvas: HTMLCanvasElement, { reducedMotion }: WireOptions) {
  const mobile = matchMedia('(max-width: 760px)').matches;
  const CELL = mobile ? 104 : 148; // px between objects, along and across rows

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, -1000, 1000);

  const geos = outlines();
  const material = new THREE.LineBasicMaterial({ transparent: true, opacity: OPACITY });
  const setInk = () => {
    const ink = getComputedStyle(document.documentElement).getPropertyValue('--ink').trim() || '#18181d';
    material.color.set(ink);
    requestRender();
  };

  // The grid lives in a group turned 45°, so its rows run bottom-left to top-right.
  const grid = new THREE.Group();
  grid.rotation.z = Math.PI / 4;
  scene.add(grid);

  interface Item { line: THREE.LineSegments; spin: number }
  let rows: { y: number; dir: number; offset: number; items: Item[] }[] = [];
  let length = 0; // row length in px; items wrap around it

  function layout(w: number, h: number) {
    grid.clear();
    // The rotated grid has to cover the screen's diagonal in both directions.
    const span = Math.hypot(w, h) + CELL * 2;
    const perRow = Math.ceil(span / CELL);
    const rowCount = Math.ceil(span / CELL);
    length = perRow * CELL;
    rows = Array.from({ length: rowCount }, (_, r) => {
      const items = Array.from({ length: perRow }, (_, i) => {
        // Shift each row's sequence so the same object doesn't line up down the columns.
        const line = new THREE.LineSegments(geos[(i + r * 7) % geos.length], material);
        line.scale.setScalar(CELL * 0.36);
        line.rotation.set(-0.55, (i * 1.7 + r) % (Math.PI * 2), 0.2);
        grid.add(line);
        return { line, spin: (i + r) % 2 ? 1 : -1 };
      });
      return { y: (r - (rowCount - 1) / 2) * CELL, dir: r % 2 ? 1 : -1, offset: (r * CELL) / 3, items };
    });
    place(0);
  }

  function place(dt: number) {
    for (const row of rows) {
      row.offset = (row.offset + row.dir * SPEED * dt + length) % length;
      row.items.forEach((it, i) => {
        const x = ((i * CELL + row.offset) % length) - length / 2;
        it.line.position.set(x, row.y, 0);
        it.line.rotation.y += it.spin * SPIN * dt;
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
    geos.forEach((g) => g.dispose());
    material.dispose();
    renderer.dispose();
  };
}
