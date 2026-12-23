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
