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
const FILES = { 'telephoto lens': 'telephoto', 'laser scanner': 'scanner' }; // where the file isn't simply the model's name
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

test('drone: lights are off at rest, then steady red in front and green at the back', async () => {
  const { move, scene } = await stage('drone'), lamp = {};
  scene.traverse((o) => { if (o.isMesh && o.material.name.startsWith('led-')) lamp[o.material.name] = o.material.emissive; });
  const red = lamp['led-red'], green = lamp['led-green'], off = () => assert.equal(red.r + red.g + green.r + green.g, 0);
  off();
  move.start();
  for (let i = 0; i < 400; i++) { move.update(1 / 60); if (i > 120) { assert.ok(red.r > 0.95 && red.g < 0.1); assert.ok(green.g > 0.7 && green.r < 0.1); } }
  move.stop(); rest(move);
  off();
});

const meshes = (o) => { const out = []; o.traverse((x) => x.isMesh && out.push(x)); return out; };

test('phone: every cube always shows a top and two solid sides facing us, whichever way it is turned', async () => {
  const { move, scene } = await stage('phone'), [mesh] = meshes(scene.getObjectByName('blocks')), p = mesh.geometry.attributes.position;
  const ACROSS = 0.012 * Math.cos(Math.PI / 6);
  move.start();
  for (let i = 0; i < 420; i++) {
    move.update(1 / 60);
    for (let cube = 0; cube < 4; cube++) {
      const sides = [0, 1, 2].map((face) => { // area on the screen, minus when it faces away
        const q = (cube < 3 ? face * 3 + cube : 9 + face) * 4;
        let a = 0;
        for (let k = 0; k < 4; k++) { const n = q + ((k + 1) % 4); a += (p.getZ(q + k) * p.getX(n) - p.getX(q + k) * p.getZ(n)) / 2; }
        return a;
      });
      assert.ok(Math.abs(sides[0] - ACROSS * 0.012) < 1e-7, `top ${sides[0]}`);
      assert.ok(sides[1] > -1e-9 && sides[2] > -1e-9, `sides ${sides}`);
      assert.ok(sides[1] + sides[2] > ACROSS * 0.012 * 1.4, `sides ${sides}`);
    }
  }
});

test('terminal: types one letter at a time with the cursor ahead of it, then backspaces to the prompt', async () => {
  const { move, scene } = await stage('terminal'), letters = [0, 1, 2, 3, 5, 6, 7].map((i) => scene.getObjectByName(`type-${i}`)), cursor = scene.getObjectByName('cursor');
  const count = () => letters.filter((o) => o.visible).length, start = cursor.position.x;
  assert.equal(count(), 0);
  let was = 0, blinked = false;
  move.start();
  for (let i = 0; i < 240; i++) {
    move.update(1 / 60);
    const n = count();
    assert.ok(n === was || n === was + 1);
    for (const o of letters) if (o.visible) assert.ok(cursor.position.x > o.position.x + 0.005);
    if (n < 7) assert.ok(cursor.visible || !was); else blinked ||= !cursor.visible;
    was = n;
  }
  assert.equal(was, 7);
  assert.ok(blinked);
  move.stop();
  while (move.update(1 / 60)) { const n = count(); assert.ok(n === was || n === was - 1); was = n; }
  assert.equal(was, 0);
  assert.ok(cursor.visible && cursor.position.x === start);
});

test('clipboard: the tick is drawn from its short stroke to its flick, and only fades', async () => {
  const { move, scene } = await stage('clipboard'), node = scene.getObjectByName('tick'), [{ geometry, material }] = meshes(node);
  assert.equal(node.visible, false);
  let was = 0;
  move.start();
  for (let i = 0; i < 120; i++) { move.update(1 / 60); assert.ok(geometry.drawRange.count >= was); was = geometry.drawRange.count; }
  assert.equal(was, geometry.index.count);
  const x = (i) => geometry.attributes.position.getX(geometry.index.getX(i));
  assert.ok(x(0) < x(geometry.index.count - 1));
  move.stop();
  for (let o = 1; move.update(1 / 60); o = material.opacity) assert.ok(material.opacity <= o + 1e-9);
  assert.equal(node.visible, false);
});

test('laser scanner: the mirror is up to speed before the housing turns, the housing stays within half a turn, and the base stands still', async () => {
  const { move, scene, stand } = await stage('laser scanner'), drum = scene.getObjectByName('drum').rotation, housing = scene.getObjectByName('housing').rotation;
  let turned = 0;
  for (const stopAt of [120, 900]) {
    move.start();
    for (let i = 0; i < 1500; i++) {
      if (i === stopAt) move.stop();
      const was = drum.x, at = housing.y;
      move.update(1 / 60);
      const step = (drum.x - was + Math.PI * 3) % (Math.PI * 2) - Math.PI;
      assert.ok(step > -2e-3, `mirror stepped back ${step}`);
      if (!at && housing.y > 1e-6) assert.ok(step > 0.12, `mirror at ${step} when the housing starts`);
      assert.ok(housing.y >= 0 && housing.y <= Math.PI && Math.abs(housing.y - at) < 0.02);
      assert.equal(stand.rotation.y, 0);
      turned = Math.max(turned, housing.y);
    }
    assert.equal(housing.y, 0);
  }
  assert.ok(turned > 3);
});

test('monitor: no blocks to the right of the divider, and the VIDEO label is gone before it gets there', async () => {
  const { move, scene } = await stage('monitor'), [blocks] = meshes(scene.getObjectByName('blocky')), divider = scene.getObjectByName('divider').position, label = meshes(scene.getObjectByName('video-label'));
  const edge = Math.max(...label.map((m) => new THREE.Box3().setFromObject(m).max.x)), p = blocks.geometry.attributes.position;
  let least = 0;
  move.start();
  for (let i = 0; i < 700; i++) {
    if (i === 500) move.stop();
    move.update(1 / 60);
    let right = -1;
    for (let k = 0; k < p.count; k++) right = Math.max(right, p.getX(k) * blocks.scale.x + blocks.position.x);
    assert.ok(Math.abs(right - divider.x) < 1e-4, `${right} ${divider.x}`);
    if (divider.x - 0.016 < edge) assert.ok(label.every((m) => !m.visible));
    least = Math.min(least, divider.x);
  }
  assert.ok(least < -0.25);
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

test('taking turns: one plays at a time, the next starts soon after, and nothing runs off screen', async (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  for (const tail of [0.3, 3]) { // seconds a piece takes to ease back: quicker and slower than the wait
    const log = [], playing = new Set();
    let now = 0, awake = 0;
    const toy = (n) => { let on = false, left = 0; return {
      start() { assert.equal(playing.size, 0); assert.ok(left <= 0, 'was home before its next turn'); on = true; playing.add(n); log.push([n, now]); },
      stop() { on = false; playing.delete(n); left = tail; },
      update(dt) { if (on) return true; left -= dt; return left > 0; },
    }; };
    const turns = takeTurns([toy('a'), toy('b'), toy('c')], () => awake++);
    assert.equal(turns.update(0.1), false);
    turns.show(true);
    const run = (seconds) => { for (let k = 0; k < seconds * 60; k++) { now += 1 / 60; turns.update(1 / 60); t.mock.timers.tick(1000 / 60); } };
    run(30);
    assert.equal(log.map(([n]) => n).join('').slice(0, 5), 'abcab');
    for (let k = 1; k < log.length; k++) assert.ok(Math.abs(log[k][1] - log[k - 1][1] - 5.3) < 0.1, `gap ${log[k][1] - log[k - 1][1]}`);
    turns.end();
    const n = log.length;
    run(12);
    assert.equal(turns.update(0.1), false);
    assert.equal(log.length, n); // nobody starts any more
  }
});

test('taking turns: a lone piece gets home before it goes again', (t) => {
  t.mock.timers.enable({ apis: ['setTimeout'] });
  let on = false, left = 0, starts = 0;
  const turns = takeTurns([{ start() { assert.ok(left <= 0); on = true; starts++; }, stop() { on = false; left = 3; }, update: (dt) => on || (left -= dt) > 0 }], () => {});
  turns.show(true);
  for (let k = 0; k < 1500; k++) { turns.update(1 / 60); t.mock.timers.tick(1000 / 60); }
  assert.ok(starts >= 3);
});
