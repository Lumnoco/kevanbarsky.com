// Polly's Escape (KEV-431): the level data and the art drawn in code (obstacles, hand touches).
// Backgrounds come from the Blender pipeline (blender/polly/*.py → public/polly/*.png); this file
// adds the hand touches on top: edge cleanup and rim highlights at load, then animated steam, glow
// and dust each frame. Level x is in game pixels (1 px = 1.5 cm in the Blender set).
import type { ToyKind } from './polly-sprites';

export const W = 320, H = 180, GROUND = 150;
export type Draw = CanvasRenderingContext2D;
export type ObKind = 'bottle' | 'puddle' | 'basket' | 'tub' | 'towel' | 'clippers' | 'umbrella' | 'file' | 'brush' | 'comb' | 'drift' | 'wave';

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
  /** How she gets away: through the dog door (then shakes dry in the yard), under a blanket, or to Zoë (the finale). */
  exit: 'door' | 'blanket' | 'zoe';
  /** She wears her orange jacket (the beach). */
  jacket?: boolean;
  /** Sky drawn behind the far layer (the beach has no sky in its renders); `k` = 0..1 progress. */
  sky?(g: Draw, s: number, t: number, k: number): void;
  /** Screen x where Polly leaves, once the scroll has stopped at length - W. */
  exitX: number;
  /** Parallax of the far layer (the yard through the windows, the sky over the city). */
  farSpeed: number;
  /** Read out when she gets away. */
  escaped: string;
  /** Animated hand touches drawn over the room layer; `s` = scroll, `t` = world time. */
  touches(g: Draw, s: number, t: number): void;
  /** Weather drawn over everything but the foreground (rain). */
  weather?(g: Draw, s: number, t: number): void;
  /** The exit prop: the dog-door flap (k = 0..1 how far it has swung) or the blanket (k = 0..1 how hidden she is). */
  exitDraw(g: Draw, s: number, k: number, t: number): void;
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
  const clippers = (open: boolean) => outlined(22, 12, (g) => {
    // nail clippers snapping at curb height: red grips, steel jaws
    rect(g, 0, 7, 9, 3, '#c4402f'); rect(g, 0, 9, 9, 1, '#8a2a20'); rect(g, 8, 6, 3, 4, '#6b737a');
    rect(g, 10, 8, 12, 2, '#cfd5da'); rect(g, 10, 9, 12, 1, '#aeb6bd');
    if (open) { for (let i = 0; i < 11; i++) rect(g, 10 + i, 7 - Math.floor(i * 0.6), 1, 2, '#cfd5da'); rect(g, 0, 3, 8, 3, '#c4402f'); }
    else { rect(g, 10, 6, 12, 2, '#cfd5da'); rect(g, 0, 4, 9, 3, '#c4402f'); }
    rect(g, 19, 6, 1, 1, '#ffffff');
  });
  const umbrella = (open: boolean) => outlined(28, 28, (g) => {
    const a = '#2f4a6f', b = '#c4402f';
    rect(g, 13, 8, 2, 20, '#2b2b2b'); rect(g, 11, 26, 3, 2, '#2b2b2b');
    if (open) {
      // the canopy, popped open
      for (let y = 0; y < 11; y++) {
        const w = Math.round(Math.sqrt(121 - (11 - y) * (11 - y)) * 1.25);
        for (let x = 14 - w; x < 14 + w; x++) rect(g, x, 2 + y, 1, 1, Math.floor((x + 1) / 5) % 2 ? a : b);
      }
      for (let x = 0; x < 28; x += 5) rect(g, x, 13, 3, 1, '#1d2f48');
      rect(g, 13, 0, 2, 3, '#2b2b2b');
    } else { rect(g, 11, 2, 6, 14, a); rect(g, 12, 4, 4, 2, b); rect(g, 12, 10, 4, 2, b); rect(g, 13, 0, 2, 3, '#2b2b2b'); }
  });
  const file = (k: number) => outlined(18, 5, (g) => {
    // a rolling emery board
    rect(g, 0, 0, 18, 5, '#d98fa0'); rect(g, 0, 4, 18, 1, '#b86c80');
    for (let x = (k ? 1 : 3); x < 18; x += 4) { rect(g, x, 1, 1, 1, '#f4d0d8'); rect(g, x + 2, 3, 1, 1, '#9a5466'); }
  });
  const brush = (k: number) => outlined(16, 7, (g) => {
    // a hairbrush swooping like a gull: wooden back, pale bristles, wings of bristle tufts
    rect(g, 0, 2, 7, 2, '#8a5a36'); rect(g, 6, 1, 10, 4, '#a8743f'); rect(g, 7, 1, 8, 1, '#c99a5e');
    for (let x = 7; x < 15; x += 2) rect(g, x, 5, 1, 2, '#e8dfcf');
    if (k) { rect(g, 9, 0, 4, 1, '#e8dfcf'); } else { rect(g, 9, 6, 4, 1, '#e8dfcf'); }
  });
  const comb = outlined(16, 5, (g) => {
    rect(g, 0, 0, 16, 2, '#5b7fa8');
    for (let x = 0; x < 16; x += 2) rect(g, x, 2, 1, 3, '#5b7fa8');
    rect(g, 1, 0, 14, 1, '#8fb0cf');
  });
  const drift = outlined(32, 10, (g) => {
    rect(g, 0, 1, 32, 9, '#a89880'); rect(g, 0, 1, 32, 2, '#c4b49a'); rect(g, 0, 8, 32, 2, '#8a7a62');
    for (let x = 3; x < 28; x += 7) rect(g, x, 4 + (x % 3), 5, 1, '#8a7a62');
    rect(g, 28, 1, 4, 9, '#d4c4a8'); rect(g, 29, 4, 2, 3, '#a89880'); rect(g, 8, 0, 2, 1, '#a89880');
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
    clippers: { w: 24, h: 14, frames: [clippers(true), clippers(false)] },
    umbrella: { w: 30, h: 30, frames: [umbrella(false), umbrella(true)] },
    file: { w: 20, h: 7, frames: [file(0), file(1)] },
    brush: { w: 18, h: 9, frames: [brush(0), brush(1)] },
    comb: { w: 18, h: 7, frames: [comb] },
    drift: { w: 34, h: 12, frames: [drift] },
    wave: { w: 46, h: 5, frames: [], ground: true },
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
  exit: 'door', exitX: 190, farSpeed: 0.3,
  escaped: 'Polly escaped out the dog door and shook herself dry.',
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
  exitDraw(g, s, k) {
    const x = 3710 - s, top = 92, h = 35;
    // the flap swings up and in: it gets shorter as it opens
    const fh = Math.max(2, Math.round(h * Math.cos(k * Math.PI * 0.45)));
    rect(g, x, top, 34, fh, '#2f3d4a');
    rect(g, x + 2, top + 2, 30, Math.max(0, fh - 4), '#4a5f72');
    rect(g, x, top + fh - 1, 34, 1, '#1d2730');
  },
};

// ---------------- level 2: nail trim (a rainy Seattle sidewalk) ----------------
// Stretches (640 px each): front steps 0, hillside view 640, bus stop 1280, coffee shop 1920,
// storefronts 2560, café patio 3200. Foreground props pass at 560, 1180, 1700, 2280, 2600, 3120, 3460.
const BLANKET_X = 3720;
export function blanket(g: Draw, x: number, k: number, t: number) {
  // a soft tartan patio blanket heaped on the sidewalk, fringe at both ends; k > 0 means Polly is
  // under it: a dog-shaped lump that wiggles, with her plume of a tail poking out the back
  const w = 50, wig = k > 0 ? Math.sin(t * 14) * k : 0;
  const height = (i: number) => {
    const u = i / (w - 1);
    let h = 6 + Math.sin(u * Math.PI) * 6 + Math.max(0, Math.sin(u * 7)) * 1.5;   // a soft heap with a fold
    if (k > 0) h += k * (7 * Math.exp(-((u - 0.45) ** 2) / 0.04) + 5 * Math.exp(-((u - 0.8) ** 2) / 0.008)); // her back, her head
    return Math.round(h + (u > 0.25 && u < 0.92 ? wig : 0));
  };
  for (let i = 0; i < w; i++) {
    const h = height(i), top = GROUND - h;
    rect(g, x + i, top - 1, 1, 1, '#4a1f1c');                               // the outline along the top
    for (let y = top; y < GROUND; y++) {
      const fx = i + Math.round((GROUND - y) * 0.2), fy = y - top;           // the tartan follows the drape a little
      const vs = fx % 7 < 2, hs = fy % 7 < 2;
      let c = vs && hs ? '#f2e2bc' : vs || hs ? '#d9b98a' : '#b33f35';
      if (fx % 7 === 4 && !hs) c = '#7a2a25';                               // a thin dark thread
      if (y === top) c = vs ? '#fff0cc' : '#cc5a4c';                         // light along the top
      if (y >= GROUND - 2) c = vs ? '#b0956c' : '#7d2c26';                   // shadow where it meets the ground
      if (i > w * 0.6 && y > top + 2 && (i + y) % 5 === 0) c = '#8a3029';     // the folds' shaded side
      rect(g, x + i, y, 1, 1, c);
    }
  }
  rect(g, x - 1, GROUND - height(0), 1, height(0), '#4a1f1c'); rect(g, x + w, GROUND - height(w - 1), 1, height(w - 1), '#4a1f1c');
  for (let j = 0; j < 4; j++) {                                              // fringe tassels at both ends
    const y = GROUND - 1 - j * 2;
    rect(g, x - 3, y, 2, 1, '#e8d3a6'); rect(g, x + w + 1, y, 2, 1, '#e8d3a6');
  }
  if (k > 0.6) { rect(g, x - 4, GROUND - 8, 3, 2, '#f6f4ef'); rect(g, x - 6, GROUND - 10, 3, 2, '#f6f4ef'); rect(g, x - 7, GROUND - 11, 2, 1, '#cdc8c0'); }
}

export const LEVEL2: Level = {
  n: 2, title: 'Nail trim', place: 'a rainy Seattle sidewalk', strip: 'street', length: 3840,
  obstacles: ([
    // front steps
    ['puddle', 360], ['clippers', 470],
    // the hillside view
    ['umbrella', 700], ['puddle', 820], ['clippers', 930], ['file', 1050], ['umbrella', 1130],
    // the bus stop: everyone's umbrellas going up
    ['clippers', 1340], ['umbrella', 1450], ['umbrella', 1530], ['puddle', 1600], ['file', 1820], ['clippers', 1860],
    // the coffee shop (slow motion from the mug)
    ['umbrella', 2040], ['clippers', 2110], ['umbrella', 2190], ['file', 2360], ['puddle', 2440], ['clippers', 2520],
    // storefronts
    ['umbrella', 2680], ['clippers', 2760], ['puddle', 2840], ['umbrella', 2920], ['file', 3020], ['clippers', 3080],
    // the café patio
    ['clippers', 3240], ['clippers', 3300], ['umbrella', 3400], ['puddle', 3500],
  ] as [ObKind, number][]).map(([kind, x]) => ({ kind, x })),
  toys: [
    { kind: 'bone', x: 600, y: 110 },    // shield, before the umbrellas
    { kind: 'cheese', x: 1290, y: 114 }, // zoomies through the bus stop
    { kind: 'mug', x: 1960, y: 112 },    // the coffee shop: slow the snapping
    { kind: 'eagle', x: 2580, y: 98 },   // fly over the storefronts
    { kind: 'dragon', x: 3170, y: 110 }, // burn the patio's clippers
  ],
  exit: 'blanket', exitX: 200, farSpeed: 0.15,
  escaped: 'Polly dove under a blanket on the café patio. The clippers gave up.',
  touches(g, s, t) {
    // the neon coffee cup in the café window, flickering now and then
    const nx = 2205 - s;
    if (nx > -30 && nx < W + 30) {
      const on = (Math.sin(t * 3.1) + Math.sin(t * 7.7)) > -1.6;
      g.globalAlpha = on ? 0.32 : 0.08; disc(g, nx, 33, 13, '#f2b07a');
      g.globalAlpha = on ? 0.5 : 0.1; disc(g, nx, 33, 6, '#ffd8b0');
      g.globalAlpha = 1;
    }
    // patio string lights twinkling
    for (let k = 0; k < 16; k++) {
      const bx = 3333 + k * 33.3 - s;
      if (bx < -6 || bx > W + 6) continue;
      g.globalAlpha = 0.25 + 0.2 * Math.sin(t * 2 + k * 1.7);
      disc(g, bx, 10 + Math.round(Math.sin(Math.PI * ((k % 8) / 8)) * 8), 3, '#ffe2a6');
    }
    g.globalAlpha = 1;
    blanket(g, BLANKET_X - s, 0, t);
  },
  weather(g, s, t) {
    // drizzle: thin slanted streaks, and little splashes on the wet sidewalk
    g.globalAlpha = 0.45;
    for (let i = 0; i < 90; i++) {
      const x = ((hashN(i, 1) * 380 - t * 50 - s * 0.6) % 380 + 380) % 380 - 30;
      const y = ((hashN(i, 2) * 200 + t * 190) % 200) - 10;
      rect(g, x, y, 1, 3, '#dfe8ec'); rect(g, x - 1, y + 3, 1, 2, '#dfe8ec');
    }
    g.globalAlpha = 0.6;
    for (let i = 0; i < 10; i++) {
      const life = (t * 1.6 + hashN(i, 3)) % 1;
      const x = ((hashN(i, 4) * 340 - s) % 340 + 340) % 340 - 10, y = 152 + hashN(i, 5) * 26;
      if (life < 0.3) { rect(g, x - 1, y, 1, 1, '#e8f0f2'); rect(g, x + 1, y, 1, 1, '#e8f0f2'); rect(g, x, y - 1 - Math.round(life * 6), 1, 1, '#e8f0f2'); }
    }
    g.globalAlpha = 1;
  },
  exitDraw(g, s, k, t) { blanket(g, BLANKET_X - s, k, t); },
};
const hashN = (i: number, k: number) => { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); };

// ---------------- level 3: brushing (a Puget Sound beach), then the finale ----------------
// Stretches (640 px each): the path down 0, driftwood 640, tide line 1280, open sand 1920,
// more driftwood 2560, Zoë's stretch 3200. Foreground props pass at 300, 900, 1500, 2150, 2700, 3150.
// Brushes hang in the air like gulls: the move there is not to jump. Combs roll toward her, so
// each comb sits well after the brush before it.
const mix = (a: string, b: string, k: number) => {
  const p = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const [x, y] = [p(a), p(b)];
  return `rgb(${x.map((v, i) => Math.round(v + (y[i] - v) * k)).join(',')})`;
};
export const LEVEL3: Level = {
  n: 3, title: 'Brushing', place: 'a Puget Sound beach', strip: 'beach', length: 3840, jacket: true,
  obstacles: ([
    // the path down
    ['drift', 380], ['comb', 520],
    // driftwood logs
    ['brush', 700], ['drift', 830], ['brush', 980], ['drift', 1110], ['comb', 1260],
    // the tide line: waves wash up across the sand
    ['wave', 1360], ['wave', 1460], ['brush', 1580], ['wave', 1690], ['comb', 1790],
    // open sand
    ['brush', 1900], ['drift', 2020], ['brush', 2130], ['wave', 2250], ['comb', 2360], ['brush', 2480],
    // more driftwood
    ['drift', 2620], ['brush', 2750], ['drift', 2880], ['wave', 2990], ['brush', 3110], ['comb', 3270],
    // Zoë's stretch
    ['wave', 3360], ['drift', 3450],
  ] as [ObKind, number][]).map(([kind, x]) => ({ kind, x })),
  toys: [
    { kind: 'bone', x: 600, y: 110 },
    { kind: 'cheese', x: 1290, y: 116 },
    { kind: 'eagle', x: 1830, y: 104 },
    { kind: 'dragon', x: 2560, y: 110 },
    { kind: 'mug', x: 3260, y: 114 },
  ],
  exit: 'zoe', exitX: 104, farSpeed: 0.15,
  escaped: 'Polly found Zoë on the sand, holding the resume.',
  sky(g, s, t, k) {
    // overcast turning to a golden sunset as she goes
    // three bands, each a step of the sky's ramp (dithered where two bands meet, the 16-bit way)
    const top = mix('#8fa1ad', '#c97a5a', k), mid = mix('#a9b6bc', '#ec9f62', k), low = mix('#c2c8c4', '#f6cf8e', k);
    for (let y = 0; y < 62; y++) {
      const c = y < 22 ? top : y < 42 ? mid : low;
      rect(g, 0, y, W, 1, c);
      if (y === 21 || y === 41) for (let x = (y & 1); x < W; x += 2) rect(g, x, y, 1, 1, y === 21 ? mid : low);
    }
    // the sun sinking toward the Olympics
    if (k > 0.25) {
      g.globalAlpha = Math.min(1, (k - 0.25) * 3);
      disc(g, 250 - s * 0.05 % 40, 20 + k * 30, 9, '#ffe2a6'); disc(g, 250 - s * 0.05 % 40, 20 + k * 30, 6, '#fff2cf');
      g.globalAlpha = 1;
    }
    // the Olympics: two hazy ridges of jagged peaks with snow on top, pinker toward sunset
    const tri = (u: number) => 1 - Math.abs(((u % 2) + 2) % 2 - 1) * 2; // a sawtooth of peaks, -1..1
    const ridge = (u: number, far: boolean) => far
      ? 22 + 8 * tri(u / 41) + 4 * tri(u / 17 + 0.3) + 2 * tri(u / 7 + 0.6)
      : 13 + 5 * tri(u / 29 + 0.5) + 3 * tri(u / 11 + 0.1) + 1.5 * tri(u / 5);
    for (const far of [true, false]) {
      const body = far ? mix('#9aa8b2', '#b48a8e', k) : mix('#7f8e98', '#8d6c74', k);
      const snow = far ? mix('#e6eaec', '#f8d8c0', k) : mix('#d4dadd', '#e8c2b0', k);
      const peak = far ? 27 : 18;
      for (let x = 0; x < W; x++) {
        const u = x + s * (far ? 0.04 : 0.07);
        const h = Math.round(ridge(u, far)), top = 58 - h;
        rect(g, x, top, 1, h, body);
        if (h > peak) rect(g, x, top, 1, Math.min(h - peak + 1, 4), snow);
        if (!far && h > 4 && ridge(u - 1, far) < h - 0.5) rect(g, x, top + 1, 1, 2, mix('#6a7882', '#74555e', k)); // the shaded side
      }
    }
    // a ferry crossing the Sound
    const fx = ((t * 6 - s * 0.15) % 420 + 420) % 420 - 50;
    rect(g, fx, 54, 26, 4, '#f3f1ea'); rect(g, fx + 4, 51, 16, 3, '#f3f1ea'); rect(g, fx, 57, 26, 1, '#2f7a4f'); rect(g, fx + 9, 48, 3, 3, '#2f7a4f');
  },
  touches(g, s, t) {
    const k = Math.min(1, s / 3520);
    // glints on the water, warmer toward sunset
    g.globalAlpha = 0.7;
    for (let i = 0; i < 30; i++) {
      const x = ((hashN(i, 7) * 360 - s * 0.15 + Math.sin(t + i) * 3) % 360 + 360) % 360 - 20, y = 62 + hashN(i, 8) * 56;
      if ((t * 2 + i) % 3 < 1.6) rect(g, x, y, 3 + (i % 3), 1, k > 0.5 ? '#ffd8a0' : '#c9dde2');
    }
    // the shore: foam sliding up and back on the wet sand
    g.globalAlpha = 0.85;
    const reach = Math.sin(t * 0.9) * 3;
    for (let x = 0; x < W; x += 2) rect(g, x, 120 + reach + Math.round(Math.sin((x + s) * 0.08 + t * 2)), 2, 1, '#eef2f0');
    g.globalAlpha = 1;
    // sunset warmth over the whole scene
    if (k > 0.3) { g.globalAlpha = (k - 0.3) * 0.22; rect(g, 0, 0, W, H, '#ff9a50'); g.globalAlpha = 1; }
  },
  exitDraw() { /* the finale draws itself */ },
};

export const LEVELS: Level[] = [LEVEL1, LEVEL2, LEVEL3];

// ---------------- the finale ----------------
/** The resume sheet: a page with a coral heading and grey lines. */
export function resumeSheet(g: Draw, x: number, y: number) {
  rect(g, x - 1, y - 1, 14, 10, '#57535e'); rect(g, x, y, 12, 8, '#fbfaf6'); rect(g, x + 2, y + 1, 5, 1, '#f26b5b');
  for (let i = 0; i < 3; i++) rect(g, x + 2, y + 3 + i * 2, i === 1 ? 6 : 8, 1, '#9aa3ab');
}
