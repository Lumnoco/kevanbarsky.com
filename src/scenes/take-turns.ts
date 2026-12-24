// Phones have no hover, so on a row that is on screen the objects take turns (KEV-557).
import type { Move } from './object-moves';

/** Changed only by the sliders at /dev/rows (KEV-560). */
export const TURNS = {
  play: 4.5, // seconds an object plays before it eases back
  next: 0.8, // seconds after that until the next one starts, while the last of the easing back is still finishing
};
const FIRST = 400; // milliseconds from the row coming on screen to the first turn

/** `wake`: called when there is something to draw again. The row then calls update() every frame until it returns false. */
export function takeTurns(moves: Move[], wake: () => void) {
  let i = -1, played = 0, playing = false, shown = false, timer: ReturnType<typeof setTimeout> | undefined;
  const busy = new Set<Move>(); // playing, or still easing back
  function next() {
    timer = undefined;
    i = (i + 1) % moves.length;
    played = 0;
    playing = true;
    busy.add(moves[i]);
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
      if (busy.size) wake();
      else timer = setTimeout(next, FIRST);
    },
    /** For good, when the row's pieces change: whoever is playing eases back, and the row's own loop finishes that. */
    end() {
      clearTimeout(timer);
      shown = playing = false;
      for (const m of busy) m.stop();
      busy.clear();
    },
    update(dt: number) {
      if (!busy.size) return false;
      played += dt;
      if (playing && played > TURNS.play) { playing = false; moves[i].stop(); }
      for (const m of busy) if (!m.update(dt)) busy.delete(m);
      // A piece that is still on its way back is left to finish before its next turn.
      if (shown && !playing && played > TURNS.play + TURNS.next && !busy.has(moves[(i + 1) % moves.length])) next();
      else if (shown && !busy.size && !playing) timer = setTimeout(next, Math.max(0, TURNS.play + TURNS.next - played) * 1000);
      return busy.size > 0;
    },
  };
}
