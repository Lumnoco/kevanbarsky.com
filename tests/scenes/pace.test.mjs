// Zoë's game plays at the same speed on every screen, and gets less sharp only where that helps (KEV-562).
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createSharpness, slices } from '../../src/scenes/pace.ts';

for (const hz of [30, 60, 90, 120, 144]) test(`a second is a second at ${hz} Hz`, () => {
  let t = 0;
  for (let i = 0; i < hz; i++) { const { count, each } = slices(1 / hz); assert.ok(each <= 1.21 / 60); t += count * each; }
  assert.ok(Math.abs(t - 1) < 1e-9);
});
test('no time, no step', () => assert.equal(slices(0).count, 0));

/** Plays frames that take `cost(ratio)` milliseconds; gives the ratios it moved through. */
function play(cost, frames = 1200, full = 2) {
  const step = createSharpness(full), seen = [full];
  for (let i = 0; i < frames; i++) { const r = step(cost(seen.at(-1))); if (r !== null) seen.push(r); }
  return seen;
}
test('fast enough: stays sharp', () => assert.deepEqual(play(() => 16.7), [2]));
test('slow drawing: steps down until it keeps up', () => {
  const seen = play((r) => 4 + 8 * r * r);
  assert.ok(seen.length > 1 && 4 + 8 * seen.at(-1) ** 2 <= 24, String(seen));
});
test('far too slow: stops at the least', () => assert.equal(play((r) => 60 * r * r).at(-1), 1));
test('held at 30 a second by the phone: goes back to sharp and stays', () => assert.deepEqual(play(() => 33.3), [2, 1.64, 2]));
test('hitches and hidden tabs do not count', () => assert.deepEqual(play(() => 900), [2]));
