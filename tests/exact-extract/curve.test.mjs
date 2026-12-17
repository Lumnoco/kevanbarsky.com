// KEV-543: the profile model's limits and plain-language validation.
import test from 'node:test';
import assert from 'node:assert/strict';
import { load } from './load.mjs';
import fs from 'node:fs';
const C = load('curve.js');
const V = JSON.parse(fs.readFileSync(new URL('./limits.json', import.meta.url), 'utf8'));

test('limits match the Swift guard rails', () => {
  assert.deepEqual(C.LIMITS.bar, V.ranges.bar);
  assert.deepEqual(C.LIMITS.time, V.ranges.time_s);
  assert.deepEqual(C.LIMITS.awaitTime, V.ranges.awaitTime_s);
  assert.deepEqual(C.LIMITS.weight, V.ranges.weight_g);
  assert.deepEqual(C.LIMITS.priority, V.ranges.pressureFlowPriority);
  assert.equal(C.LIMITS.shotSeconds, V.ranges.shot_seconds_max);
  assert.equal(C.LAYOUT.maxStages, V.slots.max_stages);
});

test('validation rejects out-of-range stages with plain-language messages', () => {
  const base = () => C.makeRecipe({ weight: 36, stages: [{ time: 10, bar: 9 }] });
  const bad = (mut, field) => {
    const r = base(); mut(r);
    const errs = C.validate(r);
    assert.ok(errs.some((e) => e.field === field), field + ' not flagged: ' + JSON.stringify(errs));
  };
  assert.deepEqual(C.validate(base()), []);
  bad((r) => { r.stages[0].time = 66; }, 'stages[0].time');
  bad((r) => { r.stages[0].time = -1; }, 'stages[0].time');
  bad((r) => { r.stages[0].bar = 20.5; }, 'stages[0].bar');
  bad((r) => { r.stages[0].flow = 21; }, 'stages[0].flow');
  bad((r) => { r.stages[0].awaitTime = 70; }, 'stages[0].awaitTime');
  bad((r) => { r.stages[0].priority = 4; }, 'stages[0].priority');
  bad((r) => { r.stages[0].time = NaN; }, 'stages[0].time');
  bad((r) => { r.weight = 0; }, 'weight');
  bad((r) => { r.weight = 2001; }, 'weight');
  bad((r) => { r.stages = Array.from({ length: 19 }, () => C.makeStage({ time: 1 })); }, 'stages');
  const msg = (() => { const r = base(); r.stages[0].bar = 25; return C.validate(r)[0].message; })();
  assert.match(msg, /Stage 1: pressure must be between 0 and 20 bar \(you entered 25\)/);
});

test('18 stages are accepted', () => {
  const r = C.makeRecipe({ weight: 36, stages: Array.from({ length: 18 }, () => C.makeStage({ time: 1, bar: 9 })) });
  assert.deepEqual(C.validate(r), []);
});

test('makeRecipe ignores unknown fields from older saved profiles', () => {
  const r = C.makeRecipe({ name: 'x', slot: 3, mode: 1, weight: 40, stages: [{ time: 5, bar: 6, pumpSet: 1 }] });
  assert.equal(r.slot, undefined);
  assert.equal(r.stages[0].pumpSet, undefined);
  assert.equal(r.weight, 40);
});
