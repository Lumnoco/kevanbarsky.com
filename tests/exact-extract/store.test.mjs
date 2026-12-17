// KEV-543: JSON export/import round trip and rejection of bad files.
import test from 'node:test';
import assert from 'node:assert/strict';
import { load } from './load.mjs';
const C = load('curve.js');
const presets = load('presets.js');
const store = load('store.js');

test('export then import returns the same profile', () => {
  const p = presets[1];
  const state = { recipe: globalThis.EE.presetRecipe(p), shot: p.shot };
  const back = store.parse(store.serialize(state));
  assert.deepEqual(back.recipe, state.recipe);
  assert.equal(back.shot.dose, p.shot.dose);
  assert.equal(back.shot.target, p.shot.target);
});

test('import rejects non-profiles with a plain message', () => {
  assert.throws(() => store.parse('not json'), /not valid JSON/);
  assert.throws(() => store.parse('{"hello":1}'), /not an Exact Extract profile/);
  assert.throws(() => store.parse('null'), /not an Exact Extract profile/);
  assert.throws(() => store.parse('{"format":"exact-extract-profile","version":9,"profile":{}}'), /Unsupported/);
});

test('imported out-of-range values are kept so validation can report them', () => {
  const doc = { format: 'exact-extract-profile', version: 1, profile: { weight: 36, stages: [{ time: 99, bar: 9 }] } };
  const { recipe } = store.parse(JSON.stringify(doc));
  assert.equal(recipe.stages[0].time, 99);
  assert.ok(C.validate(recipe).length > 0);
});

test('an old saved profile with slot and upload fields still loads', () => {
  const doc = { format: 'exact-extract-profile', version: 1,
    profile: { name: 'Old', slot: 3, mode: 1, brewByWeight: true, water: 36, weight: 40, flow: 4, autoLinkOpen: 0,
      stages: [{ time: 5, bar: 3, flow: 2, awaitTime: 0, priority: 0, pumpSet: 1 }] },
    shot: { dose: 18, grind: 0.5, target: 40 } };
  const { recipe } = store.parse(JSON.stringify(doc));
  assert.equal(recipe.name, 'Old');
  assert.equal(recipe.slot, undefined);
  assert.equal(recipe.stages[0].time, 5);
});

// ---- KEV-543: profile library and shot history ----
const stubShot = (over = {}) => ({ id: 'a', at: 1000, profileId: 'classic', profileName: 'Classic 9 bar', grindUm: 176, dose: 18,
  target: 36, seconds: 28.4, weight: 36.2, endedBy: 'target',
  samples: [{ t: 0, pressure: 0, pumpFlow: 0, flow: 0, weight: 0, temp: 93.2 }, { t: 28.4, pressure: 9, pumpFlow: 2, flow: 1.5, weight: 36.2, temp: 93 }],
  rating: { acidity: -1, bitterness: null, sweetness: 0, body: null, overall: 4 }, ...over });

test('history round trip keeps profile, grind, dose, yield, time, weight, samples and rating', () => {
  const list = [stubShot({ id: 'b', at: 2000 }), stubShot()];
  const back = store.parseHistory(JSON.stringify(list));
  assert.equal(back.length, 2);
  assert.equal(back[0].id, 'b'); // newest first
  assert.deepEqual(back[1], list[1]);
});

test('history tolerates old, partial and garbage entries', () => {
  assert.deepEqual(store.parseHistory('not json'), []);
  assert.deepEqual(store.parseHistory('{"a":1}'), []);
  // An old save: grind was 0..1, no rating, no ids, odd extra fields.
  const old = { at: 5, profileName: 'Old', grind: 0.5, dose: 18, target: 36, seconds: 30, weight: 36, whatever: 1, samples: [{ t: 1 }, 'x', null] };
  const back = store.parseHistory(JSON.stringify([old, null, 7, 'x']));
  assert.equal(back.length, 1);
  assert.equal(back[0].grindUm, 180);
  assert.equal(back[0].samples.length, 1);
  assert.deepEqual(back[0].rating, { acidity: null, bitterness: null, sweetness: null, body: null, overall: null });
  assert.ok(back[0].id.length > 0);
});

test('ratings outside the scale are dropped, not kept', () => {
  const back = store.parseHistory(JSON.stringify([stubShot({ rating: { acidity: 5, body: 1.5, sweetness: 2, overall: 9 } })]));
  assert.deepEqual(back[0].rating, { acidity: null, bitterness: null, sweetness: 2, body: null, overall: null });
});

test('downsample keeps the first and last sample and thins the rest', () => {
  const s = Array.from({ length: 301 }, (_, i) => ({ t: i / 10 }));
  const d = store.downsample(s, 5);
  assert.equal(d[0].t, 0);
  assert.equal(d[d.length - 1].t, 30);
  assert.equal(d.length, 61);
  assert.equal(store.downsample(s.slice(0, 7), 5).length, 3); // 0, 5, and the last (6)
});

test('profile library: seeded examples validate; bad stored data falls back or is repaired', () => {
  const seed = store.seedProfiles();
  assert.ok(seed.length >= 3);
  for (const p of seed) assert.deepEqual(C.validate(store.recipeOf(p)), [], p.id);
  assert.equal(store.parseProfiles('nope'), null);
  assert.equal(store.parseProfiles('[]'), null);
  const back = store.parseProfiles(JSON.stringify([{ name: 'Mine', grindUm: 9999, stages: [{ time: 5, bar: 3 }] }, 3]));
  assert.equal(back.length, 1);
  assert.equal(back[0].grindUm, 230);
  assert.equal(back[0].dose, 18);
  assert.equal(back[0].stages[0].time, 5);
});
