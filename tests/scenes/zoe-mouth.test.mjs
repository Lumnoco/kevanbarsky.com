// Zoë opens her mouth only to pick something up and to carry it (KEV-562).
import test from 'node:test';
import assert from 'node:assert/strict';
import { createMouth, GRIP, REACH } from '../../src/scenes/zoe-mouth.ts';

const play = (mouth, seconds, how = {}, dt = 1 / 60) => {
  const seen = [];
  for (let t = 0; t < seconds; t += dt) seen.push(mouth(dt, { speed: 0, carry: false, still: false, ...how }));
  return seen;
};

test('standing, walking, running, stopping after a run, bowing and asleep, her mouth stays shut', () => {
  const mouth = createMouth();
  for (const how of [{}, { speed: 0.7 }, { speed: 4.4 }, {}, { bow: 1 }, { sleep: 1 }]) assert.ok(Math.max(...play(mouth, 5, how)) === 0);
});
test('she opens to pick something up, closes on it, and shuts her mouth when she lets go', () => {
  const mouth = createMouth();
  assert.ok(Math.abs(play(mouth, 1, { dip: 1 }).at(-1) - REACH) < 0.01);
  const held = play(mouth, 3, { speed: 4.4, carry: true });
  assert.ok(held.every((m) => m >= GRIP - 1e-9) && Math.abs(held.at(-1) - GRIP) < 0.001);
  assert.ok(play(mouth, 1).at(-1) < 0.004);
});
test('reduced motion: shut, or closed on what she carries, and nothing moves', () => {
  const mouth = createMouth();
  assert.ok(play(mouth, 1, { still: true, dip: 1 }).every((m) => m === 0));
  assert.ok(play(mouth, 1, { still: true, carry: true }).every((m) => m === GRIP));
});
