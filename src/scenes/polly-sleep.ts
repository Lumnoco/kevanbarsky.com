// KEV-433: Polly asleep, curled up, for the Min couch still. Same palette and 1-px outline as
// her game sprites (polly-sprites.ts), facing right: a scruffy white loaf with the cream stripe
// along her curled back, chin on her paws, eyes shut, one folded ear tipped forward, her long
// legs folded along her flank and the plumed tail wrapped round under her chin.
import { strSprite, type Grid } from './polly-sprites';

// C coat, S shade, T cream stripe, P ear pink, N nose, O an outline inside the shape. '.' = empty.
const ROWS = [
  '....................C.C........',
  '...................CCCPC.......',
  '..................OCCCCPC......',
  '.......CTTTTTC...OCCCCCCCC.....',
  '.....CTTCCCCCTTC.OCCSSSCCC.....',
  '....CTCCCCCCCCCTCOCCCCCCCCCCC..',
  '...CTCCCCCCCCCCCCOCCCSSCCCCCNN.',
  '..CTCCCCCCCCCCCCCOCCCCCCCCCCNN.',
  '..CCCCCCCCCCCCCCCCOCCCCCCSSCCC.',
  '.CCCCCCCCCCCCCCCCCOCCCCCCCCCC..',
  '.CCCCSCCCCCCCCCCCCCOOOOOCCCCC..',
  'CCCCCCSSSSSSSSSSSSSSSCCCCOCCCC.',
  'CCCCCCCCCCCCCCCCCCCCCCOCCCOCCC.',
  '.CCSCCCCCCCCCCCCCCCCCCCCCCCCCC.',
  '..CCSSSSSSSSSSSSSSSSSSSSSSSSC..',
  '..C..C...C...C...C...C...C.....',
];

export function pollySleep(): Grid {
  return strSprite(ROWS);
}
