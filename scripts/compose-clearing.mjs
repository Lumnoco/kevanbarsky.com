// The place Zoë plays in (KEV-562), put together from two real photographs, as the game's camera sees it:
//   Mount Rainier from lower Van Trump Park, National Park Service, public domain (Wikimedia Commons)
//   meadow_2, a 360-degree photograph, Poly Haven, CC0 (the tonemapped JPG)
// node scripts/compose-clearing.mjs RAINIER.jpg MEADOW.jpg OUT_FOLDER [scale]   writes clearing-{desktop,phone}-{morning,dusk}.webp
import sharp from 'sharp';

const [, , rainier, meadow, out, scale = '1'] = process.argv;
const D = Math.PI / 180;
/** Degrees either side, above, and below, the same as VIEW in src/scenes/clearing.ts; `w` is the picture's width in pixels. */
const VIEWS = { desktop: { side: 41, top: 17, bottom: -33, w: 3000 }, phone: { side: 28, top: 23, bottom: -39, w: 1500 } };
/** The mountain picture: degrees across, where its summit goes, and the summit's place in the photograph. */
const HILL = { desktop: { across: 62, az: 6, el: 8.8 }, phone: { across: 52, az: 2, el: 14.5 } }, SUMMIT = { x: 0.492, y: 0.193 };
/** The meadow: which way it faces, how far it is tipped down, and where it ends. */
const LAWN = { turn: 62, drop: 4.5, edge: -5.8 };

const load = async (f, w) => { const { data, info } = await sharp(f, { limitInputPixels: false }).resize({ width: w }).removeAlpha().raw().toBuffer({ resolveWithObject: true }); return { d: data, w: info.width, h: info.height }; };
const A = await load(rainier, 5472), B = await load(meadow, 12288);
const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;
const hash = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };
const noise = (x) => { const i = Math.floor(x); return mix(hash(i), hash(i + 1), smooth(0, 1, x - i)); };
function pick(I, x, y, wrap, o) {
  y = Math.min(I.h - 1.001, Math.max(0, y)); if (!wrap) x = Math.min(I.w - 1.001, Math.max(0, x));
  const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j, m = (k) => ((k % I.w) + I.w) % I.w;
  const a = (j * I.w + m(i)) * 3, b = (j * I.w + m(i + 1)) * 3, c = a + I.w * 3, e = b + I.w * 3;
  for (let k = 0; k < 3; k++) o[k] = mix(mix(I.d[a + k], I.d[b + k], fx), mix(I.d[c + k], I.d[e + k], fx), fy) / 255;
}

// Where the sky ends in each column of the photograph.
const ridge = new Float32Array(A.w);
for (let x = 0; x < A.w; x++) { let y = 0; while (y < A.h - 1) { const i = (y * A.w + x) * 3; if (A.d[i + 2] < A.d[i] + 45 || A.d[i + 2] < 100) break; y++; } ridge[x] = y; }

for (const [kind, v] of Object.entries(VIEWS)) {
  const hill = HILL[kind], W = Math.round(v.w * +scale), H = Math.round((W * (v.top - v.bottom)) / (2 * v.side)), f = A.w / 2 / Math.tan((hill.across / 2) * D);
  const day = Buffer.alloc(W * H * 3), dusk = Buffer.alloc(W * H * 3), p = [0, 0, 0], q = [0, 0, 0];
  for (let x = 0; x < W; x++) {
    const az = ((x + 0.5) / W) * 2 * v.side - v.side;
    // Past the photograph's edge it runs back the other way.
    let px = SUMMIT.x * A.w + f * (az - hill.az) * D * 1.04; const span = A.w - 1; px = Math.abs(px); if (px > span) px = 2 * span - px;
    const edge = LAWN.edge + 0.5 * (noise(az * 0.13 + 9) - 0.5) + 0.35 * (noise(az * 2.1) - 0.5) + 0.35 * (noise(az * 17) - 0.5) + 0.25 * (noise(az * 43) - 0.5);
    for (let y = 0; y < H; y++) {
      const el = v.top - ((y + 0.5) / H) * (v.top - v.bottom), o = (y * W + x) * 3, k = smooth(edge + 0.12, edge - 0.12, el);
      let sky = 0;
      if (k < 1) {
        const py = SUMMIT.y * A.h + f * (hill.el - el) * D * 1.0;
        pick(A, px, py, false, p);
        sky = py < 0 ? 1 : smooth(3, -3, py - ridge[Math.min(A.w - 1, Math.round(px))]);
      }
      if (k > 0) pick(B, (((LAWN.turn + az) / 360 + 1) % 1) * B.w, ((90 - el - LAWN.drop) / 180) * B.h, true, q);
      const m = 0.3 * q[0] + 0.6 * q[1] + 0.1 * q[2]; for (let c = 0; c < 3; c++) q[c] = mix(m, q[c], 0.8) * [0.8, 0.84, 0.86][c]; // the mountain's greens are cooler
      const up = smooth(-2, v.top + 4, el);
      for (let c = 0; c < 3; c++) {
        // Morning: a paler sky low down, and a little air in front of the mountain.
        const far = mix(p[c], [0.75, 0.83, 0.92][c], 0.1), blue = mix([0.78, 0.87, 0.95][c], [0.34, 0.56, 0.84][c], up);
        day[o + c] = 255 * Math.min(1, mix(mix(far, blue, sky), q[c], k));
      }
      // Dusk: the last light on the snow, everything else blue and dim.
      const lum = 0.3 * p[0] + 0.6 * p[1] + 0.1 * p[2], snow = smooth(0.45, 0.8, lum) * mix(0.25, 1, smooth(2, hill.el, el)), g = 0.3 * q[0] + 0.6 * q[1] + 0.1 * q[2];
      for (let c = 0; c < 3; c++) {
        const far = mix(mix(lum, p[c], 0.5) * [0.3, 0.36, 0.5][c] + [0.03, 0.045, 0.075][c], Math.pow(lum, 1.6) * [0.92, 0.66, 0.66][c], snow * 0.8);
        const glow = mix([0.93, 0.62, 0.5][c], [0.2, 0.25, 0.45][c], Math.pow(up, 0.7)), lawn = mix(g, q[c], 0.6) * [0.3, 0.37, 0.43][c];
        dusk[o + c] = 255 * Math.min(1, mix(mix(far, glow, sky), lawn, k));
      }
    }
  }
  for (const [hour, b] of [['morning', day], ['dusk', dusk]]) {
    const r = await sharp(b, { raw: { width: W, height: H, channels: 3 } }).webp({ quality: 74 }).toFile(`${out}/clearing-${kind}-${hour}.webp`);
    console.log(kind, hour, W, H, Math.round(r.size / 1024) + ' KB');
  }
}
