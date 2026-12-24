// A throw lands in the same place at the same time whatever the screen's refresh rate (KEV-562).
import assert from 'node:assert/strict';
import { test } from 'node:test';
const { createYard } = await import('../../src/scenes/fetch-physics.ts');

function fly(hz, seconds) {
  const yard = createYard();
  yard.build(4, -10, 2.3);
  const body = yard.toss({ position: { x: 0, y: 0.3, z: 2 }, rotation: { x: 0, y: 0, z: 0, w: 1 }, velocity: { x: 0.5, y: 5, z: -6 }, spin: { x: -8, y: 1, z: 1 }, half: { x: 0.2, y: 0.12, z: 0.15 }, airDrag: 0.1, spinDrag: 0.6, bounce: 0.25 });
  for (let i = 0; i < Math.round(hz * seconds); i++) yard.step(1 / hz);
  const { x, y, z } = body.position;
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
