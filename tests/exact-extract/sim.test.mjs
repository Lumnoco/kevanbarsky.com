// KEV-543: the illustrative simulator and the stop-at-weight port.
import test from 'node:test';
import assert from 'node:assert/strict';
import { load } from './load.mjs';
const C = load('curve.js');
const S = load('sim.js');
const presets = load('presets.js');
const recipeOf = (p) => globalThis.EE.presetRecipe(p);

test('default 9-bar shot (18 g in, 36 g out, starting grind) finishes in 17-45 s', () => {
  const p = presets.find((x) => x.id === 'classic');
  const out = S.simulate(recipeOf(p), p.shot);
  assert.ok(out.stoppedAt >= 17 && out.stoppedAt <= 45, 'stopped at ' + out.stoppedAt);
  assert.equal(out.endedBy, 'target');
});

test('pump stops at target weight: final weight lands close to the target, never before it', () => {
  const p = presets.find((x) => x.id === 'classic');
  const out = S.simulate(recipeOf(p), p.shot);
  assert.ok(out.finalWeight >= p.shot.target - 0.5, 'final ' + out.finalWeight);
  assert.ok(out.finalWeight <= p.shot.target + 4, 'final ' + out.finalWeight);
  const at = out.samples.find((s) => s.t >= out.stoppedAt + 0.2);
  assert.equal(at.pumpFlow, 0);
});

test('every example profile validates and stops on target at its suggested settings', () => {
  for (const p of presets) {
    assert.deepEqual(C.validate(recipeOf(p)), [], p.id);
    const out = S.simulate(recipeOf(p), p.shot);
    assert.equal(out.endedBy, 'target', p.id);
    assert.ok(out.stoppedAt >= 15 && out.stoppedAt <= 45, p.id + ' ' + out.stoppedAt);
  }
});

test('a finer grind runs slower than a coarser one (0..1 grind value)', () => {
  const p = presets[0];
  const t = (grind) => S.simulate(recipeOf(p), { dose: 18, target: 36, grind }).stoppedAt;
  assert.ok(t(0.3) < t(0.5) && t(0.5) < t(0.7));
});

test('a curve that ends before the target reports it', () => {
  const r = C.makeRecipe({ brewByWeight: true, weight: 36, stages: [{ time: 5, bar: 3, priority: 0 }] });
  assert.equal(S.simulate(r, { dose: 18, grind: 0.5, target: 36 }).endedBy, 'curve');
});

test('StopAtWeight port: hold-off, prediction from flow, and safety net', () => {
  let c = new S.StopAtWeight(36);
  assert.equal(c.observe(40, 1, 2), null); // inside the 5 s hold-off
  // median of the last three readings (35.5, 35.6, 35.7) is 35.6; 35.6 + 2 g/s * 0.5 s = 36.6 >= 36
  c = new S.StopAtWeight(36);
  for (const w of [35.5, 35.6]) assert.equal(c.observe(w, 0, 6), null); // flow too low to predict
  const r = c.observe(35.7, 2, 7);
  assert.equal(r.type, 'predicted');
  assert.ok(Math.abs(r.projected - 36.6) < 1e-9);
  assert.equal(c.observe(10, 2, 8), r); // stays stopped
  // already at target: safety net fires whatever the flow
  c = new S.StopAtWeight(36);
  for (const w of [36.2, 36.3, 36.4]) c.observe(w, 0, 6);
  assert.equal(c.reason.type, 'reached');
});

// The pressure loop sawtoothed after every stage change when the physics
// stepped at 0.1 s (it zigzagged up and down on consecutive samples). Every example profile must trace a smooth line. KEV-543.
test('pressure has no step-to-step sawtooth in any example profile', () => {
  for (const p of presets) {
    const s = S.simulate(recipeOf(p), p.shot).samples;
    let flips = 0;
    // A sawtooth reverses twice running; one reversal is a real event, such
    // as the dip as the dry puck soaks up water just before a stage change.
    const d = (i) => s[i].pressure - s[i - 1].pressure, big = (x) => Math.abs(x) > 0.05;
    for (let i = 3; i < s.length; i++) {
      const [x, y, z] = [d(i - 2), d(i - 1), d(i)];
      if (x * y < 0 && y * z < 0 && big(x) && big(y) && big(z)) flips++;
    }
    assert.equal(flips, 0, p.id + ' swings ' + flips + ' times');
  }
});

test('samples stay 0.1 s apart, the rate playback indexes by', () => {
  const p = presets.find((x) => x.id === 'classic');
  const s = S.simulate(recipeOf(p), p.shot).samples;
  assert.equal(S.PARAMS.sampleEvery, 0.1);
  assert.ok(Math.abs(s[11].t - s[10].t - 0.1) < 1e-6, 'gap ' + (s[11].t - s[10].t));
});

// ---- KEV-543: the dial-in loop (grind in micrometres, temperature) ----
const classic = presets.find((x) => x.id === 'classic');
const pull = (um, p = classic) => S.simulate(recipeOf(p), { dose: p.shot.dose, target: p.shot.target, grindUm: um });

test('grind mapping is monotonic: every finer step (smaller um) runs longer', () => {
  let prev = 0;
  for (let um = 230; um >= 130; um -= 10) {
    const t = pull(um).stoppedAt;
    assert.ok(t >= prev, um + ' um took ' + t + ' s after ' + prev + ' s');
    prev = t;
  }
  assert.ok(S.grindFromUm(150) > S.grindFromUm(180));
});

test('default first shot at the starting grind runs fast (17-22 s)', () => {
  const o = pull(classic.shot.grindUm);
  assert.equal(classic.shot.grindUm, 180);
  assert.ok(o.stoppedAt >= 17 && o.stoppedAt <= 22, 'took ' + o.stoppedAt);
});

test('a sensible finer adjustment reaches 26-32 s, in steps a visitor would take', () => {
  const t170 = pull(170).stoppedAt, t164 = pull(164).stoppedAt;
  assert.ok(t170 > pull(180).stoppedAt, '170 um should be slower than 180 um');
  assert.ok(t164 >= 26 && t164 <= 32, '164 um took ' + t164);
});

test('a very fine grind runs long (over 38 s)', () => {
  const t = pull(150).stoppedAt;
  assert.ok(t > 38, '150 um took ' + t);
});


test('brew temperature is in every sample, within 85-100 C, and dips at the start of flow', () => {
  for (const p of presets) {
    const s = S.simulate(recipeOf(p), p.shot).samples;
    for (const x of s) assert.ok(typeof x.temp === 'number' && x.temp >= 85 && x.temp <= 100, p.id + ' temp ' + x.temp);
    const lo = Math.min(...s.map((x) => x.temp));
    assert.ok(lo < S.PARAMS.tempSet - 0.5, p.id + ' should dip, lowest ' + lo);
    assert.ok(lo > S.PARAMS.tempSet - 4, p.id + ' dip too deep ' + lo);
  }
  assert.equal(S.brewTemp(0), S.PARAMS.tempSet);
});

test('free run follows the setpoint: pressure rises toward it and falls when it is lowered', () => {
  const f = new S.FreeRun({ dose: 18, grindUm: 180 });
  let s;
  for (let i = 0; i < 100; i++) s = f.advance(0.1, 6, true);
  assert.ok(s.pressure > 4.5 && s.pressure < 7.5, 'at 6 bar setpoint: ' + s.pressure);
  const high = s.pressure;
  for (let i = 0; i < 100; i++) s = f.advance(0.1, 3, true);
  assert.ok(s.pressure < high - 1, 'after lowering: ' + s.pressure);
  for (let i = 0; i < 100; i++) s = f.advance(0.1, 3, false);
  assert.ok(s.pressure < 1 && s.pumpFlow === 0, 'pump off: ' + s.pressure);
  assert.ok(s.temp >= 85 && s.temp <= 100);
});
