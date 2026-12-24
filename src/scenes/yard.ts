// Where Zoë plays (KEV-562): a clearing in a Pacific Northwest forest. Meadow grass that moves in the wind, oxeye daisies,
// Douglas firs in the mist, sword ferns, mossy boulders, and a fallen log. The mist is the page's own background colour.
// Everything is made here in code: nothing to download. She plays on flat ground at y = 0.
import * as THREE from 'three';

export interface Lawn { group: THREE.Group; step(dt: number): void; dispose(): void }

function chance(seed: number) { return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646; }

/** Soft patches of lighter and darker ground, so the lawn isn't one flat green. Repeats without a seam. */
function patches(rnd: () => number, colours: string[], size = 512) {
  const c = document.createElement('canvas'), g = c.getContext('2d')!;
  c.width = c.height = size;
  g.fillStyle = colours[0];
  g.fillRect(0, 0, size, size);
  for (let i = 0; i < 900; i++) {
    const x = rnd() * size, y = rnd() * size, r = size * (i < 60 ? 0.12 : 0.02) * (0.5 + rnd());
    for (const dx of [-size, 0, size]) for (const dy of [-size, 0, size]) {
      if (x + dx + r < 0 || x + dx - r > size || y + dy + r < 0 || y + dy - r > size) continue;
      const f = g.createRadialGradient(x + dx, y + dy, 0, x + dx, y + dy, r), col = colours[1 + (i % (colours.length - 1))];
      f.addColorStop(0, `${col}55`); f.addColorStop(1, `${col}00`);
      g.fillStyle = f;
      g.fillRect(x + dx - r, y + dy - r, 2 * r, 2 * r);
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}

export function buildLawn({ mobile, still, back }: { mobile: boolean; still: boolean; back: number }): Lawn {
  const group = new THREE.Group(), rnd = chance(7), trash: { dispose(): void }[] = [], keep = <T extends { dispose(): void }>(x: T) => (trash.push(x), x);
  const place = new THREE.Matrix4(), turn = new THREE.Quaternion(), tilt = new THREE.Euler(), size = new THREE.Vector3(), at = new THREE.Vector3(), colour = new THREE.Color();

  // ---- ground
  const soil = keep(patches(rnd, ['#3f5636', '#4d673c', '#33482d', '#65713f', '#57523a']));
  soil.repeat.set(26, 26);
  const ground = new THREE.Mesh(keep(new THREE.CircleGeometry(80, 96).rotateX(-Math.PI / 2)), keep(new THREE.MeshStandardMaterial({ map: soil, roughness: 1 })));
  ground.receiveShadow = true;
  group.add(ground);

  // ---- grass: tufts of seven blades, short enough that her paws and the toys still show
  const pos: number[] = [], up: number[] = [], tip: number[] = [];
  for (let i = 0; i < 7; i++) {
    const a = rnd() * 6.283, r = 0.045 * Math.sqrt(rnd()), h = 0.035 + 0.03 * rnd(), w = 0.0042, lean = 0.028 * rnd(), b = rnd() * 6.283;
    const x = Math.cos(a) * r, z = Math.sin(a) * r, dx = Math.cos(b) * w, dz = Math.sin(b) * w;
    pos.push(x - dx, 0, z - dz, x + dx, 0, z + dz, x + Math.cos(a) * lean, h, z + Math.sin(a) * lean);
    up.push(0, 1, 0, 0, 1, 0, 0, 1, 0);
    tip.push(0, 0, 1);
  }
  const tuft = keep(new THREE.BufferGeometry());
  tuft.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  tuft.setAttribute('normal', new THREE.Float32BufferAttribute(up, 3)); // lit like the ground it grows from
  tuft.setAttribute('tip', new THREE.Float32BufferAttribute(tip, 1));
  const wind = { value: 0 }, grass = keep(new THREE.MeshStandardMaterial({ roughness: 1, side: THREE.DoubleSide }));
  grass.onBeforeCompile = (s) => {
    s.uniforms.wind = wind;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float tip;\nuniform float wind;\nvarying float vTip;')
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vTip = tip;
        vec2 root = instanceMatrix[3].xz;
        transformed.xz += tip * 0.012 * vec2(sin(wind * 1.7 + root.x * 1.3 + root.y * 0.8) + 0.5 * sin(wind * 3.9 + root.x * 5.0), cos(wind * 1.3 + root.y * 1.1));`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vTip;')
      .replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb *= mix(0.6, 1.02, vTip);')
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;'); // both sides of a blade alike
  };
  const near = 4.4, wide = mobile ? 7 : 12, far = mobile ? 13 : 34, spread = (z: number) => wide + ((far - wide) * (near - z)) / (near - back), N = mobile ? 9000 : 24000, lawn = new THREE.InstancedMesh(tuft, grass, N);
  for (let i = 0; i < N; i++) {
    // Thicker close by, where blades can be told apart.
    const z = near - (near - back) * Math.pow(rnd(), 1.35), x = (rnd() - 0.5) * spread(z);
    turn.setFromEuler(tilt.set(0, rnd() * 6.283, 0));
    lawn.setMatrixAt(i, place.compose(at.set(x, 0, z), turn, size.setScalar((0.8 + 0.6 * rnd()) * (1 + 0.085 * (near - z)) * (rnd() < 0.08 ? 1.5 : 1))));
    lawn.setColorAt(i, colour.setHSL(0.215 + 0.08 * rnd(), 0.29 + 0.12 * rnd(), 0.17 + 0.085 * rnd()));
  }
  lawn.frustumCulled = false;
  lawn.receiveShadow = true;
  group.add(lawn);
  trash.push(lawn);

  // ---- daisies, in loose groups
  const petals = keep(new THREE.CircleGeometry(0.018, 9).rotateX(-Math.PI / 2)), heart = keep(new THREE.SphereGeometry(0.0065, 8, 5));
  const D = mobile ? 40 : 90, white = new THREE.InstancedMesh(petals, keep(new THREE.MeshStandardMaterial({ color: 0xf4f1e6, roughness: 0.9 })), D), yolk = new THREE.InstancedMesh(heart, keep(new THREE.MeshStandardMaterial({ color: 0xe0a92c, roughness: 0.9 })), D);
  let cx = 0, cz = 0;
  for (let i = 0; i < D; i++) {
    if (i % 7 === 0) { cx = (rnd() - 0.5) * wide * 0.9; cz = 1.6 - rnd() * (1.6 - back) * 0.9; }
    at.set(cx + (rnd() - 0.5) * 1.1, 0.05 + 0.015 * rnd(), cz + (rnd() - 0.5) * 0.9);
    turn.setFromEuler(tilt.set((rnd() - 0.3) * 0.7, rnd() * 6, (rnd() - 0.5) * 0.6));
    white.setMatrixAt(i, place.compose(at, turn, size.setScalar(0.8 + 0.5 * rnd())));
    at.y += 0.003;
    yolk.setMatrixAt(i, place.compose(at, turn, size));
  }
  for (const m of [white, yolk]) { m.frustumCulled = false; m.receiveShadow = true; group.add(m); trash.push(m); }

  // ---- the forest's edge
  const line = back - 0.9, add = <T extends THREE.Object3D>(o: T) => { o.frustumCulled = false; group.add(o); return o; };
  const matte = (o: THREE.MeshStandardMaterialParameters = {}) => keep(new THREE.MeshStandardMaterial({ roughness: 0.95, ...o }));
  const many = (geo: THREE.BufferGeometry, mat: THREE.Material, count: number) => { const m = add(new THREE.InstancedMesh(geo, mat, count)); trash.push(m); return m; };
  const shape = (points: number[]) => { const g = keep(new THREE.BufferGeometry()); g.setAttribute('position', new THREE.Float32BufferAttribute(points, 3)); g.computeVertexNormals(); return g; };

  // Old Douglas firs: only their trunks are in view, with deep furrows in the bark and moss low down.
  const bark = document.createElement('canvas'), pen = bark.getContext('2d')!;
  bark.width = 256; bark.height = 512;
  pen.fillStyle = '#5b4a3d'; pen.fillRect(0, 0, 256, 512);
  for (let i = 0; i < 520; i++) {
    const x = rnd() * 256, y = rnd() * 512, h = 30 + 90 * rnd();
    pen.strokeStyle = ['#2c231d', '#3a2e26', '#7a6655', '#6c5a4b'][i % 4];
    pen.globalAlpha = 0.55; pen.lineWidth = 1.5 + 4 * rnd();
    for (const dy of [-512, 0, 512]) { pen.beginPath(); pen.moveTo(x, y + dy); pen.quadraticCurveTo(x + 8 * (rnd() - 0.5), y + dy + h / 2, x + 5 * (rnd() - 0.5), y + dy + h); pen.stroke(); }
  }
  const furrows = keep(new THREE.CanvasTexture(bark));
  furrows.colorSpace = THREE.SRGBColorSpace;
  furrows.wrapS = furrows.wrapT = THREE.RepeatWrapping;
  furrows.repeat.set(3, 3);
  const trunk = keep(new THREE.CylinderGeometry(0.82, 1, 1, 18, 6, true).translate(0, 0.5, 0)), tp = trunk.attributes.position, tc = new Float32Array(tp.count * 3);
  for (let i = 0; i < tp.count; i++) {
    const y = tp.getY(i), a = Math.atan2(tp.getZ(i), tp.getX(i)), flare = 1 + 0.45 * Math.exp(-y * 14) * (1 + 0.35 * Math.sin(a * 5)); // roots spread at the foot
    tp.setX(i, tp.getX(i) * flare); tp.setZ(i, tp.getZ(i) * flare);
    colour.set('#ffffff').lerp(new THREE.Color('#7f9a4c'), Math.exp(-y * 6) * 0.75).toArray(tc, i * 3);
  }
  trunk.setAttribute('color', new THREE.BufferAttribute(tc, 3));
  trunk.computeVertexNormals();
  const TREES = 26, trunks = many(trunk, matte({ map: furrows, vertexColors: true }), TREES);
  for (let i = 0; i < TREES; i++) {
    const row = i % 3, x = (Math.floor(i / 3) - 4) * 3.7 + row * 1.25 + (rnd() - 0.5) * 1.2, r = 0.22 + 0.24 * rnd();
    trunks.setMatrixAt(i, place.compose(at.set(x, 0, line - 1 - row * 2.1 - rnd()), turn.setFromEuler(tilt.set(0.02 * (rnd() - 0.5), rnd() * 6, 0.05 * (rnd() - 0.5))), size.set(r, 9, r)));
  }

  // Young firs under them: tiers of drooping boughs, each a stem with needles down both sides.
  const spray: number[] = [];
  for (let i = 0; i < 11; i++) {
    const t = i / 11, w = 0.17 * (1 - t) ** 0.7 + 0.015, y = -0.28 * t * t, y2 = y - 0.05;
    for (const side of [-1, 1]) {
      const p = [[t, y, 0], [t + 0.1, y - 0.01, 0], [t + 0.17, y2, side * w]];
      for (const k of side > 0 ? [0, 2, 1] : [0, 1, 2]) spray.push(p[k][0], p[k][1], p[k][2]);
    }
  }
  const bough = shape(spray), PER = mobile ? 90 : 150, SPOTS = [[-8.6, 0.3, 2.9], [-6.1, 0.1, 2.1], [-3.4, -0.7, 2.6], [-1.2, -0.3, 1.5], [1.9, -0.8, 2.7], [4.1, 0, 1.9], [6.3, 0.2, 3], [8.9, 0.2, 2.4]], firs = many(bough, matte({ side: THREE.DoubleSide }), PER * SPOTS.length);
  SPOTS.forEach(([x, z, h], f) => {
    for (let i = 0; i < PER; i++) {
      const up = Math.pow(i / PER, 0.8), reach = (1 - up) * h * 0.34 + 0.07;
      turn.setFromEuler(tilt.set(0, i * 2.4 + rnd() * 0.5, 0.25 * up - 0.12 + 0.12 * rnd(), 'YXZ'));
      firs.setMatrixAt(f * PER + i, place.compose(at.set(x, 0.12 + up * h, line + z), turn, size.set(reach * (0.85 + 0.3 * rnd()), 0.6, 0.25 + reach * 0.75)));
      firs.setColorAt(f * PER + i, colour.setHSL(0.36 + 0.05 * rnd(), 0.3, 0.1 + 0.07 * rnd() + 0.05 * up));
    }
  });

  // Sword ferns: arching fronds from one crown.
  const frond: number[] = [];
  for (let f = 0; f < 15; f++) {
    const a = f * 2.4 + rnd() * 0.3, long = 0.75 + 0.3 * rnd(), rise = 0.5 + 0.35 * rnd(), ca = Math.cos(a), sa = Math.sin(a);
    const spine = (t: number) => [long * t, rise * 1.9 * t * (1 - 0.72 * t)];
    for (let i = 1; i < 13; i++) {
      const t = i / 13, [d, y] = spine(t), [d2, y2] = spine(t + 0.075), w = 0.12 * Math.sin(Math.PI * Math.min(1, t * 0.86 + 0.1)) ** 0.8;
      for (const side of [-1, 1]) {
        const p = [[d, y, 0], [d2, y2, 0], [d + 0.045, y - 0.015, side * w]];
        for (const k of side > 0 ? [0, 2, 1] : [0, 1, 2]) frond.push(p[k][0] * ca - p[k][2] * sa, p[k][1], p[k][0] * sa + p[k][2] * ca);
      }
    }
  }
  const FERNS = mobile ? 26 : 44, ferns = many(shape(frond), matte({ side: THREE.DoubleSide, roughness: 0.75 }), FERNS);
  for (let i = 0; i < FERNS; i++) {
    // Most along the trees, a few framing the clearing where she never runs.
    const flank = i % 6 === 0, x = flank ? (i % 12 ? -1 : 1) * (6.8 + 1.6 * rnd()) : (rnd() - 0.5) * 21, z = flank ? -5 - 4 * rnd() : line + 0.75 - 1.3 * rnd();
    ferns.setMatrixAt(i, place.compose(at.set(x, 0, z), turn.setFromEuler(tilt.set(0, rnd() * 6, 0)), size.setScalar(0.6 + 0.5 * rnd())));
    ferns.setColorAt(i, colour.setHSL(0.27 + 0.04 * rnd(), 0.42, 0.17 + 0.08 * rnd()));
  }

  // Granite boulders and a fallen log, green with moss wherever the rain lands.
  const mossy = (geo: THREE.BufferGeometry, stone: string, rough: number) => {
    const p = geo.attributes.position, c = new Float32Array(p.count * 3), n = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
      n.fromBufferAttribute(p, i);
      n.multiplyScalar(1 + rough * (Math.sin(n.x * 5.1 + n.z * 3) * Math.cos(n.y * 4.3 + n.x * 2) + 0.4 * Math.sin(n.z * 11 + n.y * 9)));
      p.setXYZ(i, n.x, n.y, n.z);
    }
    geo.computeVertexNormals();
    for (let i = 0; i < p.count; i++) {
      const wet = THREE.MathUtils.smoothstep(geo.attributes.normal.getY(i) + 0.3 * Math.sin(p.getX(i) * 9) * Math.cos(p.getZ(i) * 8), 0.15, 0.6);
      colour.set(stone).offsetHSL(0, 0, 0.05 * (rnd() - 0.5)).lerp(new THREE.Color('#5f7a33').offsetHSL(0, 0, 0.05 * (rnd() - 0.5)), wet).toArray(c, i * 3);
    }
    geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
    return keep(geo);
  };
  const coat = matte({ vertexColors: true }), stone = mossy(new THREE.SphereGeometry(1, 40, 28), '#74756f', 0.09);
  for (const [x, z, w, h] of [[-4.7, line + 0.75, 0.75, 0.55], [-5.6, line + 1, 0.4, 0.3], [7.1, line + 0.9, 0.95, 0.7], [-7.6, -6.2, 0.6, 0.42], [7.7, -7.2, 0.45, 0.3]]) {
    const m = add(new THREE.Mesh(stone, coat));
    m.position.set(x, h * 0.3, z);
    m.rotation.y = x * 2;
    m.scale.set(w, h, w * 0.8);
  }
  const fallen = mossy(new THREE.CylinderGeometry(0.3, 0.36, 4.6, 26, 60).rotateZ(Math.PI / 2), '#5a4638', 0.035), log = add(new THREE.Mesh(fallen, coat));
  log.position.set(2.7, 0.26, line + 0.95);
  log.rotation.y = 0.12;

  return { group, step(dt) { if (!still) wind.value += dt; }, dispose() { for (const t of trash) t.dispose(); } };
}
