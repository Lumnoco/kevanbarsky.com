// Zoë gets up from a nap with nothing of it left in her legs (KEV-562). Her real model isn't in the repo, so this
// drives her movement on a stick-figure skeleton with the same joints.
import test from 'node:test';
import assert from 'node:assert/strict';
import { registerHooks } from 'node:module';
import * as THREE from 'three';

// The site's own files import each other without ".ts", which Node doesn't do by itself.
registerHooks({
  resolve(id, context, next) {
    try { return next(id, context); } catch (e) { if (id.startsWith('.')) return next(`${id}.ts`, context); throw e; }
  },
});
const { createMotion, LEGS } = await import('../../src/scenes/zoe-rig.ts');
const { HERS } = await import('../../src/scenes/zoe-meshy.ts');

function stickDog() {
  const root = new THREE.Group(), bones = [], at = new Map(), named = {};
  const joint = (name, parent, x, y, z = 0) => {
    const b = new THREE.Bone(), p = new THREE.Vector3(x, y, z);
    b.name = name;
    b.position.copy(p).sub(at.get(named[parent]) ?? new THREE.Vector3());
    (named[parent] ?? root).add(b);
    bones.push(b); at.set(b, p); named[name] = b;
  };
  joint('body', null, 0, 0);
  joint('spine', 'body', -0.07, 0.47); joint('chest', 'spine', 0.12, 0.47);
  joint('neck', 'chest', 0.27, 0.52); joint('head', 'neck', 0.4, 0.62);
  joint('earL', 'head', 0.38, 0.7, -0.06); joint('earR', 'head', 0.38, 0.7, 0.06);
  for (const [side, z] of [['L', -0.08], ['R', 0.08]]) {
    joint(`front${side}Blade`, 'chest', 0.2, 0.48, z);
    [['front', 0.2, 0.4], ['front', 0.17, 0.25], ['front', 0.18, 0.09], ['front', 0.21, 0.03]].forEach(([l, x, y], i) => joint(l + side + ['', '2', '3', 'Pad'][i], i ? l + side + ['', '2', '3'][i - 1] : `front${side}Blade`, x, y, z));
    [['hind', -0.25, 0.42], ['hind', -0.2, 0.27], ['hind', -0.33, 0.14], ['hind', -0.28, 0.03]].forEach(([l, x, y], i) => joint(l + side + ['', '2', '3', 'Pad'][i], i ? l + side + ['', '2', '3'][i - 1] : 'body', x, y, z));
  }
  const tail = ['tail', 'tail2', 'tail3', 'tail4', 'tail5', 'tail6'];
  tail.forEach((t, i) => joint(t, i ? tail[i - 1] : 'body', -0.36 - 0.06 * i, 0.46));
  const by = (end) => new Map(LEGS.filter((l) => named[l + end]).map((l) => [l, named[l + end]]));
  const { body, spine, chest, neck, head, earL, earR } = named;
  const animate = createMotion({
    root, bones, at, body, spine, chest, neck, head, ears: [earL, earR], v2: true, headYaw: 0, manner: HERS,
    legs: Object.fromEntries(LEGS.map((l) => [l, [named[l], named[`${l}2`], named[`${l}3`]]])),
    tail: tail.map((t) => named[t]), wagAxis: tail.map(() => new THREE.Vector3(0, 1, 0)), blades: by('Blade'), pads: by('Pad'),
  });
  const run = (seconds, how) => { for (let i = 0; i < seconds * 60; i++) animate(1 / 60, { treadmill: true, speed: 0, wag: 0.5, bow: 0, carry: false, look: 0, lean: 0, still: false, ...how }); };
  const where = (name) => { root.updateMatrixWorld(true); return named[name].getWorldPosition(new THREE.Vector3()); };
  return { run, where, animate, bones, legs: bones.filter((b) => /front|hind/.test(b.name)) };
}

test('after a nap she stands exactly as if she had never lain down', () => {
  const napped = stickDog(), awake = stickDog();
  napped.run(4, { sleep: 1 });
  awake.run(4, {});
  const apart = () => Math.max(...napped.legs.map((b, i) => b.quaternion.angleTo(awake.legs[i].quaternion)));
  assert.ok(apart() > 0.5, `asleep, her legs should be folded; furthest joint is only ${apart()} away`);
  napped.run(4, {});
  awake.run(4, {});
  assert.ok(apart() < 0.03, `a leg joint is still turned ${apart().toFixed(3)} radians from the nap`);
});

test('reaching down, her head goes to the floor while her front paws stay where they are, and she comes back up', () => {
  const dog = stickDog();
  dog.run(2, {});
  const head = dog.where('head'), paw = dog.where('frontRPad');
  dog.run(2, { dip: 1 });
  assert.ok(dog.where('head').y < 0.55 * head.y, `her head only came down from ${head.y.toFixed(2)} to ${dog.where('head').y.toFixed(2)}`);
  assert.ok(dog.where('frontRPad').distanceTo(paw) < 0.02, `a front paw moved ${dog.where('frontRPad').distanceTo(paw).toFixed(3)}`);
  dog.run(3, {});
  assert.ok(dog.where('head').distanceTo(head) < 0.02);
});

// Kevan, KEV-562: she should flow from one action into the next. The most any joint turns in a single frame, in radians.
const calm = { treadmill: true, speed: 0, wag: 0.5, bow: 0, carry: false, look: 0, lean: 0, still: false };
for (const [name, from, to] of [
  ['looking round, then off after a throw', { look: 0.7 }, { look: 0 }], ['taking hold of something', {}, { carry: true }], ['letting go', { carry: true }, {}],
  ['reaching down', {}, { dip: 1 }], ['reaching down, then carrying', { dip: 1 }, { carry: true }], ['being petted', {}, { pet: 1 }], ['up from a pat', { pet: 1 }, {}], ['a waking stretch', {}, { stretch: 1 }],
]) test(`no jump: ${name}`, () => {
  const dog = stickDog();
  dog.run(3, from);
  let most = 0, joint = '';
  for (let i = 0; i < 90; i++) {
    const before = dog.bones.map((b) => b.quaternion.clone());
    dog.animate(1 / 60, { ...calm, ...to });
    dog.bones.forEach((b, j) => { const a = b.quaternion.angleTo(before[j]); if (a > most && !b.name.startsWith('tail')) { most = a; joint = `${b.name} in frame ${i}`; } });
  }
  // Her straight front legs have to fold quickly as her chest starts down, with her paws kept on the floor.
  assert.ok(most < ('dip' in from || 'dip' in to ? 0.2 : 0.1), `${joint} turned ${most.toFixed(3)}`);
});

test('running, her elbows and knees never snap open', () => {
  const dog = stickDog(), joints = dog.bones.filter((b) => /^(front|hind)[LR]2$/.test(b.name)), was = joints.map(() => []);
  let worst = 0;
  for (let i = 0; i < 60 * 8; i++) {
    const speed = 3.6 * Math.min(1, i / 90) * (i < 300 ? 1 : Math.max(0, 1 - (i - 300) / 60)); // off at a gallop, then to a stop
    dog.animate(1 / 60, { ...calm, speed });
    joints.forEach((b, k) => { const h = was[k]; h.push(b.rotation.z); if (h.length > 3) h.shift(); if (h.length === 3) worst = Math.max(worst, Math.abs(h[2] - 2 * h[1] + h[0])); });
  }
  assert.ok(worst < 0.5, `an elbow or knee changed speed by ${worst.toFixed(2)} radians in one frame`);
});
