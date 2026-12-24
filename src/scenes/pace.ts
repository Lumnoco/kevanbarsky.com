// Keeping Zoë's game right on any screen (KEV-562): the same speed however often it draws, and less sharp if it can't keep up.

/** Splits a frame into equal physics steps of at most 1/60 s, so a 120 Hz screen doesn't play throws at double speed. */
export function slices(dt: number): { count: number; each: number } {
  if (!(dt > 0)) return { count: 0, each: 0 };
  const count = Math.max(1, Math.ceil(dt * 60 - 0.2)); // a 60 Hz frame that runs a little late is still one step
  return { count, each: dt / count };
}

const LOOK = 40; // frames judged at a time
const SLOW = 24; // milliseconds a frame: about 42 a second
/**
 * Give it the time between frames; it answers with a new pixel ratio when the picture should change, or null.
 * It lowers sharpness a step at a time. If a step doesn't make frames faster, sharpness isn't what holds them back
 * (a phone saving battery draws 30 a second whatever we do), so it goes back a step and stays there.
 */
export function createSharpness(full: number, least = 1) {
  let ratio = full, sum = 0, n = 0, before = 0, last = full, settled = full <= least;
  return function frame(ms: number): number | null {
    if (settled || ms > 250) return null; // a hidden tab or a hitch, not drawing speed
    sum += ms;
    if (++n < LOOK) return null;
    const mean = sum / n;
    sum = n = 0;
    if (before && mean > before * 0.93) { settled = true; return ratio === last ? null : (ratio = last); }
    if (mean <= SLOW) { before = 0; return null; }
    if (ratio <= least) { settled = true; return null; }
    before = mean;
    last = ratio;
    return (ratio = Math.max(least, ratio * 0.82));
  };
}
