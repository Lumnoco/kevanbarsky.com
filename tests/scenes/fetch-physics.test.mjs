// A throw lands in the same place at the same time whatever the screen's refresh rate (KEV-562).
import assert from 'node:assert/strict';
import { test } from 'node:test';
const { createYard, readThrow } = await import('../../src/scenes/fetch-physics.ts');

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

// ---- how she reads a throw (KEV-572)
const RUN = 4.2, dog = (at) => ({ x: 0, z: 1.2, mouth: 0.75, speed: RUN, catches: true, low: 0.45, ...at });
function thrownPath(up, side) {
  const yard = createYard();
  yard.build(4, -10, 2.3);
  const p = Math.min(4, Math.max(0.5, up));
  return yard.lookAhead(yard.toss({ position: { x: 0, y: 0.3, z: 2 }, half: { x: 0.2, y: 0.12, z: 0.15 }, velocity: { x: side * 2.2, y: Math.min(7.5, 2.4 + 1.3 * p), z: -Math.min(11, 3 + 2.1 * p) }, spin: { x: -8, y: 1, z: 1 }, airDrag: 0.1, spinDrag: 0.6, bounce: 0.225, friction: 0.85 }));
}
test('whatever the throw, she runs for a spot she can be at in time and take it from', () => {
  for (let up = 0.5; up <= 4; up += 0.5) for (let side = -1.5; side <= 1.5; side += 0.5) {
    const path = thrownPath(up, side), who = dog(), aim = readThrow(path, 0, who);
    const inTime = Math.hypot(aim.position.x - who.x, aim.position.z - who.z) <= RUN * aim.time;
    assert.ok(aim === path.at(-1) || (inTime && (aim.speed < 1.2 || aim.position.y > 0.3)), `${up} ${side}`);
  }
});
test('too slow to get there, she heads for where it ends', () => {
  const path = thrownPath(4, 1);
  assert.equal(readThrow(path, 0, dog({ speed: 0.01 })), path.at(-1));
});
test('the big camera is never caught in the air', () => {
  for (let up = 0.5; up <= 4; up += 0.5) { const path = thrownPath(up, 0), aim = readThrow(path, 0, dog({ speed: 50, catches: false })); assert.ok(aim.position.y < 0.45 && aim.speed < 1.2 || aim === path.at(-1)); }
});
test('she never aims for a moment that has passed', () => {
  const path = thrownPath(2, 0);
  for (let ago = 0; ago < path.at(-1).time; ago += 0.1) assert.ok(readThrow(path, ago, dog()).time >= ago);
});
