// Phones have no hover, so on a row that is on screen the objects take turns, one at a time (KEV-557).
import type { Move } from './object-moves';

const PLAY = 4.5; // seconds an object plays before it eases back
const WAIT = 700; // milliseconds of stillness between two turns

/** `wake`: called when there is something to draw again. The row then calls update() every frame until it returns false. */
export function takeTurns(moves: Move[], wake: () => void) {
  let i = -1, played = 0, state: 'waiting' | 'playing' | 'returning' = 'waiting', shown = false, timer: ReturnType<typeof setTimeout> | undefined;
  function next() {
    timer = undefined;
    i = (i + 1) % moves.length;
    played = 0;
    state = 'playing';
    moves[i].start();
    wake();
  }
  return {
    /** The row came on screen or left it. Off screen it holds still where it was. */
    show(on: boolean) {
      if (on === shown || !moves.length) return;
      shown = on;
      clearTimeout(timer);
      if (!on) return;
      if (state === 'waiting') timer = setTimeout(next, WAIT);
      else wake();
    },
    /** For good, when the row's pieces change: whoever is playing eases back, and the row's own loop finishes that. */
    end() {
      clearTimeout(timer);
      shown = false;
      if (state !== 'waiting') moves[i].stop();
      state = 'waiting';
    },
    update(dt: number) {
      if (state === 'waiting') return false;
      played += dt;
      if (state === 'playing' && played > PLAY) { state = 'returning'; moves[i].stop(); }
      if (moves[i].update(dt)) return true;
      state = 'waiting';
      if (shown) timer = setTimeout(next, WAIT);
      return false;
    },
  };
}
