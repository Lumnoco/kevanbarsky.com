// Zoë's lids follow her nap (KEV-562): open while she's up, shut before she is fully asleep.
import test from 'node:test';
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';

registerHooks({
  resolve(id, context, next) {
    try { return next(id, context); } catch (e) { if (id.startsWith('.')) return next(`${id}.ts`, context); throw e; }
  },
});
const { shutLids, AT_EASE } = await import('../../src/scenes/zoe-meshy.ts');
const at = (sleep) => { const lids = { morphTargetInfluences: [0, 0] }, shut = shutLids(lids, sleep, 0); return { shut, half: lids.morphTargetInfluences[0], full: lids.morphTargetInfluences[1] }; };

test('with no ease, her eyes are fully open until she nods off', () => {
  for (const sleep of [0, 0.2]) assert.deepEqual(at(sleep), { shut: 0, half: 0, full: 0 });
});
test('awake and at ease, her lids hang a little, and still shut all the way', () => {
  assert.ok(AT_EASE > 0 && AT_EASE < 0.25);
  const lids = { morphTargetInfluences: [0, 0] };
  assert.ok(Math.abs(shutLids(lids, 0) - AT_EASE) < 1e-9);
  assert.equal(shutLids(lids, 1), 1);
  assert.deepEqual(lids.morphTargetInfluences, [0, 1]);
});
test('they are fully shut before the nap pose is finished', () => {
  for (const sleep of [0.9, 1]) assert.deepEqual(at(sleep), { shut: 1, half: 0, full: 1 });
});
test('on the way down they pass through half shut, so they never cut through the eyeball', () => {
  const mid = at(0.575);
  assert.ok(Math.abs(mid.half - 1) < 1e-9 && mid.full < 1e-9);
  let last = 0;
  for (let s = 0; s <= 1; s += 0.01) { const x = at(s); assert.ok(x.shut >= last && x.half >= 0 && x.half + x.full <= 1 + 1e-9); last = x.shut; }
});

const { createEyes } = await import('../../src/scenes/zoe-eyes.ts');
const seeded = (n) => () => (n = (n * 16807) % 2147483647) / 2147483647;
const watch = (awake, seconds = 300, dt = 1 / 60) => {
  const step = createEyes(seeded(42)), seen = [];
  for (let t = 0; t < seconds; t += dt) seen.push({ ...step(dt, awake) });
  return seen;
};
test('awake, she blinks about as often as a dog does, and each blink shuts fully and briefly', () => {
  const seen = watch(true); let blinks = 0, run = 0, top = 0;
  for (const { blink } of seen) {
    if (blink > 0) { run++; top = Math.max(top, blink); }
    else if (run) { blinks++; assert.ok(top > 0.9, `a blink reached only ${top}`); assert.ok(run / 60 < 0.4, `a blink took ${run / 60} s`); run = top = 0; }
  }
  assert.ok(blinks > 300 / 60 * 8 && blinks < 300 / 60 * 25, `${blinks} blinks in five minutes`);
});
test('her eyes move, but only a little, and mostly rest', () => {
  const seen = watch(true), moving = seen.filter((e, i) => i && Math.abs(e.side - seen[i - 1].side) > 1e-6).length;
  assert.ok(seen.every((e) => Math.abs(e.side) <= 0.15 && Math.abs(e.up) <= 0.06));
  assert.ok(moving > 100 && moving < seen.length * 0.1);
});
test('asleep, or when a visitor asks for less motion, nothing moves', () => {
  assert.ok(watch(false, 30).every((e) => e.blink === 0 && e.side === 0 && e.up === 0));
});
test('nodding off in the middle of a blink never flicks her eyes open', () => {
  const step = createEyes(seeded(42)); let last = 0;
  for (let i = 0; i < 6000 && last < 0.9; i++) last = step(1 / 60, true).blink;
  assert.ok(last >= 0.9);
  for (let i = 0; i < 120; i++) { const { blink } = step(1 / 60, false); assert.ok(blink <= last && last - blink < 0.2); last = blink; }
  assert.ok(last < 0.01);
});

const { createHeadCock, COCK } = await import('../../src/scenes/zoe-eyes.ts');
test('standing, she cocks her head to both sides now and then, and is level most of the time', () => {
  const step = createHeadCock(seeded(7)), seen = [];
  for (let i = 0; i < 60 * 300; i++) seen.push(step(1 / 60, true));
  const tips = seen.filter((a, i) => i && Math.abs(a) > 0.12 && Math.abs(seen[i - 1]) <= 0.12).length;
  assert.ok(tips >= 18 && tips <= 60, `${tips} in five minutes`);
  assert.ok(Math.max(...seen) > 0.6 * COCK && Math.min(...seen) < -0.6 * COCK);
  assert.ok(seen.every((a) => Math.abs(a) < COCK * 1.15));
  assert.ok(seen.filter((a) => Math.abs(a) < 0.03).length > seen.length / 2);
  for (let i = 1; i < seen.length; i++) assert.ok(Math.abs(seen[i] - seen[i - 1]) < 0.04, 'her head jumped');
});
test('as soon as she does something else her head comes back, and stays', () => {
  const step = createHeadCock(seeded(7)); let a = 0;
  for (let i = 0; i < 6000 && Math.abs(a) < 0.2; i++) a = step(1 / 60, true);
  assert.ok(Math.abs(a) >= 0.2);
  for (let i = 0; i < 60; i++) a = step(1 / 60, false);
  for (let i = 0; i < 1200; i++) assert.ok(Math.abs(step(1 / 60, false)) < 0.01);
});
test('a slow first frame does not throw her head about', () => {
  const step = createHeadCock(seeded(7));
  for (let i = 0; i < 400; i++) assert.ok(Math.abs(step(0.05, true)) < COCK * 1.15);
});

const { createEars } = await import('../../src/scenes/zoe-eyes.ts');
test('now and then her ears ease back and come forward, never fast, and rest most of the time', () => {
  const step = createEars(seeded(7)), seen = [];
  for (let i = 0; i < 60 * 300; i++) seen.push(step(1 / 60, true));
  const starts = seen.filter((a, i) => i && Math.abs(a) > 0.1 && Math.abs(seen[i - 1]) <= 0.1).length;
  assert.ok(starts >= 15 && starts <= 60, `${starts} in five minutes`);
  assert.ok(Math.min(...seen) < -0.6 && Math.max(...seen) > 0.6 && seen.every((a) => Math.abs(a) <= 1));
  assert.ok(seen.filter((a) => Math.abs(a) < 0.05).length > seen.length / 2);
  for (let i = 1; i < seen.length; i++) assert.ok(Math.abs(seen[i] - seen[i - 1]) < 0.12, 'her ears jumped');
});
test('when she runs or nods off, her ears go back to rest without a jump, and stay', () => {
  const step = createEars(seeded(7)); let a = 0;
  for (let i = 0; i < 6000 && Math.abs(a) < 0.5; i++) a = step(1 / 60, true);
  assert.ok(Math.abs(a) >= 0.5);
  for (let i = 0; i < 60; i++) { const b = step(1 / 60, false); assert.ok(Math.abs(b - a) < 0.12); a = b; }
  for (let i = 0; i < 1200; i++) assert.ok(Math.abs(step(1 / 60, false)) < 0.02);
});
