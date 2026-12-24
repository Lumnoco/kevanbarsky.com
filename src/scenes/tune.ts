// The two settings any piece on the Projects rows can have on top of its own move (KEV-560).
// Kevan picks them on the dev server at /dev/rows; the numbers then go into ROWS in lineup.ts.
import type { Move } from './object-moves';

export interface Tune {
  /** How fast its move plays: 2 is twice as fast. Its turn speeds up too. */
  speed?: number;
  /** How far it turns while it plays: 2 is twice as far, 0 not at all, -1 as far the other way. */
  swing?: number;
}

/** Wraps a move with its settings, which are read on every frame, so they can change while it plays. */
export const tuned = (move: Move, stand: { rotation: { y: number } }, by: Tune): Move => ({
  start: () => move.start(),
  stop: () => move.stop(),
  update(dt) {
    const busy = move.update(dt * (by.speed ?? 1));
    stand.rotation.y *= by.swing ?? 1; // every move sets this afresh on each update
    return busy;
  },
});
