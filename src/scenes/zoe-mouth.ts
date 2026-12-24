// When Zoë opens her mouth (KEV-562): only to pick something up and to hold it. Kevan tried her panting as she ran and
// afterwards, and it didn't look good: her mouth stays shut the rest of the time.
export interface Holding { carry: boolean; sleep?: number; dip?: number; still: boolean }

/** How far her jaw turns when it is wide open, radians: about 23 degrees. */
export const WIDE = 0.4;
/** How far open she holds something, and how far she opens to take it: 0 shut to 1 wide open. */
export const GRIP = 0.3, REACH = 0.6;

export function createMouth() {
  let open = 0;
  return function step(dt: number, s: Holding): number {
    if (s.still) return (open = s.carry ? GRIP : 0); // reduced motion: nothing moves
    const dip = Math.min(1, Math.max(0, s.dip ?? 0));
    const want = s.carry ? GRIP : dip * dip * (3 - 2 * dip) * REACH * (1 - (s.sleep ?? 0));
    open += (want - open) * (1 - Math.exp(-dt * 22));
    return open;
  };
}
