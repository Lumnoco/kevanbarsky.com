// Polly's Escape (KEV-431): the pixel sprites, ported from the approved concept page.
// Every sprite is a small grid of palette keys drawn in code; nothing is loaded. Polly and Zoë
// share one dog generator (a 40×32 grid, paws on row 30); the toys are string pictures.
// Each grid gets a 1-px dark outline ('O') around its silhouette, the 16-bit way.

export type Grid = { w: number; h: number; g: (string | null)[] };
type Paint = string | ((x: number, y: number) => string);
export type Palette = Record<string, Paint>;
export type Pose = 'idle' | 'run' | 'jump' | 'hit' | 'brace' | 'yawn';

export const hash = (x: number, y: number, s = 0) => {
  let h = (x * 374761393 + y * 668265263 + s * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
};

interface DogCfg {
  bx0: number; bodyW: number; bodyH: number; legLen: number;
  tail: 'plume' | 'low'; ears: 'fold' | 'aussie';
  beard?: boolean; brows?: boolean; stripe?: boolean; scruff?: boolean;
  jacket?: boolean; zoe?: boolean; legColor?: string;
}

/** One dog frame. `f` is the run-cycle frame (0–3). */
function dog(cfg: DogCfg, pose: Pose, f = 0): Grid {
  const W = 40, H = 32, G = 30;
  const g: (string | null)[] = new Array(W * H).fill(null);
  const set = (x: number, y: number, c: string | null) => {
    x = Math.round(x); y = Math.round(y);
    if (x >= 0 && y >= 0 && x < W && y < H) g[y * W + x] = c;
  };
  const get = (x: number, y: number) => (x >= 0 && y >= 0 && x < W && y < H ? g[y * W + x] : null);
  const rect = (x0: number, y0: number, x1: number, y1: number, c: string | null) => {
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) set(x, y, c);
  };
  const seg = (x0: number, y0: number, x1: number, y1: number, c: string, t = 2) => {
    const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0)) || 1;
    for (let i = 0; i <= n; i++) {
      const x = Math.round(x0 + ((x1 - x0) * i) / n), y = Math.round(y0 + ((y1 - y0) * i) / n);
      rect(x, y, x + t - 1, y, c);
    }
  };
  const L = cfg.legLen, bh = cfg.bodyH, bx0 = cfg.bx0, bx1 = bx0 + cfg.bodyW;
  const bob = pose === 'run' ? (f % 2 ? -1 : 0) : 0;
  const bottom = G - L + bob - (pose === 'jump' ? 1 : 0), top = bottom - bh + 1;
  const open = pose === 'hit' || pose === 'yawn';
  const hx = bx1 - 1, ht = top - 6 + (pose === 'hit' ? 1 : pose === 'yawn' ? -1 : 0);
  const a = (f / 4) * Math.PI * 2;
  const legs = [
    { x: bx0 + 1, ph: 0, far: 1, back: 1 }, { x: bx0 + 3, ph: Math.PI, far: 0, back: 1 },
    { x: bx1 - 4, ph: Math.PI / 2, far: 1, back: 0 }, { x: bx1 - 2, ph: Math.PI * 1.5, far: 0, back: 0 },
  ];
  for (const lg of legs) {
    let px = lg.x, py = G;
    if (pose === 'run') { px += Math.round(3 * Math.sin(a + lg.ph)); py -= Math.max(0, Math.round(2.6 * Math.cos(a + lg.ph))); }
    else if (pose === 'jump') { px += lg.back ? -5 : 5; py = bottom + (lg.back ? 7 : 5); }
    else if (pose === 'hit' || pose === 'brace') { px += lg.back ? -3 : 3; }
    const kx = (lg.x + px) / 2 + (lg.back ? 1 : -1), ky = (bottom + py) / 2, c = lg.far ? 'S' : cfg.legColor || 'C';
    seg(lg.x, bottom, kx, ky, c); seg(kx, ky, px, py, c);
    rect(Math.round(px), Math.round(py), Math.round(px) + 2, Math.round(py), c);
  }
  const wag = pose === 'run' ? f % 2 : 0;
  if (cfg.tail === 'plume') {
    seg(bx0 + 1, top + 1, bx0 - 3, top - 4 - wag, 'C');
    set(bx0 - 4, top - 5 - wag, 'C'); set(bx0 - 5, top - 4 - wag, 'C'); set(bx0 - 3, top - 6 - wag, 'C');
    set(bx0 - 5, top - 6 - wag, 'C'); set(bx0 - 6, top - 3 - wag, 'C');
  } else {
    for (let i = 0; i < 7; i++) {
      const x = bx0 + 1 - i, y = top + 1 + Math.min(i, 3) - Math.max(0, i - 4) + wag * (i > 3 ? 1 : 0);
      rect(x, y, x, y + (i < 5 ? 3 : 2), 'C');
    }
    set(bx0 - 6, top + 1 + wag, 'C'); set(bx0 - 4, top + 6, 'C'); set(bx0 - 2, top + 6, 'C');
  }
  rect(bx0, top, bx1, bottom, 'C'); set(bx0, top, null); set(bx0, bottom, null);
  rect(bx1 - 1, top + 1, bx1 + 1, bottom - 1, 'C');
  rect(bx0 + 2, bottom, bx1 - 2, bottom, 'S');
  if (cfg.stripe) rect(bx0 + 2, top, bx1 - 2, top, 'T');
  if (cfg.zoe) rect(bx1 - 1, top + 2, bx1 + 1, bottom - 1, 'X');
  if (cfg.jacket) {
    rect(bx0 + 3, top, bx1 - 2, bottom - 1, 'J'); rect(bx0 + 3, bottom - 1, bx1 - 2, bottom - 1, 'j');
    rect(bx1 - 3, top, bx1 - 3, bottom - 1, 'j');
  }
  rect(bx1 - 1, ht + 5, bx1 + 1, top + 1, cfg.zoe ? 'X' : 'C');
  rect(hx, ht, hx + 6, ht + 7, 'C'); set(hx, ht, null); set(hx + 6, ht, null);
  rect(hx + 6, ht + 4, hx + 10, ht + 7, cfg.zoe ? 'X' : 'C');
  if (cfg.zoe) { rect(hx + 4, ht + 5, hx + 6, ht + 7, 'R'); rect(hx + 6, ht + 1, hx + 6, ht + 3, 'X'); }
  set(hx + 10, ht + 4, 'N'); set(hx + 11, ht + 4, 'N'); set(hx + 11, ht + 5, 'N'); set(hx + 10, ht + 5, 'N');
  if (pose === 'hit') { set(hx + 4, ht + 3, 'E'); set(hx + 5, ht + 3, 'E'); rect(hx + 3, ht + 2, hx + 6, ht + 2, 'S'); }
  else if (pose === 'yawn') { rect(hx + 4, ht + 3, hx + 5, ht + 3, 'S'); } // eyes squeezed shut
  else { set(hx + 5, ht + 3, 'E'); if (cfg.brows) { set(hx + 4, ht + 2, 'S'); set(hx + 5, ht + 2, 'S'); set(hx + 6, ht + 2, 'S'); set(hx + 6, ht + 1, 'C'); } }
  if (cfg.beard) { rect(hx + 6, ht + 8, hx + 9, ht + 8, 'C'); if (!open) { set(hx + 7, ht + 9, 'C'); set(hx + 9, ht + 9, 'C'); } }
  if (pose === 'hit') {
    // the snaggle-toothed "NO." snarl
    rect(hx + 7, ht + 6, hx + 10, ht + 8, 'D'); set(hx + 7, ht + 6, 'W'); set(hx + 9, ht + 6, 'W'); set(hx + 8, ht + 6, 'G');
    set(hx + 10, ht + 6, 'G'); set(hx + 8, ht + 8, 'W'); set(hx + 10, ht + 8, 'W'); set(hx + 9, ht + 7, 'G');
  } else if (pose === 'yawn') {
    // the giant yawn: jaw dropped, tongue curled
    rect(hx + 7, ht + 6, hx + 11, ht + 9, 'D'); rect(hx + 8, ht + 8, hx + 10, ht + 9, 'G'); set(hx + 11, ht + 6, 'W');
    rect(hx + 7, ht + 10, hx + 10, ht + 10, 'C');
  } else { set(hx + 8, ht + 7, 'S'); set(hx + 9, ht + 7, 'S'); }
  if (cfg.ears === 'fold') {
    if (pose === 'hit') { set(hx, ht - 1, 'C'); set(hx - 1, ht - 1, 'C'); set(hx - 2, ht, 'C'); set(hx, ht, 'P'); }
    else { rect(hx + 1, ht - 2, hx + 2, ht - 1, 'C'); set(hx + 3, ht - 2, 'C'); set(hx + 3, ht - 1, 'P'); set(hx + 4, ht - 1, 'C'); set(hx + 4, ht, 'P'); }
  } else {
    rect(hx + 1, ht - 1, hx + 3, ht - 1, 'K'); rect(hx + 1, ht - 2, hx + 2, ht - 2, 'K'); set(hx + 1, ht - 3, 'K'); set(hx + 3, ht, 'K');
  }
  if (cfg.scruff) {
    for (let x = 0; x < W; x++) {
      let y = 0;
      while (y < H && !get(x, y)) y++;
      if (y > 0 && y < H && get(x, y) === 'C' && hash(x, 7) < 0.5) set(x, y - 1, 'C');
    }
    for (let y = bottom + 2; y < G - 1; y++) for (let x = 1; x < W; x++) if (get(x, y) === 'C' && !get(x - 1, y) && hash(x, y) < 0.18) set(x - 1, y, 'C');
    for (let x = bx0 + 1; x < bx1; x++) if (!get(x, bottom + 1) && hash(x, 3) < 0.45) set(x, bottom + 1, 'S');
    set(hx + 11, ht + 7, 'C');
  }
  return outline({ w: W, h: H, g });
}

function outline(sp: Grid): Grid {
  const { w: W, h: H, g } = sp;
  const get = (x: number, y: number) => (x >= 0 && y >= 0 && x < W && y < H ? g[y * W + x] : null);
  const out = g.slice();
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    if (g[y * W + x]) continue;
    if (get(x - 1, y) || get(x + 1, y) || get(x, y - 1) || get(x, y + 1)) out[y * W + x] = 'O';
  }
  return { w: W, h: H, g: out };
}

/** Zoë is about twice Polly's size: her frame drawn at 2× (80×64, paws on row 61), re-outlined at
 *  1 px so the outline and her merle stay as fine as Polly's pixels. */
function big(sp: Grid): Grid {
  const W = sp.w * 2, H = sp.h * 2, g: (string | null)[] = new Array(W * H).fill(null);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const k = sp.g[(y >> 1) * sp.w + (x >> 1)];
    g[y * W + x] = k === 'O' ? null : k;
  }
  return outline({ w: W, h: H, g });
}

/** A picture from rows of palette keys ('.' = empty), with a 1-px margin for the outline. */
export function strSprite(rows: string[], ink = true): Grid {
  const H = rows.length + 2, W = Math.max(...rows.map((r) => r.length)) + 2;
  const g: (string | null)[] = new Array(W * H).fill(null);
  rows.forEach((r, y) => [...r].forEach((ch, x) => { if (ch !== '.') g[(y + 1) * W + x + 1] = ch; }));
  return ink ? outline({ w: W, h: H, g }) : { w: W, h: H, g };
}

export function toCanvas(sp: Grid, pal: Palette, flip = false): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = sp.w; c.height = sp.h;
  const x = c.getContext('2d')!;
  for (let y = 0; y < sp.h; y++) for (let i = 0; i < sp.w; i++) {
    const k = sp.g[y * sp.w + i];
    if (!k) continue;
    const v = pal[k];
    x.fillStyle = typeof v === 'function' ? v(i, y) : v || '#f0f';
    x.fillRect(flip ? sp.w - 1 - i : i, y, 1, 1);
  }
  return c;
}

/** A white silhouette of a sprite, for hit blinks and the shield glow. */
export function tint(src: HTMLCanvasElement, color: string): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = src.width; c.height = src.height;
  const x = c.getContext('2d')!;
  x.drawImage(src, 0, 0);
  x.globalCompositeOperation = 'source-in';
  x.fillStyle = color;
  x.fillRect(0, 0, c.width, c.height);
  return c;
}

const POLLY: DogCfg = { bx0: 8, bodyW: 14, bodyH: 6, legLen: 11, tail: 'plume', ears: 'fold', beard: true, brows: true, stripe: true, scruff: true };
const POLLY_J: DogCfg = { ...POLLY, jacket: true };
/** Zoë: the bigger dog, merle with a white blaze and a low tail. */
const ZOE: DogCfg = { bx0: 7, bodyW: 20, bodyH: 10, legLen: 9, tail: 'low', ears: 'aussie', zoe: true, legColor: 'X' };
/** Both dogs small enough for the mini rack's LED panel (rack-dogs.ts), Zoë still clearly the bigger one. `step` 0 to 3 of a trot, or standing. */
export const panelDog = (who: 'zoe' | 'polly', step?: number): Grid =>
  dog(who === 'zoe' ? ZOE : { ...POLLY, bodyW: 11, bodyH: 5, legLen: 6, scruff: false }, step === undefined ? 'idle' : 'run', step);
export const POLLY_PAL: Palette = {
  C: '#f6f4ef', S: '#cdc8c0', T: '#e8d3a6', O: '#57535e', P: '#e8a99b', N: '#6f403b', E: '#24170f',
  D: '#3b1d22', W: '#ffffff', G: '#e48f9a', J: '#d0612a', j: '#9a4119',
};
export const ZOE_PAL: Palette = {
  C: (x, y) => { const h = hash(x >> 1, y >> 1, 9); return h < 0.3 ? '#2a2d34' : h < 0.62 ? '#7c8894' : '#a9b3bc'; },
  S: '#5b6470', O: '#26232c', K: '#1f2127', R: '#b5662f', X: '#f3f1ec', N: '#1f1f22', E: '#4a2a14', T: '#a9b3bc',
};

export type ToyKind = 'eagle' | 'mug' | 'bone' | 'cheese' | 'dragon';
export const TOYS: Record<ToyKind, { name: string; pal: Palette; rows: string[] }> = {
  eagle: { name: 'Eagle', pal: { h: '#f7f5ef', b: '#6b4226', B: '#8a5a36', y: '#e8b33a', k: '#1d140e', O: '#3a2a20' }, rows: [
    '....hhhh......', '...hhhhhh.....', '...hhkhhhyy...', '...hhhhhhyyy..', '....hhhhhy....', '...bbbbbb.....',
    '..bBbbbbbB....', '.bBbbbbbbbB...', 'bBBbbbbbbbBB..', 'bB..bbbbb..Bb.', '....bbbbb.....', '....bbbbb.....', '.....y..y.....', '....yy..yy....'] },
  // a plush to-go coffee cup: domed lid, a little face, a cardboard sleeve
  mug: { name: 'Coffee cup plush', pal: { l: '#f4f1ea', L: '#cfc8ba', c: '#ece6d8', e: '#24170f', p: '#e8a99b', m: '#6f403b', s: '#b07a45', S: '#8a5a36', O: '#4b4a52' }, rows: [
    '....lllll....', '..lllllllll..', '.LLLLLLLLLLL.', '..ccccccccc..', '..ceccccecc..', '..pccmmccpc..',
    '..sssssssss..', '..sSsSsSsSs..', '..sssssssss..', '...ccccccc...', '...ccccccc...', '....ccccc....'] },
  bone: { name: 'Nylabone', pal: { n: '#ede4d0', d: '#cfc3a8', O: '#6a6152' }, rows: [
    '.nn........nn.', 'nnnn......nnnn', 'nnnnnnnnnnnnnn', '.ndnnnnnnnndn.', 'nnnnnnnnnnnnnn', 'nnnn......nnnn', '.nn........nn.'] },
  cheese: { name: 'Dehydrated cheese', pal: { c: '#f2b84b', d: '#d48d22', O: '#7a4e14' }, rows: [
    '...ccc........', '..cccccc......', '..ccdcccc.....', '...ccccc......', '.........cc...', '.cccc...cccc..', 'cccccc..ccdc..',
    'ccdcccc..cc...', '.ccccc........'] },
  dragon: { name: 'Blue dragon', pal: { g: '#4f8fc9', G: '#3a6fa3', w: '#9cc6e8', k: '#13202c', t: '#f0d27a', O: '#1e3550' }, rows: [
    '.........t.t..', '.........gggg.', '..ww....gkggg.', '.www....gggggg', 'wwww...gggg...', 'wwwwgggggg....', '.wwgGGgggg....',
    '..gggggggg....', '.gggggggggg...', '.gg.gg..gg.gg.', 'gg............'] },
};

export interface Frames {
  run: HTMLCanvasElement[]; jrun: HTMLCanvasElement[];
  idle: HTMLCanvasElement; yawn: HTMLCanvasElement; jump: HTMLCanvasElement; jjump: HTMLCanvasElement;
  hit: HTMLCanvasElement; brace: HTMLCanvasElement; zoe: HTMLCanvasElement; zoeBrace: HTMLCanvasElement;
  /** Zoë (all 80×64, twice Polly's size): facing left with the resume, and her run cycle. */
  zoeLeft: HTMLCanvasElement; zrun: HTMLCanvasElement[];
  toys: Record<ToyKind, HTMLCanvasElement>;
}

/** Polly's head from the idle frame (outlined), for the flat footer face. Pure data: no DOM. */
export function pollyFace(): { w: number; h: number; px: { x: number; y: number; c: string; ear: boolean }[] } {
  const sp = dog(POLLY, 'idle');
  // the head occupies x 18–33, y 4–19 of the 40×32 idle frame
  const x0 = 18, y0 = 4, w = 16, h = 15, px: { x: number; y: number; c: string; ear: boolean }[] = [];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = sp.g[(y0 + y) * sp.w + x0 + x];
    if (!k) continue;
    const c = POLLY_PAL[k];
    px.push({ x, y, c: typeof c === 'string' ? c : '#f0f', ear: y <= 4 && x >= 2 && x <= 8 });
  }
  return { w, h, px };
}

/** Build every frame once (a few ms). */
export function buildFrames(): Frames {
  const run: HTMLCanvasElement[] = [], jrun: HTMLCanvasElement[] = [], zrun: HTMLCanvasElement[] = [];
  for (let f = 0; f < 4; f++) {
    run.push(toCanvas(dog(POLLY, 'run', f), POLLY_PAL)); jrun.push(toCanvas(dog(POLLY_J, 'run', f), POLLY_PAL));
    zrun.push(toCanvas(big(dog(ZOE, 'run', f)), ZOE_PAL));
  }
  const toys = {} as Record<ToyKind, HTMLCanvasElement>;
  for (const k of Object.keys(TOYS) as ToyKind[]) toys[k] = toCanvas(strSprite(TOYS[k].rows), TOYS[k].pal);
  return {
    run, jrun,
    idle: toCanvas(dog(POLLY, 'idle'), POLLY_PAL), yawn: toCanvas(dog(POLLY, 'yawn'), POLLY_PAL),
    jump: toCanvas(dog(POLLY, 'jump'), POLLY_PAL), jjump: toCanvas(dog(POLLY_J, 'jump'), POLLY_PAL),
    hit: toCanvas(dog(POLLY, 'hit'), POLLY_PAL), brace: toCanvas(dog(POLLY_J, 'brace'), POLLY_PAL),
    zoe: toCanvas(big(dog(ZOE, 'idle')), ZOE_PAL), zoeBrace: toCanvas(big(dog(ZOE, 'brace')), ZOE_PAL, true),
    zoeLeft: toCanvas(big(dog(ZOE, 'idle')), ZOE_PAL, true), zrun,
    toys,
  };
}
