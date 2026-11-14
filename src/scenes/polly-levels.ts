// Polly's Escape (KEV-431): the level data and the art drawn in code (obstacles, hand touches).
// Backgrounds come from the Blender pipeline (blender/polly/*.py → public/polly/*.png); this file
// adds the hand touches on top: edge cleanup and rim highlights at load, then animated steam, glow
// and dust each frame. Level x is in game pixels (1 px = 1.5 cm in the Blender set).
import type { ToyKind } from './polly-sprites';

export const W = 320, H = 180, GROUND = 150;
export type Draw = CanvasRenderingContext2D;
export type ObKind = 'bottle' | 'puddle' | 'basket' | 'tub' | 'towel';

export interface ObSpec { kind: ObKind; x: number }
export interface ToySpec { kind: ToyKind; x: number; y: number }
export interface LevelArt {
  room: HTMLCanvasElement; outside: HTMLCanvasElement; fore: HTMLCanvasElement;
}
export interface Level {
  n: number;
  title: string;          // "Bath time"
  place: string;          // announced: "the house"
  strip: string;          // public/polly/<strip>-{room,outside,fore}.png
  length: number;         // room strip width
  obstacles: ObSpec[];
  toys: ToySpec[];
  /** Screen x where Polly leaves (the dog door), once the scroll has stopped at length - W. */
  exitX: number;
  /** Animated hand touches drawn over the room layer; `s` = scroll, `t` = world time. */
  touches(g: Draw, s: number, t: number): void;
  /** Drawn over Polly at the exit (the dog-door flap), `k` = 0..1 how far it has swung. */
  exitFlap(g: Draw, s: number, k: number): void;
}

// ---------------- tiny drawing kit ----------------
export const rect = (g: Draw, x: number, y: number, w: number, h: number, c: string) => {
  g.fillStyle = c;
  g.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
};
export const disc = (g: Draw, cx: number, cy: number, r: number, c: string) => {
  for (let y = -r; y <= r; y++) {
    const w = Math.round(Math.sqrt(r * r - y * y));
    rect(g, cx - w, cy + y, w * 2 + 1, 1, c);
  }
};

/** A sprite drawn by `paint` into a w×h canvas, then given a 1-px dark outline. */
export function outlined(w: number, h: number, paint: (g: Draw) => void, ink = '#3b3440'): HTMLCanvasElement {
  const src = document.createElement('canvas');
  src.width = w; src.height = h;
  paint(src.getContext('2d')!);
  const c = document.createElement('canvas');
  c.width = w + 2; c.height = h + 2;
  const g = c.getContext('2d')!;
  const a = src.getContext('2d')!.getImageData(0, 0, w, h).data;
  const on = (x: number, y: number) => x >= 0 && y >= 0 && x < w && y < h && a[(y * w + x) * 4 + 3] > 127;
  g.fillStyle = ink;
  for (let y = -1; y <= h; y++) for (let x = -1; x <= w; x++) {
    if (on(x, y)) continue;
    if (on(x - 1, y) || on(x + 1, y) || on(x, y - 1) || on(x, y + 1)) g.fillRect(x + 1, y + 1, 1, 1);
  }
  g.drawImage(src, 1, 1);
  return c;
}

// ---------------- obstacles ----------------
export interface ObArt { w: number; h: number; frames: HTMLCanvasElement[]; ground?: boolean }

export function buildObstacles(): Record<ObKind | 'heap', ObArt> {
  const bottle = (body: string, dark: string, cap: string) => outlined(8, 16, (g) => {
    rect(g, 3, 0, 2, 3, cap); rect(g, 2, 1, 4, 2, cap);
    rect(g, 3, 3, 2, 1, body); rect(g, 1, 4, 6, 1, body); rect(g, 0, 5, 8, 11, body);
    rect(g, 1, 6, 6, 5, '#fff3f7'); rect(g, 2, 7, 3, 1, dark); rect(g, 2, 9, 4, 1, dark);
    rect(g, 0, 5, 1, 11, dark); rect(g, 6, 12, 1, 3, '#ffffff');
  });
  const basket = outlined(28, 19, (g) => {
    rect(g, 1, 4, 26, 15, '#b8915a');
    for (let i = 2; i < 27; i += 4) rect(g, i, 4, 1, 15, '#94703f');
    for (let j = 7; j < 19; j += 4) rect(g, 1, j, 26, 1, '#94703f');
    rect(g, 0, 3, 28, 2, '#d8c49a');
    rect(g, 3, 0, 12, 4, '#e0b04a'); rect(g, 15, 1, 9, 3, '#5b7fa8'); rect(g, 6, 1, 4, 1, '#f2cf72');
  });
  const tub = (k: number) => outlined(28, 18, (g) => {
    // a blue plastic dog-wash tub, heaped with suds
    rect(g, 1, 6, 26, 12, '#3d6fa8'); rect(g, 0, 5, 28, 2, '#5b8cc4'); rect(g, 2, 9, 24, 1, '#5b8cc4');
    rect(g, 3, 15, 22, 2, '#2f5788');
    for (let i = 0; i < 7; i++) {
      const x = 2 + i * 4, r = 2 + ((i + k) % 2);
      disc(g, x + 1, 5 - r + 1, r, i % 2 ? '#f4f7fa' : '#dde8f0');
    }
  });
  const puddle = outlined(26, 3, (g) => {
    rect(g, 2, 0, 22, 3, '#8ec3d8'); rect(g, 0, 1, 26, 2, '#8ec3d8'); rect(g, 5, 0, 8, 1, '#d8f0f8'); rect(g, 16, 2, 5, 1, '#d8f0f8');
  }, '#4f7f96');
  const towel = (k: number) => outlined(16, 9, (g) => {
    // flapping in flight
    const c = '#d2612a', d = '#a8461c';
    if (k) { rect(g, 0, 2, 16, 5, c); rect(g, 0, 2, 16, 1, d); rect(g, 2, 7, 4, 2, c); rect(g, 10, 0, 4, 2, c); }
    else { rect(g, 0, 3, 16, 4, c); rect(g, 1, 6, 14, 1, d); rect(g, 3, 0, 5, 3, c); rect(g, 9, 7, 5, 2, c); }
    for (let x = 1; x < 16; x += 3) rect(g, x, 4, 1, 1, '#f2b07a');
  });
  const heap = outlined(18, 7, (g) => {
    rect(g, 2, 2, 14, 5, '#d2612a'); rect(g, 0, 4, 18, 3, '#d2612a'); rect(g, 5, 0, 7, 3, '#d2612a');
    rect(g, 0, 6, 18, 1, '#a8461c'); rect(g, 6, 1, 4, 1, '#f2b07a'); rect(g, 3, 4, 5, 1, '#a8461c');
  });
  return {
    bottle: { w: 10, h: 18, frames: [bottle('#e98bb0', '#c76a90', '#4fb3b0'), bottle('#5fb1ac', '#3f8f8a', '#e6c25a')] },
    basket: { w: 30, h: 21, frames: [basket] },
    tub: { w: 30, h: 20, frames: [tub(0), tub(1)] },
    puddle: { w: 28, h: 5, frames: [puddle], ground: true },
    towel: { w: 18, h: 11, frames: [towel(0), towel(1)] },
    heap: { w: 20, h: 9, frames: [heap] },
  };
}

// ---------------- hand touches at load ----------------
/** Edge cleanup and rim highlights on a pixelized layer (one pass when the level loads). */
export function touchUp(img: HTMLImageElement): HTMLCanvasElement {
  const c = document.createElement('canvas');
  c.width = img.naturalWidth; c.height = img.naturalHeight;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.drawImage(img, 0, 0);
  const w = c.width, h = c.height;
  const im = g.getImageData(0, 0, w, h), d = im.data, src = new Uint8ClampedArray(d);
  const key = (i: number) => (src[i] << 16) | (src[i + 1] << 8) | src[i + 2];
  const isInk = (i: number) => src[i + 3] > 127 && src[i] < 60 && src[i + 1] < 50 && src[i + 2] < 50;
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
    const i = (y * w + x) * 4;
    if (src[i + 3] < 128) continue;
    // cleanup: a lone pixel whose four neighbours all agree takes their colour
    const n = [i - 4, i + 4, i - w * 4, i + w * 4];
    if (n.every((j) => src[j + 3] > 127)) {
      const k0 = key(n[0]);
      if (k0 !== key(i) && n.every((j) => key(j) === k0)) { d[i] = src[n[0]]; d[i + 1] = src[n[0] + 1]; d[i + 2] = src[n[0] + 2]; continue; }
    }
    // rim light: the first pixel under a top outline catches the light (warm, one light direction)
    if (!isInk(i) && isInk(i - w * 4) && (src[i] + src[i + 1] + src[i + 2]) > 150) {
      d[i] = Math.min(255, src[i] * 1.18 + 14); d[i + 1] = Math.min(255, src[i + 1] * 1.14 + 10); d[i + 2] = Math.min(255, src[i + 2] * 1.06 + 4);
    }
  }
  g.putImageData(im, 0, 0);
  return c;
}

// ---------------- level 1: bath time (the house) ----------------
// Room x ranges (640 px each): bathroom 0, hallway 640, living 1280, dining 1920, kitchen 2560, mudroom 3200.
const steam = (g: Draw, s: number, t: number, x0: number, y0: number, n: number, spread: number, alpha: number) => {
  for (let i = 0; i < n; i++) {
    const life = (t * 0.25 + i / n) % 1;
    const x = x0 + Math.sin(i * 2.3 + t * 0.8) * spread * life + (i % 3 - 1) * 6 - s;
    const y = y0 - life * 70;
    if (x < -20 || x > W + 20) continue;
    g.globalAlpha = alpha * Math.sin(life * Math.PI);
    disc(g, x, y, 3 + Math.round(life * 6), '#f4f8f8');
  }
  g.globalAlpha = 1;
};
const motes = (g: Draw, s: number, t: number, x0: number, w: number) => {
  // dust drifting in a slanted sunbeam from a window
  const sx = x0 - s;
  if (sx > W + 40 || sx + w < -60) return;
  g.globalAlpha = 0.1;
  for (let y = 40; y < GROUND; y += 2) rect(g, sx + (y - 40) * 0.45, y, w, 2, '#fff2c8');
  g.globalAlpha = 0.7;
  for (let i = 0; i < 14; i++) {
    const y = 40 + ((i * 37 + t * 6) % 105), x = sx + (y - 40) * 0.45 + ((i * 23 + Math.sin(t + i) * 4) % w);
    rect(g, x, y, 1, 1, '#fff6d8');
  }
  g.globalAlpha = 1;
};

export const LEVEL1: Level = {
  n: 1, title: 'Bath time', place: 'the house', strip: 'house', length: 3840,
  obstacles: ([
    // bathroom: out of the tub and across the wet floor
    ['tub', 330], ['bottle', 470], ['puddle', 570],
    // hallway: towels thrown after her
    ['towel', 760], ['bottle', 880], ['basket', 990], ['towel', 1110], ['puddle', 1200],
    // living room
    ['basket', 1400], ['bottle', 1500], ['bottle', 1524], ['puddle', 1630], ['basket', 1740], ['towel', 1840],
    // dining room
    ['basket', 2040], ['bottle', 2130], ['puddle', 2220], ['basket', 2320], ['bottle', 2410], ['bottle', 2434],
    // kitchen: a row of shampoo for the dragon to burn
    ['bottle', 2640], ['bottle', 2664], ['bottle', 2740], ['basket', 2820], ['puddle', 2890], ['towel', 2980], ['bottle', 3080],
    // mudroom: the last barrage before the dog door
    ['towel', 3260], ['towel', 3330], ['basket', 3410], ['puddle', 3480], ['bottle', 3540],
  ] as [ObKind, number][]).map(([kind, x]) => ({ kind, x })),
  toys: [
    { kind: 'bone', x: 620, y: 110 },    // shield, before the towels
    { kind: 'cheese', x: 1260, y: 116 }, // zoomies through the living room
    { kind: 'eagle', x: 1900, y: 98 },   // fly over the dining room
    { kind: 'dragon', x: 2520, y: 110 }, // burn the kitchen's shampoo row
    { kind: 'mug', x: 3150, y: 114 },    // slow the mudroom's flying towels
  ],
  exitX: 190,
  touches(g, s, t) {
    // bathroom steam, thinning out as she leaves the bathroom
    const fade = Math.max(0, Math.min(1, 1 - (s - 500) / 700));
    if (fade > 0) {
      steam(g, s, t, 70, 130, 16, 30, 0.35 * fade);
      steam(g, s, t * 0.8 + 3, 200, 140, 10, 40, 0.22 * fade);
      g.globalAlpha = 0.12 * fade;
      rect(g, 0, 0, W, H, '#e8f2f2');
      g.globalAlpha = 1;
    }
    // living-room lamp glow, flickering softly
    const lx = 1643 - s;
    if (lx > -40 && lx < W + 40) {
      const f = 0.16 + Math.sin(t * 9) * 0.02 + Math.sin(t * 23) * 0.015;
      g.globalAlpha = f; disc(g, lx, 34, 22, '#ffd9a0');
      g.globalAlpha = f * 1.4; disc(g, lx, 34, 12, '#ffe9c0');
      g.globalAlpha = 1;
    }
    motes(g, s, t, 1350, 70);  // living-room window
    motes(g, s, t, 2160, 140); // dining-room window
    // kettle steam in the kitchen
    steam(g, s, t * 1.4, 2693, 62, 6, 10, 0.4);
  },
  exitFlap(g, s, k) {
    const x = 3710 - s, top = 92, h = 35;
    // the flap swings up and in: it gets shorter as it opens
    const fh = Math.max(2, Math.round(h * Math.cos(k * Math.PI * 0.45)));
    rect(g, x, top, 34, fh, '#2f3d4a');
    rect(g, x + 2, top + 2, 30, Math.max(0, fh - 4), '#4a5f72');
    rect(g, x, top + fh - 1, 34, 1, '#1d2730');
  },
};

export const LEVELS: Level[] = [LEVEL1];
