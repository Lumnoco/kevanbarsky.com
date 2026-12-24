// When Zoë opens her mouth (KEV-562). She runs with it open, comes back panting with her tongue over her front lip, and
// catches her breath over a few seconds. Carrying, her jaws part just enough for what she holds and her tongue stays in.
export interface Mouth { /** Jaw, 0 shut to 1 wide open. */ open: number; /** Tongue, 0 lying in her mouth to 1 out over her lip. */ tongue: number }
export interface Breath { speed: number; carry: boolean; sleep?: number; dip?: number; still: boolean }

/** How far her jaw turns when it is wide open, radians: about 23 degrees. */
export const WIDE = 0.4;
/** How far open she holds something. */
export const GRIP = 0.3;
const clamp = (x: number) => Math.min(1, Math.max(0, x));
const ease = (t: number) => { const x = clamp(t); return x * x * (3 - 2 * x); };

export function createMouth() {
  let winded = 0, phase = 0, open = 0, tongue = 0;
  return function step(dt: number, s: Breath): Mouth {
    // Reduced motion: no panting, and the mouth is simply shut, or closed on what she carries.
    if (s.still) { winded = phase = tongue = 0; open = s.carry ? GRIP : 0; return { open, tongue }; }
    const effort = ease((Math.abs(s.speed) - 0.9) / 2.2), sleep = s.sleep ?? 0, dip = s.dip ?? 0;
    winded += (effort - winded) * (1 - Math.exp(-dt / (effort > winded ? 0.9 : 3.5)));
    const pant = ease((winded - 0.08) / 0.5) * (1 - ease(sleep / 0.25)); // shut well before she is asleep
    phase = (phase + dt * (3.1 + 0.9 * winded)) % 1;
    const beat = Math.sin(phase * 2 * Math.PI);
    // Reaching down for something she opens up, then closes on it.
    const want = s.carry ? GRIP : Math.max(pant * (0.7 + 0.12 * beat), ease(dip) * 0.6 * (1 - sleep));
    // Her tongue may only be out when there is room for it between her teeth.
    const wantTongue = s.carry || dip > 0.1 ? 0 : pant * (0.93 + 0.07 * Math.sin(phase * 2 * Math.PI - 0.9));
    open += (want - open) * (1 - Math.exp(-dt * 22));
    tongue += (wantTongue - tongue) * (1 - Math.exp(-dt * (wantTongue < tongue ? 14 : 5)));
    tongue = Math.min(tongue, room(open));
    return { open, tongue };
  };
}

/** The farthest her tongue can be out with her jaw this far open. */
export const room = (open: number) => ease((open - 0.12) / 0.35);
