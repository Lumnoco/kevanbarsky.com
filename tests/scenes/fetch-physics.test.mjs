// A throw lands in the same place at the same time whatever the screen's refresh rate (KEV-562).
import assert from 'node:assert/strict';
import { register } from 'node:module';
import { test } from 'node:test';
// Rapier's files leave off '.js', and ours '.ts', for the site's bundler to fill in; Node needs them spelled out.
register('data:text/javascript,' + encodeURIComponent(`export async function resolve(s, c, n) {
  for (const t of [s === '@dimforge/rapier3d' ? s + '/rapier.js' : s, s + '.ts', s + '.js', s + '/index.js']) try { return await n(t, c); } catch {}
  return n(s, c);
}`));
const { createYard } = await import('../../src/scenes/fetch-physics.ts');

function fly(hz, seconds) {
  const yard = createYard();
  yard.build(4, -10, 2.3);
  const body = yard.toss({ at: { x: 0, y: 0.3, z: 2 }, turn: { x: 0, y: 0, z: 0, w: 1 }, velocity: { x: 0.5, y: 5, z: -6 }, spin: { x: -8, y: 1, z: 1 }, half: { x: 0.2, y: 0.12, z: 0.15 }, airDrag: 0.1, spinDrag: 0.6, bounce: 0.25 });
  for (let i = 0; i < Math.round(hz * seconds); i++) yard.step(1 / hz);
  const { x, y, z } = body.translation();
  yard.free();
  return [x, y, z];
}
test('in the air, every screen shows it in the same place', () => {
  const at60 = fly(60, 0.5);
  for (const hz of [30, 120, 144]) fly(hz, 0.5).forEach((v, i) => assert.ok(Math.abs(v - at60[i]) < 0.08, `${hz} Hz: ${fly(hz, 0.5)} against ${at60}`));
});
test('it comes to rest on the ground inside the fence', () => {
  const [x, y, z] = fly(120, 6);
  assert.ok(y > 0.05 && y < 0.25 && Math.abs(x) < 4 && z > -10 && z < 2.3, `${x} ${y} ${z}`);
});
