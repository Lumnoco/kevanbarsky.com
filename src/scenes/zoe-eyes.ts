// What keeps Zoë's eyes alive (KEV-562): she blinks every few seconds, sometimes twice, and her eyes make small quick
// darts and rest between them. A real eye is never quite still; without this she looks like a stuffed toy.
export interface Eyes { /** Lids, 0 open to 1 shut. */ blink: number; /** Where she looks, in radians off straight ahead: to the side, and up. */ side: number; up: number }

const DOWN = 0.08, HELD = 0.04, BACK = 0.17; // seconds: lids drop fast and lift slower
const DART = 0.045; // seconds for the eyes to jump
const ease = (t: number) => { const x = Math.min(1, Math.max(0, t)); return x * x * (3 - 2 * x); };

export function createEyes(random: () => number = Math.random) {
  const between = (a: number, b: number) => a + (b - a) * random();
  let nextBlink = between(1.5, 3), blinkAt = -1, nextDart = between(0.8, 1.6), dartAt = 1;
  let from = [0, 0], to = [0, 0];
  const now: Eyes = { blink: 0, side: 0, up: 0 };

  return function step(dt: number, awake: boolean): Eyes {
    if (!awake) {
      blinkAt = -1; dartAt = 1; from = to = [0, 0];
      nextBlink = between(1.5, 3); nextDart = between(0.8, 1.6);
      const k = Math.exp(-dt * 10); // nodding off in the middle of a blink or a look, she eases out of it
      now.blink *= k; now.side *= k; now.up *= k;
      return now;
    }
    if (blinkAt < 0 && (nextBlink -= dt) <= 0) blinkAt = 0;
    if (blinkAt >= 0) {
      blinkAt += dt;
      now.blink = blinkAt < DOWN ? ease(blinkAt / DOWN) : 1 - ease((blinkAt - DOWN - HELD) / BACK);
      if (blinkAt >= DOWN + HELD + BACK) { blinkAt = -1; now.blink = 0; nextBlink = random() < 0.15 ? 0.12 : between(2.4, 6); }
    }
    dartAt += dt;
    if ((nextDart -= dt) <= 0) {
      from = [now.side, now.up];
      // Mostly she comes back to whoever is in front of her.
      to = random() < 0.45 ? [0, 0] : [between(-0.15, 0.15), between(-0.06, 0.05)];
      dartAt = 0;
      nextDart = between(0.5, 2.6);
      if (blinkAt < 0 && Math.abs(to[0] - from[0]) > 0.14 && random() < 0.6) nextBlink = 0; // a big look often comes with a blink
    }
    const k = ease(dartAt / DART);
    now.side = from[0] + (to[0] - from[0]) * k;
    now.up = from[1] + (to[1] - from[1]) * k;
    return now;
  };
}
