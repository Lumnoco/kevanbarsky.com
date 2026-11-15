// KEV-433: Polly asleep, curled up, for the Min couch still. Same palette, scruff and 1-px
// outline as her game sprites (polly-sprites.ts), facing right: a scruffy white loaf with the
// cream stripe along her curled back, her long front legs stretched out under her chin, eyes
// shut under bushy brows, one folded ear tipped forward, and the plumed tail wrapped round.
import { hash, strSprite, type Grid } from './polly-sprites';

const W = 47, H = 24;

export function pollySleep(): Grid {
  const g: (string | null)[] = new Array(W * H).fill(null);
  const set = (x: number, y: number, c: string | null) => {
    if (x >= 0 && y >= 0 && x < W && y < H) g[y * W + x] = c;
  };
  const get = (x: number, y: number) => (x >= 0 && y >= 0 && x < W && y < H ? g[y * W + x] : null);
  const rect = (x0: number, y0: number, x1: number, y1: number, c: string | null) => {
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) set(x, y, c);
  };
  const ellipse = (cx: number, cy: number, rx: number, ry: number, c: string, y1 = H) => {
    for (let y = Math.ceil(cy - ry); y <= Math.min(y1, cy + ry); y++)
      for (let x = Math.ceil(cx - rx); x <= cx + rx; x++)
        if (((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1) set(x, y, c);
  };

  // Plumed tail, wrapped round her rump and along the front, feathered at the edge.
  ellipse(13, 19, 13, 4, 'C', 22);
  for (let x = 1; x < 24; x++) if (hash(x, 5) < 0.5) set(x, 23, 'C');
  for (let x = 3; x < 22; x++) set(x, 22, 'S');
  // Body: a loaf, flat underneath.
  ellipse(17, 14, 15, 8, 'C', 20);
  // Cream stripe down her curled back.
  for (let x = 6; x <= 27; x++) {
    let y = 0;
    while (y < H && get(x, y) !== 'C') y++;
    set(x, y + 1, 'T');
    if (x > 9 && x < 24) set(x, y + 2, 'T');
  }
  // Long hind leg folded along her flank: thigh crease, shin, and the paw poking out.
  for (const [x, y] of [[9, 12], [10, 11], [11, 11], [12, 11], [13, 12], [14, 13], [15, 14], [15, 15], [15, 16], [16, 17], [17, 18], [18, 18], [19, 18], [20, 18], [21, 18]]) set(x, y, 'S');
  rect(22, 17, 25, 19, 'C'); set(23, 19, 'S'); set(25, 19, 'S');
  // Long front legs stretched out under her chin, paws together.
  rect(24, 19, 43, 21, 'C');
  for (let x = 25; x <= 42; x++) set(x, 21, 'S');
  for (let x = 30; x <= 41; x++) set(x, 19, 'S');
  rect(42, 18, 45, 21, 'C'); set(44, 21, 'S'); set(45, 20, 'S');
  // Head resting on her paws: rounded, with a short muzzle and a brown-pink nose.
  rect(28, 6, 38, 18, 'C'); set(28, 6, null); set(38, 6, null); set(28, 18, null);
  rect(38, 12, 44, 18, 'C'); set(44, 12, null);
  rect(44, 13, 45, 14, 'N'); set(45, 12, 'N');
  // The head's outline where it lies over her shoulder.
  for (let y = 7; y <= 17; y++) set(27, y, 'O');
  set(28, 18, 'O');
  // Folded ear: stands at the base, the tip flopping forward, pink inside.
  rect(29, 3, 32, 6, 'C'); rect(33, 4, 34, 6, 'C'); set(35, 5, 'C'); set(35, 6, 'C');
  set(32, 5, 'P'); set(33, 5, 'P'); set(34, 6, 'P'); set(36, 6, 'P');
  // Bushy brow over a shut eye.
  rect(32, 10, 37, 10, 'S'); set(33, 9, 'C'); set(36, 9, 'C'); set(37, 9, 'C');
  set(33, 12, 'O'); set(34, 13, 'O'); set(35, 13, 'O'); set(36, 12, 'O');
  // Beard over her paws and a little mouth line.
  set(41, 16, 'S'); set(42, 16, 'S'); set(43, 16, 'S');
  rect(38, 18, 44, 18, 'C'); set(39, 19, 'C'); set(41, 19, 'C'); set(43, 19, 'C');
  // Scruff: wisps along the top edge, as on her game sprites.
  for (let x = 0; x < W; x++) {
    let y = 0;
    while (y < H && !get(x, y)) y++;
    if (y > 0 && y < H && get(x, y) === 'C' && hash(x, 7) < 0.5) set(x, y - 1, 'C');
  }

  const rows: string[] = [];
  for (let y = 0; y < H; y++) {
    let r = '';
    for (let x = 0; x < W; x++) r += get(x, y) ?? '.';
    rows.push(r);
  }
  return strSprite(rows);
}
