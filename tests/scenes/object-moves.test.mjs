// The Projects objects' moves (KEV-557), run on the real models without a screen.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OBJECT_MOVES, timecode, strokeAt } from '../../src/scenes/object-moves.ts';
import { takeTurns } from '../../src/scenes/take-turns.ts';

globalThis.self ??= globalThis; // the loader expects a browser
const FILES = { 'telephoto lens': 'telephoto' }; // where the file isn't simply the model's name
async function stage(name) {
  const file = fs.readFileSync(new URL(`../../public/models/objects/${FILES[name] ?? name.replaceAll(' ', '-')}.glb`, import.meta.url));
  const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(file.buffer.slice(file.byteOffset, file.byteOffset + file.length), '');
  const stand = new THREE.Group();
  stand.add(scene);
  const move = OBJECT_MOVES[name](scene, stand);
  /** Everything a viewer could notice, as one list of numbers. */
  const look = () => {
    const out = [];
    stand.updateMatrixWorld(true);
    stand.traverse((o) => {
      out.push(...o.matrixWorld.elements, +o.visible);
      if (o.isMesh) for (const m of [o.material].flat()) out.push(m.opacity, m.emissiveIntensity ?? 0, ...(m.color?.toArray() ?? []), ...(m.emissive?.toArray() ?? []));
    });
    return out.map((n) => n + 0); // -0 is 0
  };
  return { move, look, stand, scene };
}
/** Runs a move until it rests; fails if it never does. */
function rest(move, limit = 12) {
  let t = 0;
  while (move.update(1 / 60)) assert.ok((t += 1 / 60) < limit, 'never came to rest');
  return t;
}

for (const name of Object.keys(OBJECT_MOVES)) {
  test(`${name}: comes back exactly to rest, however long it played`, async () => {
    const { move, look } = await stage(name), before = look();
    for (const seconds of [0.05, 0.3, 0.8, 1.5, 4, 20]) {
      move.start();
      for (let t = 0; t < seconds; t += 1 / 60) assert.equal(move.update(1 / 60), true);
      assert.notDeepEqual(look(), before);
      move.stop();
      const t = rest(move);
      assert.deepEqual(look(), before, `after ${seconds} s`);
      assert.ok(t < 7, `took ${t.toFixed(1)} s to settle after ${seconds} s`);
    }
  });

  test(`${name}: quick on and off never jumps`, async () => {
    const { move, stand, scene } = await stage(name), camera = scene.getObjectByName('camera');
    const at = () => [stand.rotation.y, stand.position.y * 10, camera?.rotation.x ?? 0];
    let was = at(), speed = was.map(() => 0), seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < 300; i++) {
      if (i % 2) move.stop(); else move.start();
      for (let n = Math.ceil(rnd() * 40); n > 0; n--) {
        move.update(1 / 60);
        const now = at(), v = now.map((x, j) => x - was[j]);
        v.forEach((x, j) => assert.ok(Math.abs(x) < 0.02 && Math.abs(x - speed[j]) < 0.004, `step ${x}, was ${speed[j]}`));
        was = now; speed = v;
      }
    }
    move.stop();
    rest(move);
  });

  test(`${name}: only turns on its vertical axis, and never sinks below the line`, async () => {
    const { move, stand } = await stage(name);
    move.start();
    for (let i = 0; i < 900; i++) {
      if (i === 500) move.stop();
      move.update(1 / 60);
      assert.equal(stand.rotation.x, 0);
      assert.equal(stand.rotation.z, 0);
      assert.ok(stand.position.y >= 0);
      assert.ok(Math.abs(stand.rotation.y) < 0.3);
    }
  });
}

test('film pieces: the parts that should move do, and nothing turns back on itself', async () => {
  const turned = async (name, parts, seconds = 2) => {
    const { move, scene } = await stage(name), was = parts.map((n) => scene.getObjectByName(n).rotation.toArray().slice(0, 3));
    move.start();
    for (let t = 0; t < seconds; t += 1 / 60) move.update(1 / 60);
    return parts.map((n, i) => scene.getObjectByName(n).rotation.toArray().slice(0, 3).map((x, j) => x - was[i][j]));
  };
  const [zoom, focus] = await turned('telephoto lens', ['zoom-ring', 'focus-ring']);
  assert.ok(zoom[2] > 0.2 && focus[2] < -0.2);
  const [feed, takeUp] = await turned('cinema camera', ['spool-top', 'spool-bottom'], 0.4);
  assert.ok(feed[0] < 0 && takeUp[0] > 0, 'feed and take-up turn opposite ways, see SPOOLS');
  const [gear, ring] = await turned('cinema camera', ['focus-motor', 'focus-ring'], 1);
  assert.ok(ring[2] > 0.05 && gear[2] < -2 * ring[2], 'the motor drives the ring, so they turn against each other');
  for (const [name, node, way] of [['cinema camera', 'spool-top', -1], ['cinema camera', 'spool-bottom', 1], ['still camera', 'crank', 1]]) {
    const { move, scene } = await stage(name), o = scene.getObjectByName(node);
    move.start();
    for (let i = 0; i < 700; i++) {
      if (i === 400) move.stop();
      const was = o.rotation.x; move.update(1 / 60);
      const step = (way * (o.rotation.x - was) + Math.PI * 3) % (Math.PI * 2) - Math.PI;
      assert.ok(step > -2e-3 && step < 0.2, `${name} stepped ${step}`);
    }
  }
});

test('still camera: the handle is out before the crank turns, and folds away only after it stops', async () => {
  const { move, scene } = await stage('still camera'), crank = scene.getObjectByName('crank'), handle = scene.getObjectByName('crank-handle');
  const out = () => (2 * Math.acos(Math.min(1, Math.abs(handle.quaternion.w)))) / Math.PI;
  let turned = false;
  for (const stopAt of [20, 90, 200]) {
    move.start();
    for (let i = 0; i < 700; i++) { if (i === stopAt) move.stop(); move.update(1 / 60); if (crank.rotation.x) { turned = true; assert.ok(out() > 0.95, `handle ${out()}`); } }
    assert.equal(out(), 0);
  }
  assert.ok(turned);
});

test('drone: lights are off at rest, red first, then red and green in turn', async () => {
  const { move, scene } = await stage('drone');
  let lamp; scene.traverse((o) => { if (o.isMesh && o.material.name === 'led-red') lamp = o.material.emissive; });
  assert.equal(lamp.r + lamp.g, 0);
  move.start();
  let first = '', green = 0, red = 0;
  for (let i = 0; i < 400; i++) { move.update(1 / 60); const c = lamp.g > 0.3 ? 'green' : lamp.r > 0.5 ? 'red' : ''; first ||= c; if (i > 150) { green += c === 'green'; red += c === 'red'; } }
  assert.equal(first, 'red');
  assert.ok(green > 40 && red > 40, `${red} ${green}`);
  move.stop(); rest(move);
  assert.equal(lamp.r + lamp.g, 0);
});

test('timecode rolls over like a real one', () => {
  assert.equal(timecode(0), '00000000');
  assert.equal(timecode(24), '00000100');
  assert.equal(timecode(24 * 60 - 1), '00005923');
  assert.equal(timecode(24 * 86400), '00000000');
});

test('slate: the stick opens gently, claps shut fast, and never goes through the lower one', async () => {
  const { move, scene } = await stage('slate'), stick = scene.getObjectByName('clapper').rotation;
  move.start();
  for (let i = 0; i < 120; i++) { const was = stick.y; move.update(1 / 60); assert.ok(stick.y - was < 0.02); }
  assert.ok(stick.y > 0.37);
  move.stop();
  let n = 0;
  while (stick.y > 0) { move.update(1 / 60); n++; }
  assert.ok(n >= 5 && n <= 10, `shut in ${n} frames`);
  for (let i = 0; i < 400; i++) { if (i % 9 === 0) move[i % 2 ? 'start' : 'stop'](); move.update(1 / 60); assert.ok(stick.y >= 0); }
});

test('slate: the timecode only counts up, freezes the moment the sticks meet, and goes on from there', async () => {
  const { move, scene } = await stage('slate'), stick = scene.getObjectByName('clapper').rotation;
  let mesh; scene.getObjectByName('digits').traverse((o) => o.isMesh && (mesh = o));
  /** Reads the digits back from which strokes are lit. */
  const read = () => {
    const { index, groups, attributes } = mesh.geometry, on = Array.from({ length: 8 }, () => new Set()), p = new THREE.Vector3(), mid = new THREE.Vector3();
    mesh.parent.updateMatrix();
    for (let i = 0; i < groups[0].count; i += 3) {
      mid.set(0, 0, 0);
      for (let k = 0; k < 3; k++) mid.addScaledVector(p.fromBufferAttribute(attributes.position, index.getX(i + k)).applyMatrix4(mesh.parent.matrix), 1000 / 3);
      const n = strokeAt(mid.x, -mid.z);
      if (n !== 'dot') on[+n[0]].add(n[1]);
    }
    const all = ['abcdef', 'bc', 'abdeg', 'abcdg', 'bcfg', 'acdfg', 'acdefg', 'abc', 'abcdefg', 'abcdfg'];
    return Number(on.map((s) => all.indexOf([...s].sort().join(''))).join(''));
  };
  let was = read();
  assert.equal(was, 10241608);
  for (const seconds of [2, 0.2, 5]) {
    move.start();
    for (let t = 0; t < seconds; t += 1 / 60) { move.update(1 / 60); const now = read(); assert.ok(now >= was); was = now; }
    move.stop();
    while (stick.y > 0) { move.update(1 / 60); const now = read(); assert.ok(now >= was); was = now; }
    while (move.update(1 / 60)) assert.equal(read(), was);
  }
  assert.ok(was > 10242200, String(was));
});

test('slate: every stroke is found, and the display starts as modelled', async () => {
  assert.equal(strokeAt(12.4 - 98.25, 13), '0a');
  assert.equal(strokeAt(12.4 - 98.25 + 12.5, -12.9), 'dot'); // the dots sit halfway to the next digit
  const { scene } = await stage('slate');
  const mesh = []; scene.getObjectByName('digits').traverse((o) => o.isMesh && mesh.push(o));
  assert.equal(mesh.length, 1);
  const file = fs.readFileSync(new URL('../../public/models/objects/slate.glb', import.meta.url));
  const json = JSON.parse(file.subarray(20, 20 + file.readUInt32LE(12)).toString()), lit = json.materials.findIndex((m) => m.name === 'led');
  const asModelled = json.accessors[json.meshes.flatMap((m) => m.primitives).find((q) => q.material === lit).indices].count;
  assert.equal(mesh[0].geometry.groups[0].count, asModelled);
});

test('taking turns: one at a time, and nothing to draw in between', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  const log = [], toy = (n) => { let on = false, left = 0; return { start() { on = true; log.push(n); }, stop() { on = false; left = 3; }, update: () => on || left-- > 0 }; };
  let awake = 0;
  const turns = takeTurns([toy('a'), toy('b')], () => awake++);
  turns.show(true);
  assert.equal(turns.update(0.1), false);
  for (let k = 0; k < 3; k++) {
    t.mock.timers.tick(700);
    assert.equal(awake, k + 1);
    let n = 0; while (turns.update(0.1)) n++;
    assert.ok(n > 40 && n < 60);
  }
  assert.deepEqual(log, ['a', 'b', 'a']);
  turns.show(false);
  t.mock.timers.tick(5000);
  assert.equal(log.length, 3); // off screen: nobody starts
});
