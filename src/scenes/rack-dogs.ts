// The picture on the mini rack's LED panel (KEV-561): pixel Zoë trots along with Polly behind her. Pure data, no screen needed:
// blender/maps/dogs.mjs writes the standing picture for the model from here, and mini rack's move in object-moves.ts draws the rest.
import { panelDog, POLLY_PAL, ZOE_PAL, type Grid, type Palette } from './polly-sprites.ts';

export const COLS = 96, ROWS = 38;
/** Once round, in lights: off the right end, and back in from the left. */
export const LAP = 136;
const OFF = '#101013', GROUND = '#24402c';
const STRIDE = 3.2; // lights between two steps of the trot
const GRASS = 36; // the row under their paws
/** Zoë's darkest patches would look like holes on an unlit panel. */
const LIGHTER: Record<string, string> = { '#2a2d34': '#4b5364', '#1f2127': '#3f4655', '#1f1f22': '#4a4048' };

const DOGS: { x: number; pal: Palette; stand: Grid; trot: Grid[] }[] = (['zoe', 'polly'] as const).map((who) => ({
  x: who === 'zoe' ? 48 : 12, pal: who === 'zoe' ? ZOE_PAL : POLLY_PAL, stand: panelDog(who), trot: [0, 1, 2, 3].map((f) => panelDog(who, f)),
}));

/** The colour of every light, row by row from the top left. `walked`: lights since they stood still; leave it out for standing. */
export function panel(walked?: number): string[] {
  const out: string[] = Array.from({ length: COLS * ROWS }, (_, i) => (Math.floor(i / COLS) === GRASS ? GROUND : OFF));
  DOGS.forEach(({ x, pal, stand, trot }, n) => {
    const sprite = walked === undefined ? stand : trot[(Math.floor(walked / STRIDE) + n * 2) % 4];
    const at = ((x + Math.floor(walked ?? 0) + 40) % LAP) - 40;
    for (let j = 0; j < sprite.h; j++) for (let i = 0; i < sprite.w; i++) {
      const key = sprite.g[j * sprite.w + i], col = at + i, row = j + GRASS - 31; // paws are on the sprite's row 30
      if (!key || key === 'O' || col < 0 || col >= COLS || row < 0) continue; // the dark outline stays unlit
      const c = pal[key];
      const own = typeof c === 'function' ? c(i, j) : c;
      out[row * COLS + col] = LIGHTER[own] ?? own;
    }
  });
  return out;
}
