// The Projects objects' moves (KEV-557), run on the real models without a screen.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { OBJECT_MOVES, tiptoe, timecode, strokeAt, stitch, poured } from '../../src/scenes/object-moves.ts';
import { panel, COLS, ROWS, LAP } from '../../src/scenes/rack-dogs.ts';
import { takeTurns } from '../../src/scenes/take-turns.ts';
import { tuned } from '../../src/scenes/tune.ts';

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
      assert.ok(Math.abs(stand.rotation.y) < (name === 'sewing machine' ? 0.51 : 0.3)); // it turns further, to show its handwheel's face (Kevan)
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

test('monitor: no blocks to the right of the divider, and it stops past Zoë but short of the PHOTO label', async () => {
  const { move, scene } = await stage('monitor'), [blocks] = meshes(scene.getObjectByName('blocky')), divider = scene.getObjectByName('divider').position;
  const p = blocks.geometry.attributes.position;
  let least = 0;
  move.start();
  for (let i = 0; i < 700; i++) {
    if (i === 500) move.stop();
    move.update(1 / 60);
    let right = -1;
    for (let k = 0; k < p.count; k++) right = Math.max(right, p.getX(k) * blocks.scale.x + blocks.position.x);
    assert.ok(Math.abs(right - divider.x) < 1e-4, `${right} ${divider.x}`);
    least = Math.min(least, divider.x);
  }
  assert.ok(least < -0.165 && least - 0.0166 > -0.198, `${least}`); // her fur ends at 0.155; the knob is 0.0166 wide, the label ends at 0.198
});

test('speaker: the cone goes out and in on the beat, and the surround stays joined to it and to the frame', async () => {
  const { move, scene } = await stage('speaker'), woofer = scene.getObjectByName('woofer').position, [ring] = meshes(scene.getObjectByName('surround')), p = ring.geometry.attributes.position;
  const z0 = woofer.z, own = Array.from({ length: p.count }, (_, i) => p.getZ(i)), r = own.map((_, i) => Math.hypot(p.getX(i) * ring.scale.x + ring.position.x, p.getY(i) * ring.scale.y + ring.position.y));
  assert.ok(Math.min(...r) < 0.0502 && Math.max(...r) > 0.0615);
  let most = 0, beats = 0, up = false, last = 0;
  move.start();
  for (let i = 0; i < 600; i++) {
    move.update(1 / 60);
    const x = woofer.z - z0;
    assert.ok(Math.abs(x - last) < 0.0003, 'no sharp kick'); last = x;
    if (x > 0.0014 && !up) { beats++; up = true; } else if (x < 0.0004) up = false;
    most = Math.max(most, x);
    for (let k = 0; k < p.count; k += 7) {
      const moved = (p.getZ(k) - own[k]) * ring.scale.z;
      if (r[k] < 0.0502) assert.ok(Math.abs(moved - x) < 1e-6);
      if (r[k] > 0.0615) assert.ok(Math.abs(moved) < 1e-6);
    }
  }
  assert.ok(most > 0.0016 && most < 0.0024, `out ${most}`);
  assert.ok(beats >= 11 && beats <= 14, `${beats} beats in 10 seconds`);
});

test('espresso machine: green Start at rest, red STOP on hover, then Start again', async () => {
  const { move, scene } = await stage('espresso machine'), shows = () => ['button-start', 'button-stop'].map((n) => scene.getObjectByName(n).visible);
  assert.deepEqual(shows(), [true, false]);
  move.start();
  for (let i = 0; i < 400; i++) { move.update(1 / 60); assert.deepEqual(shows(), [false, true]); }
  move.stop();
  rest(move);
  assert.deepEqual(shows(), [true, false]);
});

test('espresso machine: coffee falls before the cup fills, chart and figures only run forward, and it is all done within a turn on phones', async () => {
  const { move, scene } = await stage('espresso machine'), [lines] = meshes(scene.getObjectByName('chart')), all = lines.geometry.index.count;
  const made = meshes(scene).filter((o) => !o.material.name), stream = made.find((o) => !o.frustumCulled), foam = made.find((o) => o !== stream);
  const read = (name) => { // the figures over `name`, or undefined when the modelled ones show
    const own = scene.getObjectByName(name);
    if (own.visible) return undefined;
    const places = own.parent.children.filter((o) => o.isGroup && !o.name && Math.abs(o.position.y - own.position.y) < 1e-9 && o.position.x >= own.position.x - 1e-9 && o.position.x < own.position.x + 0.02);
    assert.equal(places.length, 4);
    return +places.map((o) => o.children.findIndex((g) => g.visible)).map((k) => (k < 0 ? '' : '0123456789.'[k])).join('');
  };
  const floor = scene.getObjectByName('cup').position.y;
  assert.ok(!foam.visible && !stream.visible && read('clock') === undefined);
  let drawn = 0, level = 0, fell = false, seconds = 0, weight = 0, started = false;
  move.start();
  for (let i = 0; i < 270; i++) { // 4.5 seconds: a turn on phones
    move.update(1 / 60);
    const n = lines.geometry.drawRange.count, h = foam.visible ? foam.position.y - floor : 0;
    if (!started) started = n < 200; else { assert.ok(n >= drawn); assert.ok(h >= level - 1e-9); }
    if (h) assert.ok(fell, 'something fell first');
    fell ||= stream.visible;
    const s = read('clock'), g = read('grams');
    if (s !== undefined) { assert.ok(s >= seconds && g >= weight && s <= 28 && g <= 36); seconds = s; weight = g; }
    drawn = n; level = h;
  }
  assert.ok(started && fell && seconds > 26 && weight > 33);
  assert.ok(drawn === all && read('clock') === undefined && level > 0.018, `level ${level}`);
  move.stop();
  while (move.update(1 / 60)) { const h = foam.visible ? foam.position.y - floor : 0; assert.ok(h <= level + 1e-9); level = h; }
  assert.ok(!foam.visible && !stream.visible);
  assert.equal(poured(5), 0);
  assert.equal(poured(28), 1);
});

test('sewing machine: wheel, needle, and lever keep in step, the wheel never turns back, and the needle stops at the top', async () => {
  assert.deepEqual(stitch(0), { needle: 0, lever: 0 });
  assert.ok(Math.abs(stitch(Math.PI).needle - 0.0307) < 1e-9);
  const { move, scene } = await stage('sewing machine'), wheel = scene.getObjectByName('handwheel').rotation, needle = scene.getObjectByName('needle-bar').position, lever = scene.getObjectByName('take-up').rotation, top = needle.y;
  let low = 0, down = 0;
  move.start();
  for (let i = 0; i < 700; i++) {
    if (i === 300) move.stop();
    const was = wheel.x; move.update(1 / 60);
    const step = (wheel.x - was + Math.PI * 3) % (Math.PI * 2) - Math.PI, now = stitch(wheel.x);
    assert.ok(step > -2e-3 && step < 0.4, `stepped ${step}`);
    assert.ok(Math.abs(top - needle.y - now.needle) < 1e-9 && Math.abs(lever.x - now.lever) < 1e-9);
    low = Math.max(low, top - needle.y); down = Math.max(down, lever.x);
  }
  assert.ok(low > 0.03 && down > 0.7);
  assert.equal(needle.y, top);
});

test('handlebars: the map always fills its place on the screen, and the ride ends standing still at the end of the route', async () => {
  const { move, scene } = await stage('handlebars'), at = (n) => scene.getObjectByName(n), far = at('map-far'), rider = at('rider');
  const text = () => { const out = []; scene.traverse((o) => { if (/^speed-/.test(o.name) && !o.name.endsWith('-mesh') && o.visible && o.parent.visible && o.parent.name !== 'computer') out.push([o.parent.position.x, o.name.slice(6).replace('dot', '.')]); }); return out.sort((a, b) => a[0] - b[0]).map((x) => x[1]).join(''); };
  const flat = (o) => { // its size in the computer's own frame, where the screen lies flat
    const b = new THREE.Box3(), p = new THREE.Vector3(), into = at('computer').matrixWorld.clone().invert(), m = new THREE.Matrix4();
    for (const { geometry: { attributes: { position: q } }, matrixWorld } of meshes(o)) { m.multiplyMatrices(into, matrixWorld); for (let i = 0; i < q.count; i++) b.expandByPoint(p.fromBufferAttribute(q, i).applyMatrix4(m)); }
    return b;
  };
  assert.ok(at('map').visible && at('speed').visible && !far.visible);
  const x0 = rider.position.x + (0 - 63.04) * (0.048 / 246), z0 = rider.position.z + (78 - 205.77) * (0.079 / 405), seen = new Set();
  move.start();
  for (let i = 0; i < 1500; i++) {
    move.update(1 / 60);
    assert.ok(far.visible && !at('map').visible && !at('speed').visible);
    if (i % 20 === 0) {
      scene.parent.updateMatrixWorld(true);
      const b = flat(far);
      assert.ok(b.min.x <= x0 + 1e-4 && b.max.x >= x0 + 0.048 - 1e-4 && b.min.z <= z0 + 1e-4 && b.max.z >= z0 + (190 * 0.079) / 405 - 1e-4, `gap at ${(i / 60).toFixed(1)} s`);
      seen.add(text());
    }
  }
  assert.ok(seen.has('28.4') && seen.size > 8, [...seen].join(' '));
  for (const t of seen) assert.match(t, /^[0-3]?\d\.\d$/);
  assert.equal(text(), '0.0');
  move.stop(); rest(move);
  assert.ok(at('map').visible && at('speed').visible && !far.visible);
});

test('handlebars: steer into the corners both ways, brake for them, and ride straight in between', async () => {
  const { move, stand, scene } = await stage('handlebars'), lever = scene.getObjectByName('lever-left').rotation, rider = scene.getObjectByName('rider').rotation;
  let left = 0, right = 0, brake = 0, follows = 0;
  move.start();
  for (let i = 0; i < 900; i++) {
    const was = rider.y;
    move.update(1 / 60);
    left = Math.max(left, stand.rotation.y); right = Math.min(right, stand.rotation.y); brake = Math.min(brake, lever.x);
    follows += (rider.y - was) * stand.rotation.y; // turning the same way as the arrow on the map
  }
  assert.ok(left > 0.08 && right < -0.12, `left ${left}, right ${right}`);
  assert.ok(brake < -0.04 && brake >= -0.12, `brake ${brake}`);
  assert.ok(follows > 0, `${follows}`);
  assert.ok(Math.abs(stand.rotation.y) < 0.02 && Math.abs(lever.x) < 1e-3, 'straight and off the brakes at the park');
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

test('mini rack: the dogs walk on until they are back where they stood, and the lights go out', async () => {
  const { move, scene } = await stage('mini rack'), mesh = [], lamps = [];
  scene.getObjectByName('screen').traverse((o) => o.isMesh && mesh.push(o));
  scene.traverse((o) => { if (o.name.startsWith('lamps-')) o.traverse((m) => m.isMesh && lamps.push(m)); });
  const color = (m) => m.geometry.attributes.color, asBuilt = [...mesh, ...lamps].map(color), glow = scene.getObjectByName('glow');
  assert.ok(!glow.visible);
  // The model shows the dogs standing, light for light as rack-dogs.ts draws them.
  const p = new THREE.Vector3(), c = new THREE.Color(), want = new THREE.Color(), standing = panel();
  scene.updateMatrixWorld(true);
  for (const m of mesh) for (let i = 0; i < color(m).count; i++) {
    p.fromBufferAttribute(m.geometry.attributes.position, i).applyMatrix4(m.matrixWorld);
    want.set(standing[Math.round(18.5 - (p.y - 0.33315) / 0.0022) * COLS + Math.round(p.x / 0.0022 + 47.5)]); c.fromBufferAttribute(color(m), i);
    assert.ok(Math.abs(c.r - want.r) + Math.abs(c.g - want.g) + Math.abs(c.b - want.b) < 0.03, `light at ${p.toArray()}`);
  }
  move.start();
  for (let i = 0; i < 150; i++) move.update(1 / 60);
  assert.ok(glow.visible && lamps.some((m) => Math.max(...color(m).array) > 0.8));
  assert.notEqual(color(mesh[0]), asBuilt[0]);
  move.stop();
  rest(move);
  assert.ok(!glow.visible);
  [...mesh, ...lamps].forEach((m, i) => assert.equal(color(m), asBuilt[i]));
});

test('mini rack: the panel starts and ends its lap with both dogs in full view, Zoë the bigger one', () => {
  const lights = (f) => panel(f).filter((c) => c !== '#101013' && c !== '#24402c').length;
  assert.ok(Math.abs(lights(0) - lights()) < 60 && Math.abs(lights(LAP) - lights()) < 60, `${lights()} ${lights(0)} ${lights(LAP)}`);
  for (let k = 0; k < LAP; k++) assert.equal(panel(k).length, COLS * ROWS);
});

test('headset: turns once toward us, settles, and never sways', async () => {
  const { move, stand } = await stage('headset'); let last = 0;
  move.start();
  for (let i = 0; i < 600; i++) { move.update(1 / 60); assert.ok(stand.rotation.y <= last + 1e-9, `turned back at ${i}`); last = stand.rotation.y; }
  assert.ok(Math.abs(last + 0.2) < 1e-3);
});

test('headset: dark at rest, then the logo in six colors, then hello, and dark again', async () => {
  const { move, scene } = await stage('headset'), show = scene.getObjectByName('show'), { position, color } = show.geometry.attributes;
  let glass; scene.traverse((o) => { if (o.isMesh && o.material.name === 'visorinner') glass = o; });
  const edge = new THREE.Box3().setFromObject(glass, true), p = new THREE.Vector3();
  assert.ok(!show.visible);
  /** What is lit (without the soft glow): its box in mm, and how many different colors. */
  const lit = () => {
    const box = new THREE.Box3(), colors = new Set();
    for (let i = 25 * 17; i < color.count; i++) {
      const c = [color.getX(i), color.getY(i), color.getZ(i)];
      if (Math.max(...c) < 0.3) continue;
      box.expandByPoint(p.fromBufferAttribute(position, i));
      colors.add(c.map((v) => v.toFixed(1)).join());
    }
    return { size: box.getSize(new THREE.Vector3()).multiplyScalar(1000), box, colors: colors.size };
  };
  const seen = {};
  move.start();
  for (let i = 1; i <= 270; i++) {
    move.update(1 / 60);
    if (i === 18) assert.equal(lit().colors, 0); // only the glow
    if (i === 45) seen.filling = lit();
    if (i === 100) seen.logo = lit();
    if (i > 45 && i % 5 === 0) { const { box } = lit(); assert.ok(box.min.x > edge.min.x && box.max.x < edge.max.x && box.min.y > edge.min.y && box.max.y < edge.max.y, `runs off the glass at ${i}`); }
  }
  seen.hello = lit();
  assert.ok(seen.filling.colors < 6 && seen.filling.size.y < seen.logo.size.y - 10, 'fills from the bottom');
  assert.equal(seen.logo.colors, 6);
  assert.ok(seen.logo.size.x < 70 && seen.hello.size.x > 120, `${seen.logo.size.x} ${seen.hello.size.x}`);
  move.stop();
  rest(move);
  assert.ok(!show.visible);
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

for (const name of Object.keys(OBJECT_MOVES)) {
  test(`${name}: with its speed and turn changed (KEV-560), still comes back exactly to rest`, async () => {
    for (const by of [{ speed: 3, swing: -2 }, { speed: 0.25, swing: 3 }, { swing: 0 }]) {
      const { move, look, stand } = await stage(name), before = look(), m = tuned(move, stand, by);
      m.start();
      for (let t = 0; t < 4; t += 1 / 60) assert.equal(m.update(1 / 60), true);
      if (by.swing === 0) assert.equal(Math.abs(stand.rotation.y), 0);
      m.stop();
      rest(m, 40);
      assert.deepEqual(look(), before);
    }
  });
}

test('a changed turn is exactly that many times the original, at any moment', async () => {
  const a = await stage('slate'), b = await stage('slate'), m = tuned(b.move, b.stand, { swing: -1.5 });
  a.move.start(); m.start();
  for (let i = 0; i < 120; i++) { a.move.update(1 / 60); m.update(1 / 60); assert.ok(Math.abs(b.stand.rotation.y + 1.5 * a.stand.rotation.y) < 1e-12); }
});

test('cardboard box: plain at rest, never shuffles while it is flat, and her legs only show when it is up', async () => {
  const { move, scene } = await stage('cardboard box'), carton = scene.getObjectByName('carton').position, face = scene.getObjectByName('face'), bang = scene.getObjectByName('bang');
  move.start();
  let far = 0, high = 0, alerts = 0, was = false, froze = false;
  for (let i = 0; i < 60 * 12; i++) {
    const x = scene.position.x;
    move.update(1 / 60);
    if (bang.visible && i > 20) assert.ok(carton.y === 0 && scene.position.x === 0, 'moved before the ! was gone');
    if (carton.y < 0.02) assert.ok(Math.abs(scene.position.x - x) < 1e-6, `slid flat at ${i}`);
    far = Math.max(far, scene.position.x); high = Math.max(high, carton.y);
    froze ||= carton.y < 0.001 && scene.position.x > 0.07;
    if (bang.visible && !was) alerts++;
    was = bang.visible;
  }
  assert.ok(far > 0.08 && far < 0.09 && high > 0.08 && high < 0.1 && froze && alerts === 1 && face.visible, JSON.stringify({ far, high, froze, alerts }));
  move.stop(); rest(move);
  assert.ok(carton.y === 0 && scene.position.x === 0);
});

test('cardboard box: a paw on the floor stays on its spot, and swings to the next without a jump', () => {
  const stride = 0.085 / 2;
  for (let p = 0; p < 0.49; p += 0.01) { const a = tiptoe(p), b = tiptoe(p + 0.01); assert.equal(a.lift, 0); assert.ok(Math.abs(a.ahead + p * stride - b.ahead - (p + 0.01) * stride) < 1e-9); }
  for (let p = 0; p < 2; p += 0.001) { const a = tiptoe(p), b = tiptoe(p + 0.001); assert.ok(Math.abs(a.ahead - b.ahead) < 2e-4 && Math.abs(a.lift - b.lift) < 2e-4 && a.lift >= 0, String(p)); }
});
