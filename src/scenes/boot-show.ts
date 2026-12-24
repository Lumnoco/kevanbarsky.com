// What the headset's glass shows while you point at it (KEV-561): it wakes with a soft glow, the classic six-color logo fills in stripe by
// stripe from the bottom, the stripes let go and flow out as ribbons, and the ribbons run together and write "hello" in one stroke.
// Everything is one thin sheet of colored triangles that follows the curve of the glass, just in front of the dark layer behind it.
import * as THREE from 'three';

/** Seconds from the start. */
export const SHOW = { wake: 0, fill: 0.35, full: 1.35, letGo: 1.8, write: 2.35, written: 3.75 };

// Millimetres from the middle of the glass, y up. Outlines and colors are traced from a drawing of the 1977 logo; it is scaled by LOGO below.
const LEAF = [
  19.8, 52.3, 16.9, 51.9, 14.0, 50.9, 11.1, 49.6, 8.4, 47.9, 5.9, 45.9, 3.8, 43.7, 2.1, 41.4, 0.6, 38.9, -0.6, 36.1, -1.4, 33.2, -1.7, 30.2, -1.5, 27.1,
  1.6, 27.4, 4.6, 28.1, 7.5, 29.4, 10.2, 31.1, 12.6, 33.1, 14.7, 35.3, 16.3, 37.7, 17.7, 40.3, 18.9, 43.1, 19.6, 46.1, 20.0, 49.1, 19.8, 52.3,
];
const BODY = [
  21.8, 27.8, 17.5, 27.5, 13.9, 26.7, 7.9, 24.5, 5.0, 23.7, 1.9, 23.3, -1.4, 23.7, -4.5, 24.5, -10.9, 26.7, -14.4, 27.5, -18.2, 27.8, -22.2, 27.4,
  -26.3, 26.3, -30.2, 24.3, -33.9, 21.7, -37.2, 18.5, -40.2, 14.6, -44.6, 1.1, -44.9, -3.2, -44.8, -7.6, -44.2, -12.2, -40.6, -25.6, -33.5, -38.9,
  -31.2, -42.2, -28.7, -45.3, -25.9, -48.0, -22.9, -50.2, -19.7, -51.7, -16.1, -52.3, -13.1, -52.0, -10.5, -51.2, -5.3, -49.1, -2.1, -48.2, 2.0, -47.9,
  6.0, -48.2, 9.2, -49.0, 14.2, -51.1, 16.8, -52.0, 19.9, -52.3, 23.3, -51.7, 26.5, -50.2, 29.4, -48.0, 32.2, -45.2, 34.7, -42.1, 38.2, -37.1, 45.0,
  -24.4, 42.1, -23.1, 39.4, -21.4, 37.1, -19.5, 35.1, -17.3, 33.4, -14.8, 32.1, -12.2, 31.3, -10.1, 30.7, -7.9, 30.1, -3.4, 30.4, 1.1, 30.9, 3.6, 31.7,
  6.0, 32.8, 8.3, 34.2, 10.5, 35.9, 12.5, 37.9, 14.4, 41.9, 17.2, 39.1, 20.3, 35.9, 22.9, 32.5, 25.0, 29.0, 26.6, 25.4, 27.5, 21.8, 27.8,
];
const BANDS = [28, 14.5, 1.1, -12.2, -25.6, -39, -52.4]; // where one stripe ends and the next begins
const COLORS = ['#75bd21', '#ffc728', '#ff661c', '#cf0f2b', '#b01cab', '#00a1de'].map((c) => new THREE.Color(c)); // top to bottom
const LOGO = 0.62, LOGO_Y = 7; // it stands a little above the middle, clear of the nose
// "hello" as one line of a pen: across, up, in heights of a small letter.
const HELLO = [
  -0.35, 0.05, -0.05, 0.35, 0.28, 1.05, 0.44, 1.75, 0.34, 2.12, 0.16, 1.9, 0.06, 1.1, 0, 0.02, 0.1, 0.55, 0.36, 0.98, 0.6, 0.86, 0.6, 0.35, 0.74, 0.02, 1.0, 0.14, // h
  1.3, 0.48, 1.52, 0.8, 1.38, 1.03, 1.15, 0.8, 1.12, 0.32, 1.36, 0, 1.68, 0.16, // e
  1.98, 0.75, 2.2, 1.72, 2.1, 2.12, 1.92, 1.8, 1.86, 0.8, 1.94, 0.12, 2.14, 0.01, 2.38, 0.2, // l
  2.68, 0.75, 2.9, 1.72, 2.8, 2.12, 2.62, 1.8, 2.56, 0.8, 2.64, 0.12, 2.86, 0.02, 3.1, 0.25, // l
  3.34, 0.75, 3.62, 1.02, 3.36, 0.82, 3.24, 0.38, 3.5, 0, 3.84, 0.24, 3.92, 0.68, 3.68, 1.0, 3.72, 0.82, 4.02, 0.76, 4.35, 0.95, // o
];
const LETTER = 28, PEN = 6.6, RIBBON = 7.2; // heights and widths in mm

const ALONG = 220, ACROSS = 6; // pieces per stripe
const GLOW_X = 24, GLOW_Y = 16;
type P2 = [number, number];
const pairs = (list: number[]) => Array.from({ length: list.length / 2 }, (_, i): P2 => [list[2 * i], list[2 * i + 1]]);
const smooth = (x: number) => { const t = THREE.MathUtils.clamp(x, 0, 1); return t * t * t * (t * (6 * t - 15) + 10); };

/** The longest stretch inside a shape along the line where coordinate `k` (0 across, 1 up) equals `at`, kept between lo and hi. */
function inside(shape: P2[], k: 0 | 1, at: number, lo: number, hi: number): P2 {
  const hits: number[] = [];
  shape.forEach((a, i) => { const b = shape[(i + 1) % shape.length]; if ((a[k] > at) !== (b[k] > at)) hits.push(a[1 - k] + ((at - a[k]) / (b[k] - a[k])) * (b[1 - k] - a[1 - k])); });
  hits.sort((a, b) => a - b);
  let best: P2 = [0, 0], most = -1;
  for (let i = 0; i + 1 < hits.length; i += 2) { const a = Math.max(lo, hits[i]), b = Math.min(hi, hits[i + 1]); if (b - a > most) { most = b - a; best = [a, b]; } }
  return best;
}
/** One stripe as a net of points: from its right end to its left, and from its top down. */
function net(shape: P2[], top: number, bottom: number, columns: boolean): P2[] {
  const out: P2[] = [];
  let left = Infinity, right = -Infinity;
  for (let j = 0; j <= 40; j++) { const [a, b] = inside(shape, 1, bottom + 0.05 + ((top - bottom - 0.1) * j) / 40, -99, 99); if (b > a) { left = Math.min(left, a); right = Math.max(right, b); } }
  for (let i = 0; i <= ALONG; i++) for (let j = 0; j <= ACROSS; j++) {
    const t = i / ALONG, s = j / ACROSS, x = right + (left - right) * t, y = top + (bottom - top) * s;
    if (columns) { const [a, b] = inside(shape, 0, THREE.MathUtils.clamp(x, left + 0.02, right - 0.02), bottom, top); out.push([x, b + (a - b) * s]); }
    else { const [a, b] = inside(shape, 1, THREE.MathUtils.clamp(y, bottom + 0.02, top - 0.02), -99, 99); out.push([b + (a - b) * t, y]); }
  }
  return out.map(([x, y]) => [x * LOGO, y * LOGO + LOGO_Y]);
}

/** A ribbon's whole way: over the glass from the right, round at the left edge, then along the pen's line, which begins at 0. */
class Way {
  private points: THREE.Vector3[];
  private step: number;
  readonly before: number;
  readonly turn: number;
  constructor(k: number, pen: THREE.Vector3[]) {
    const y = (x: number) => 25 - 9.6 * k + 4.5 * Math.sin(x / 19 + k * 0.5), wave = Array.from({ length: 28 }, (_, i) => new THREE.Vector3(74 - 5 * i, y(74 - 5 * i), 0));
    const from = wave[27], to = pen[0], dir = pen[1].clone().sub(to).normalize();
    const bend = new THREE.CubicBezierCurve3(from, from.clone().add(new THREE.Vector3(-20, 0, 0)), to.clone().addScaledVector(dir, -24), to).getPoints(24);
    const length = (l: THREE.Vector3[]) => l.slice(1).reduce((n, p, i) => n + p.distanceTo(l[i]), 0);
    this.turn = length(bend);
    this.before = this.turn + length(wave);
    const all = [...wave, ...bend.slice(1), ...pen.slice(1)], total = length(all);
    this.step = total / 900;
    this.points = [];
    let i = 0, start = 0, d = all[0].distanceTo(all[1]); // evenly spaced
    for (let n = 0; n <= 900; n++) {
      const at = Math.min(total - 1e-6, n * this.step);
      while (at > start + d && i < all.length - 2) { start += d; i++; d = all[i].distanceTo(all[i + 1]); }
      this.points.push(all[i].clone().lerp(all[i + 1], (at - start) / d));
    }
  }
  /** The point `a` mm along (negative before the pen's line), and `side` mm to the right of the way it runs. */
  at(a: number, side: number, out: [number, number]) {
    const f = THREE.MathUtils.clamp((a + this.before) / this.step, 0, 899.999), i = Math.floor(f), p = this.points[i], q = this.points[i + 1];
    const m = this.points[Math.max(0, i - 1)], n = this.points[Math.min(900, i + 2)], dx = n.x - m.x, dy = n.y - m.y, l = Math.hypot(dx, dy) || 1;
    out[0] = p.x + (q.x - p.x) * (f - i) + (dy / l) * side;
    out[1] = p.y + (q.y - p.y) * (f - i) - (dx / l) * side;
  }
}

/** The glass as heights above a flat sheet that faces the way the glass does. */
function relief(inner: THREE.Mesh[], toModel: THREE.Matrix4) {
  const X = 61, Y = 41, heights = new Float32Array(X * Y).fill(-1), n = new THREE.Vector3(0, 0.1628, 0.9867), up = new THREE.Vector3(0, 0.9867, -0.1628); // as blender/models/headset.py tips it
  const triangles: THREE.Vector3[][] = [], box = new THREE.Box2(), p = new THREE.Vector3();
  for (const mesh of inner) {
    const m = toModel.clone().multiply(mesh.matrixWorld), { position } = mesh.geometry.attributes, index = mesh.geometry.index!;
    const points = Array.from({ length: position.count }, (_, i) => { p.fromBufferAttribute(position, i).applyMatrix4(m); return new THREE.Vector3(p.x, p.dot(up), p.dot(n)); });
    for (const q of points) box.expandByPoint(new THREE.Vector2(q.x, q.y));
    for (let i = 0; i < index.count; i += 3) triangles.push([0, 1, 2].map((k) => points[index.getX(i + k)]));
  }
  const at = (i: number, j: number) => [box.min.x + ((box.max.x - box.min.x) * i) / (X - 1), box.min.y + ((box.max.y - box.min.y) * j) / (Y - 1)];
  const column = (x: number) => ((x - box.min.x) / (box.max.x - box.min.x)) * (X - 1), row = (y: number) => ((y - box.min.y) / (box.max.y - box.min.y)) * (Y - 1);
  for (const [a, b, c] of triangles) {
    const d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y);
    if (Math.abs(d) < 1e-14) continue;
    for (let j = Math.ceil(row(Math.min(a.y, b.y, c.y))); j <= row(Math.max(a.y, b.y, c.y)); j++) for (let i = Math.ceil(column(Math.min(a.x, b.x, c.x))); i <= column(Math.max(a.x, b.x, c.x)); i++) {
      const [x, y] = at(i, j), u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d, v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d;
      if (u >= -1e-6 && v >= -1e-6 && u + v <= 1 + 1e-6) heights[j * X + i] = Math.max(heights[j * X + i], u * a.z + v * b.z + (1 - u - v) * c.z);
    }
  }
  for (let again = true; again;) { // beyond the edge it goes on at the height of the nearest place
    again = false;
    const was = heights.slice();
    for (let j = 0; j < Y; j++) for (let i = 0; i < X; i++) if (was[j * X + i] < 0) {
      for (const [a, b] of [[i - 1, j], [i + 1, j], [i, j - 1], [i, j + 1]]) if (a >= 0 && b >= 0 && a < X && b < Y && was[b * X + a] >= 0) heights[j * X + i] = Math.max(heights[j * X + i], was[b * X + a]);
      again = true;
    }
  }
  const middle = box.getCenter(new THREE.Vector2());
  /** Millimetres from the middle of the glass to a point just in front of the dark layer, in the model's metres. */
  return (x: number, y: number, out: THREE.Vector3) => {
    const px = middle.x + x / 1000, py = middle.y + y / 1000, f = THREE.MathUtils.clamp(column(px), 0, X - 1.001), g = THREE.MathUtils.clamp(row(py), 0, Y - 1.001), i = Math.floor(f), j = Math.floor(g), u = f - i, v = g - j, o = j * X + i;
    const h = (heights[o] * (1 - u) + heights[o + 1] * u) * (1 - v) + (heights[o + X] * (1 - u) + heights[o + X + 1] * u) * v;
    return out.set(px, 0, 0).addScaledVector(up, py).addScaledVector(n, h + 0.0011);
  };
}

/** Adds the sheet to the model, hidden. `draw(seconds, level)` shows that moment, at a brightness of 0 to 1. */
export function bootShow(model: THREE.Object3D) {
  model.updateWorldMatrix(true, true);
  const inner: THREE.Mesh[] = [];
  model.traverse((o) => { if (o instanceof THREE.Mesh && o.material.name === 'visorinner') inner.push(o); });
  const onGlass = relief(inner, model.matrixWorld.clone().invert());

  const pen = new THREE.CatmullRomCurve3(pairs(HELLO).map(([x, y]) => new THREE.Vector3((x - 2) * LETTER, (y - 1.03) * LETTER + 2, 0)), false, 'centripetal').getSpacedPoints(420);
  const long = pen.slice(1).reduce((n, p, i) => n + p.distanceTo(pen[i]), 0);
  const ways = COLORS.map((_, k) => new Way(k, pen));
  const body = pairs(BODY);
  const strips = [
    ...COLORS.map((_, k) => ({ k, points: net(body, BANDS[k], BANDS[k + 1], k === 0 || k === 5) })),
    { k: 0, points: net(pairs(LEAF), 52.2, 27.1, false) }, // the leaf goes along with the green stripe
  ];

  const perStrip = (ALONG + 1) * (ACROSS + 1), first = (GLOW_X + 1) * (GLOW_Y + 1), count = first + strips.length * perStrip;
  const position = new THREE.BufferAttribute(new Float32Array(count * 3), 3), color = new THREE.BufferAttribute(new Float32Array(count * 3), 3), index: number[] = [];
  const weave = (at: number, a: number, b: number) => { for (let i = 0; i < a; i++) for (let j = 0; j < b; j++) { const v = at + i * (b + 1) + j; index.push(v, v + 1, v + b + 1, v + 1, v + b + 2, v + b + 1); } };
  weave(0, GLOW_X, GLOW_Y);
  strips.forEach((_, n) => weave(first + n * perStrip, ALONG, ACROSS));
  const p = new THREE.Vector3(), c = new THREE.Color(), ribbon: [number, number] = [0, 0], halo: number[] = [];
  for (let i = 0; i <= GLOW_X; i++) for (let j = 0; j <= GLOW_Y; j++) {
    const x = (i / GLOW_X) * 2 - 1, y = (j / GLOW_Y) * 2 - 1, v = i * (GLOW_Y + 1) + j;
    onGlass(x * 72, y * 38 + 3, p);
    position.setXYZ(v, p.x, p.y, p.z);
    halo.push(smooth(1 - Math.hypot(x, y)));
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', position.setUsage(THREE.DynamicDrawUsage));
  geometry.setAttribute('color', color.setUsage(THREE.DynamicDrawUsage));
  geometry.setIndex(index);
  // Light on dark glass: where two ribbons cross, the brighter one shows. So nothing doubles up, and black is invisible.
  const sheet = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
    vertexColors: true, side: THREE.DoubleSide, transparent: true, depthWrite: false, toneMapped: false,
    blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
  }));
  sheet.name = 'show';
  sheet.frustumCulled = false;
  sheet.renderOrder = 1; // before the clear glass in front
  sheet.visible = false;
  model.add(sheet);

  /** The colors along the finished word, green to blue. */
  const rainbow = (t: number) => { const f = THREE.MathUtils.clamp(t, 0, 1) * 5, i = Math.min(4, Math.floor(f)); return c.copy(COLORS[i]).lerp(COLORS[i + 1], f - i); };
  const draw = (t: number, level: number) => {
    sheet.visible = level > 0;
    if (!sheet.visible) return;
    const glow = level * (0.4 * smooth((t - SHOW.wake) / 0.45) - 0.31 * smooth((t - SHOW.fill) / 0.8));
    halo.forEach((h, v) => color.setXYZ(v, glow * h * 0.92, glow * h * 0.96, glow * h));
    const written = smooth((t - SHOW.write) / (SHOW.written - SHOW.write)), gathered = smooth((t - SHOW.write + 0.1) / 0.75);
    strips.forEach(({ k, points }, n) => {
      const way = ways[k], from = first + n * perStrip;
      const lit = level * smooth((t - SHOW.fill - ((5 - k) * (SHOW.full - SHOW.fill - 0.3)) / 5) / 0.3); // the bottom stripe first
      const free = smooth((t - SHOW.letGo - 0.03 * Math.abs(k - 2.5)) / 0.6);
      const tail = -way.before * (1 - gathered), head = -way.turn + (way.turn + long) * written, wide = RIBBON + (PEN - RIBBON) * written;
      for (let i = 0; i <= ALONG; i++) {
        const a = tail + ((head - tail) * i) / ALONG, end = Math.min(1, Math.min(a - tail, head - a) / (wide / 2)), half = (wide / 2) * Math.sqrt(Math.max(0, 1 - (1 - end) ** 2)); // round ends
        const mix = smooth(1 + a / 40); // its own color on the way, the word's colors once it is there
        rainbow(a / long).lerp(COLORS[k], 1 - mix).multiplyScalar(lit);
        for (let j = 0; j <= ACROSS; j++) {
          const v = from + i * (ACROSS + 1) + j, [x, y] = points[i * (ACROSS + 1) + j];
          way.at(a, half * (1 - (2 * j) / ACROSS), ribbon);
          onGlass(x + (ribbon[0] - x) * free, y + (ribbon[1] - y) * free, p);
          position.setXYZ(v, p.x, p.y, p.z);
          color.setXYZ(v, c.r, c.g, c.b);
        }
      }
    });
    position.needsUpdate = color.needsUpdate = true;
  };
  return { sheet, draw };
}
