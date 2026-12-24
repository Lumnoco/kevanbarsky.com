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

/** How far she cocks her head, radians: about 19 degrees at most. */
export const COCK = 0.33;

/**
 * Standing about, she cocks her head to one side now and then, holds it as if she heard something, and brings it back.
 * Returns the tilt in radians, + to her right. `idle`: she's only standing; anything else brings her head back at once.
 */
export function createHeadCock(random: () => number = Math.random) {
  const between = (a: number, b: number) => a + (b - a) * random();
  let wait = between(2.5, 4.5), hold = 0, want = 0, side = random() < 0.5 ? -1 : 1, at = 0, speed = 0;

  return function step(dt: number, idle: boolean): number {
    if (!idle) { want = 0; hold = 0; wait = Math.max(wait, between(1.5, 3)); }
    else if (hold > 0) { if ((hold -= dt) <= 0) { want = 0; wait = between(5, 11); } }
    else if ((wait -= dt) <= 0) {
      if (random() < 0.65) side = -side; // mostly the other side from last time
      want = side * between(0.7, 1) * COCK;
      hold = between(1.3, 2.8);
    }
    // A slightly loose spring: quick to tip over, then it settles. Small steps keep it steady after a slow frame.
    const n = Math.max(1, Math.ceil(dt * 120)), h = dt / n;
    for (let i = 0; i < n; i++) { speed += ((want - at) * 90 - speed * 14.5) * h; at += speed * h; }
    return at;
  };
}

/**
 * Standing or strolling, both her ears ease back together, come forward as if she's listening, and settle; sometimes they
 * only come forward. Slow and seldom: quick flicks of one ear looked like a nervous tic (Kevan).
 * Returns -1 (back) to 1 (forward). `calm`: awake and not running; anything else brings them back to rest.
 */
export function createEars(random: () => number = Math.random) {
  const between = (a: number, b: number) => a + (b - a) * random();
  let wait = between(3, 5), hold = 0, want = 0, next: number[] = [], at = 0, speed = 0;

  return function step(dt: number, calm: boolean): number {
    if (!calm) { want = 0; hold = 0; next = []; wait = Math.max(wait, between(2, 4)); }
    else if (hold > 0) {
      if ((hold -= dt) <= 0) {
        want = next.shift() ?? 0;
        if (want) hold = between(1.2, 2.2); else wait = between(7, 14);
      }
    } else if ((wait -= dt) <= 0) {
      next = random() < 0.7 ? [-between(0.7, 1), between(0.7, 1)] : [between(0.7, 1)];
      want = next.shift()!;
      hold = want < 0 ? between(0.8, 1.3) : between(1.2, 2.2);
    }
    // A soft spring that never overshoots: about half a second to get there.
    const n = Math.max(1, Math.ceil(dt * 120)), h = dt / n;
    for (let i = 0; i < n; i++) { speed += ((want - at) * 81 - speed * 18) * h; at += speed * h; }
    return at;
  };
}
