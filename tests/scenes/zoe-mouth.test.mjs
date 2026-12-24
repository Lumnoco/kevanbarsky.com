// When Zoë opens her mouth (KEV-562): running and catching her breath, picking up, carrying; never asleep or in reduced motion.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createMouth, GRIP, room } from '../../src/scenes/zoe-mouth.ts';

const play = (mouth, seconds, how = {}, dt = 1 / 60) => {
  const seen = [];
  for (let t = 0; t < seconds; t += dt) seen.push({ ...mouth(dt, { speed: 0, carry: false, still: false, ...how }) });
  return seen;
};
const most = (seen, k) => Math.max(...seen.map((m) => m[k])), last = (seen) => seen.at(-1);

test('standing, walking and bowing, her mouth stays shut', () => {
  for (const speed of [0, 0.7]) { const seen = play(createMouth(), 20, { speed }); assert.ok(most(seen, 'open') < 0.004 && most(seen, 'tongue') < 0.004); }
});
test('she runs with her mouth open, pants when she stops, and catches her breath', () => {
  const mouth = createMouth(), run = play(mouth, 5, { speed: 4.4 });
  assert.ok(last(run).open > 0.5 && last(run).tongue > 0.7);
  const after = play(mouth, 2);
  assert.ok(after.every((m) => m.open > 0.45), 'she should still be panting two seconds on');
  assert.ok(last(play(mouth, 15)).open < 0.004);
});
test('she pants three to four and a half times a second', () => {
  const mouth = createMouth(); play(mouth, 6, { speed: 4.4 });
  const seen = play(mouth, 10, { speed: 4.4 }).map((m) => m.open), beats = seen.filter((v, i) => i > 1 && seen[i - 1] > v && seen[i - 1] >= seen[i - 2]).length;
  assert.ok(beats >= 30 && beats <= 45, `${beats} in ten seconds`);
});
test('carrying, she grips and keeps her tongue in, even out of breath', () => {
  const mouth = createMouth(); play(mouth, 5, { speed: 4.4 });
  const seen = play(mouth, 3, { speed: 1.8, carry: true }).slice(60);
  assert.ok(seen.every((m) => Math.abs(m.open - GRIP) < 0.01 && m.tongue < 0.01));
});
test('reaching down she opens up for what she picks up', () => assert.ok(last(play(createMouth(), 1, { dip: 1 })).open > 0.5));
test('asleep her mouth is shut, even if she ran just before', () => {
  const mouth = createMouth(); play(mouth, 5, { speed: 4.4 });
  assert.ok(most(play(mouth, 3, { sleep: 0.5 }).slice(60), 'open') < 0.004);
});
test('reduced motion: shut, or closed on what she carries, and nothing moves', () => {
  const mouth = createMouth(); play(mouth, 5, { speed: 4.4 });
  assert.ok(play(mouth, 3, { still: true, speed: 4 }).every((m) => m.open === 0 && m.tongue === 0));
  assert.ok(play(mouth, 3, { still: true, carry: true }).every((m) => m.open === GRIP && m.tongue === 0));
});
test('her tongue never goes through her teeth, and nothing jumps', () => {
  const mouth = createMouth(), seen = [{ speed: 4.4 }, { speed: 4, carry: true }, { speed: 4.4 }, { dip: 1 }, { sleep: 1 }, { speed: 3 }].flatMap((how) => play(mouth, 3, how));
  seen.forEach((m, i) => {
    assert.ok(m.open >= 0 && m.open <= 1 && m.tongue >= 0 && m.tongue <= room(m.open) + 1e-9);
    if (i) assert.ok(Math.abs(m.open - seen[i - 1].open) < 0.31, `her jaw jumped ${m.open - seen[i - 1].open}`);
  });
});
