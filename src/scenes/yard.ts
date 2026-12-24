// Where Zoë plays (KEV-562): a clearing in a Pacific Northwest forest. Meadow grass that moves in the wind, oxeye daisies,
// Douglas firs, sword ferns, mossy boulders, a fallen log, and a snowy volcano beyond the ridges.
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

/** The light of the place: a misty morning on the light theme, dusk on the dark one, so the title reads on either sky. */
export const SKIES = {
  morning: { high: '#8badc1', low: '#c9d8da', mist: '#cfd8d3', cloud: '#ffffff', snow: '#f7f8f6', rock: '#64808f', fir: '#3d5650', ground: '#ffffff' },
  dusk: { high: '#17232f', low: '#5f6f7b', mist: '#4a5c64', cloud: '#a58f92', snow: '#c9c3cb', rock: '#48596a', fir: '#14231f', ground: '#a9b3b8' },
};
export type Sky = (typeof SKIES)['dusk'];

export function buildLawn({ mobile, still, back, look }: { mobile: boolean; still: boolean; back: number; look: Sky }): Lawn {
  const LOG = { x: mobile ? 1.2 : 2.6, z: back - 0.35 };
  const group = new THREE.Group(), rnd = chance(7), trash: { dispose(): void }[] = [], keep = <T extends { dispose(): void }>(x: T) => (trash.push(x), x);
  const place = new THREE.Matrix4(), turn = new THREE.Quaternion(), tilt = new THREE.Euler(), size = new THREE.Vector3(), at = new THREE.Vector3(), colour = new THREE.Color();

  // ---- ground
  const soil = keep(patches(rnd, ['#3f5636', '#4d673c', '#33482d', '#65713f', '#57523a']));
  soil.repeat.set(26, 26);
  const ground = new THREE.Mesh(keep(new THREE.CircleGeometry(80, 96).rotateX(-Math.PI / 2)), keep(new THREE.MeshStandardMaterial({ map: soil, color: look.ground, roughness: 1 })));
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
  const wind = { value: 0 }, grass = keep(new THREE.MeshStandardMaterial({ color: look.ground, roughness: 1, side: THREE.DoubleSide }));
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

  // ---- the view: sky, a snowy volcano, and ridges of firs going off into the mist, painted once on a curved wall far behind
  const line = back - 0.9, add = <T extends THREE.Object3D>(o: T) => { o.frustumCulled = false; group.add(o); return o; };
  const matte = (o: THREE.MeshStandardMaterialParameters = {}) => keep(new THREE.MeshStandardMaterial({ roughness: 0.95, ...o }));
  const many = (geo: THREE.BufferGeometry, mat: THREE.Material, count: number) => { const m = add(new THREE.InstancedMesh(geo, mat, count)); trash.push(m); return m; };
  const paintOn = (w: number, h: number, draw: (g: CanvasRenderingContext2D) => void) => {
    const c = document.createElement('canvas');
    c.width = w; c.height = h;
    draw(c.getContext('2d')!);
    const t = keep(new THREE.CanvasTexture(c));
    t.colorSpace = THREE.SRGBColorSpace;
    t.anisotropy = 8;
    return t;
  };
  const mix = (a: string, b: string, k: number) => `#${new THREE.Color(a).lerp(new THREE.Color(b), k).getHexString()}`;
  const ARC = 2.7, FAR = 52, TALL = 62, DOWN = 8, PW = mobile ? 2560 : 4096, PH = Math.round((PW * TALL) / (ARC * FAR)), per = PH / TALL; // pixels per unit
  const view = paintOn(PW, PH, (g) => {
    const Y = (up: number) => PH - (up + DOWN) * per, sky = g.createLinearGradient(0, Y(mobile ? 30 : 17), 0, Y(3));
    sky.addColorStop(0, look.high); sky.addColorStop(0.7, look.low); sky.addColorStop(1, look.mist);
    g.fillStyle = sky;
    g.fillRect(0, 0, PW, PH);
    const rough = (x: number, s: number) => Math.sin(x * 1.3 + s) * 0.5 + Math.sin(x * 2.9 + s * 2.1) * 0.27 + Math.sin(x * 6.7 + s * 3.7) * 0.13 + Math.sin(x * 15.1 + s) * 0.06;
    // Long flat clouds
    for (let i = 0; i < 46; i++) {
      const x = rnd() * PW, y = Y(8 + 24 * rnd()), w = per * (7 + 14 * rnd());
      g.save(); g.translate(x, y); g.scale(1, 0.09 + 0.05 * rnd());
      const f = g.createRadialGradient(0, 0, 0, 0, 0, w);
      f.addColorStop(0, `${look.cloud}40`); f.addColorStop(1, `${look.cloud}00`);
      g.fillStyle = f; g.fillRect(-w, -w, 2 * w, 2 * w); g.restore();
    }
    // The mountain: a broad dome of snow, with ribs of rock showing through lower down
    const mx = PW * (0.5 + (mobile ? 0.03 : 0.098)), base = 1.5, high = mobile ? 12 : 8.6, half = per * (mobile ? 15 : 19);
    const slope = (u: number) => high * Math.pow(Math.max(0, 1 - Math.pow(Math.sqrt(u * u + 0.006), 0.95)), 1.25) * (1 + 0.05 * rough(u * 9, 2)) - 0.25 * Math.exp(-((u * 22) ** 2));
    g.beginPath(); g.moveTo(mx - half, Y(base));
    for (let i = 0; i <= 400; i++) { const u = i / 200 - 1; g.lineTo(mx + u * half, Y(base + slope(u))); }
    g.closePath();
    g.save(); g.clip();
    const snow = g.createLinearGradient(0, Y(base + high), 0, Y(base + 1));
    snow.addColorStop(0, look.snow); snow.addColorStop(1, look.low);
    g.fillStyle = snow; g.fillRect(mx - half, 0, 2 * half, PH);
    for (let i = 0; i < 620; i++) {
      // Ribs run down and outward from the summit.
      const u = (rnd() * 2 - 1) * 0.95, top = slope(u), s = top * (0.25 + 0.7 * rnd()), long = 0.5 + 1.8 * rnd(), out = u * 2.2 + 0.3 * (rnd() - 0.5);
      g.strokeStyle = look.rock; g.globalAlpha = 0.1 + 0.3 * rnd() * (1 - s / high); g.lineWidth = per * (0.02 + 0.06 * rnd()); g.lineCap = 'round';
      g.beginPath(); g.moveTo(mx + u * half, Y(base + s)); g.lineTo(mx + u * half + out * long * per, Y(base + s - long)); g.stroke();
    }
    g.globalAlpha = 0.2; g.fillStyle = look.rock; // the side away from the sun, along a crooked ridge
    g.beginPath(); g.moveTo(mx - half, Y(base)); g.lineTo(mx - half, Y(base + high)); g.lineTo(mx, Y(base + high));
    for (let i = 1; i <= 24; i++) g.lineTo(mx + per * (0.5 * rough(i * 0.8, 5) - i * 0.05), Y(base + high * (1 - i / 24)));
    g.closePath(); g.fill();
    g.restore(); g.globalAlpha = 1;
    // Ridges, each nearer one darker, with mist lying in the valleys between
    for (let r = 0; r < 4; r++) {
      const tone = mix(look.mist, look.fir, 0.2 + 0.15 * r), foot = 3.6 - r * 0.75, swell = 0.95 - 0.12 * r, tree = 0.3 + 0.27 * r;
      const ridge = (x: number) => foot + swell * rough((x / PW) * (9 + 3 * r), r * 4.3 + 1);
      g.fillStyle = tone;
      g.beginPath(); g.moveTo(0, PH);
      for (let x = 0; x <= PW; x += 6) g.lineTo(x, Y(ridge(x)));
      g.lineTo(PW, PH); g.closePath(); g.fill();
      for (let x = 0; x < PW; x += per * tree * (0.16 + 0.2 * rnd())) {
        const h = tree * per * (0.6 + 0.8 * rnd()), w = h * 0.17, y = Y(ridge(x)) + h * 0.15;
        g.beginPath(); g.moveTo(x, y - h);
        for (let k = 1; k <= 6; k++) { g.lineTo(x + w * (k / 6) * (0.8 + 0.4 * rnd()), y - h + (h * k) / 6); g.lineTo(x + w * (k / 6) * 0.5, y - h + (h * k) / 6 - h * 0.03); }
        for (let k = 6; k >= 1; k--) { g.lineTo(x - w * (k / 6) * 0.5, y - h + (h * k) / 6 - h * 0.03); g.lineTo(x - w * (k / 6) * (0.8 + 0.4 * rnd()), y - h + (h * k) / 6); }
        g.closePath(); g.fill();
      }
      const haze = g.createLinearGradient(0, Y(foot + 1), 0, Y(r < 3 ? foot - 2.6 : 0.4));
      haze.addColorStop(0, `${look.mist}00`); haze.addColorStop(1, `${look.mist}${r < 3 ? 'd8' : 'ff'}`);
      g.fillStyle = haze; g.fillRect(0, Y(foot + 1), PW, PH);
    }
  });
  const wall = add(new THREE.Mesh(keep(new THREE.CylinderGeometry(FAR, FAR, TALL, 72, 1, true, Math.PI - ARC / 2, ARC).translate(0, TALL / 2 - DOWN, 0)), keep(new THREE.MeshBasicMaterial({ map: view, side: THREE.BackSide, fog: false, toneMapped: false, depthWrite: false }))));
  view.wrapS = THREE.RepeatWrapping;
  view.repeat.x = -1; // seen from inside
  view.offset.x = 1;
  wall.renderOrder = -1;

  // Under the trees the meadow gives way to a dark floor of needles.
  const floorEdge = paintOn(4, 128, (g) => { const f = g.createLinearGradient(0, 0, 0, 128); f.addColorStop(0, '#fff'); f.addColorStop(0.9, '#fff'); f.addColorStop(1, '#000'); g.fillStyle = f; g.fillRect(0, 0, 4, 128); });
  const needles = add(new THREE.Mesh(keep(new THREE.PlaneGeometry(110, 36).rotateX(-Math.PI / 2)), matte({ color: 0x2b3022, alphaMap: floorEdge, transparent: true, depthWrite: false })));
  needles.position.set(0, 0.006, line + 1.4 - 18);

  // ---- firs: a tapering trunk, and tiers of drooping boughs thick with needles
  const barkMap = paintOn(256, 512, (g) => {
    g.fillStyle = '#5a4a3f'; g.fillRect(0, 0, 256, 512);
    for (let i = 0; i < 620; i++) {
      const x = rnd() * 256, y = rnd() * 512, h = 30 + 90 * rnd();
      g.strokeStyle = ['#2a221d', '#392e27', '#776657', '#67574a'][i % 4]; g.globalAlpha = 0.55; g.lineWidth = 1.5 + 4 * rnd();
      const a = 8 * (rnd() - 0.5), b = 5 * (rnd() - 0.5);
      for (const dy of [-512, 0, 512]) { g.beginPath(); g.moveTo(x, y + dy); g.quadraticCurveTo(x + a, y + dy + h / 2, x + b, y + dy + h); g.stroke(); }
    }
  });
  barkMap.wrapS = barkMap.wrapT = THREE.RepeatWrapping;
  barkMap.repeat.set(2, 5);
  const boughMap = paintOn(512, 256, (g) => {
    // A stem with side sprays, each fringed with needles and with air between them. Lighter at the tips: this year's growth.
    g.lineCap = 'round';
    const fringe = (x0: number, y0: number, x1: number, y1: number, l: number, k: number) => {
      const long = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / long, uy = (y1 - y0) / long;
      g.strokeStyle = '#6a5a48'; g.lineWidth = 2; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke();
      for (let d = 0; d < long; d += 2.6) {
        const t = d / long, n = l * (1 - 0.55 * t) * (0.8 + 0.4 * rnd());
        g.strokeStyle = mix('#4f6a55', '#c6d8ae', Math.min(1, 0.65 * t * t + 0.35 * k) * (0.6 + 0.4 * rnd())); g.lineWidth = 1.7;
        for (const s of [-1, 1]) { g.beginPath(); g.moveTo(x0 + ux * d, y0 + uy * d); g.lineTo(x0 + ux * (d + n * 0.7) - uy * s * n * 0.7, y0 + uy * (d + n * 0.7) + ux * s * n * 0.7); g.stroke(); }
      }
    };
    fringe(0, 128, 500, 128, 12, 0.5);
    for (let i = 0; i < 13; i++) {
      const x = 22 + i * 34, k = x / 512, long = (118 * Math.pow(1 - k, 0.75) + 14);
      for (const side of [-1, 1]) {
        const l = long * (0.75 + 0.4 * rnd()), x1 = x + l * 0.8, y1 = 128 + side * l * 0.88;
        fringe(x, 128, x1, y1, 11, k);
        for (const t of [0.35, 0.62]) if (l > 45) { const bx = x + (x1 - x) * t, by = 128 + (y1 - 128) * t, m = l * 0.36 * (1 - t * 0.4); fringe(bx, by, bx + m, by + side * m * 0.12, 8, k + 0.2); }
      }
    }
  });
  const bough = keep(new THREE.PlaneGeometry(1, 0.5, 5, 2).rotateX(-Math.PI / 2).translate(0.5, 0, 0)), bp = bough.attributes.position, bn = bough.attributes.normal;
  for (let i = 0; i < bp.count; i++) {
    const x = bp.getX(i), z = bp.getZ(i);
    bp.setY(i, 0.1 * x - 0.36 * x * x - 0.5 * Math.abs(z) * (0.4 + x)); // sags, then its sides hang
    bn.setXYZ(i, 0.55, 0.8, z * 0.7);
  }
  const trunk = keep(new THREE.CylinderGeometry(0.1, 1, 1, 12, 8, true).translate(0, 0.5, 0)), tp = trunk.attributes.position;
  for (let i = 0; i < tp.count; i++) {
    const y = tp.getY(i), flare = 1 + 0.6 * Math.exp(-y * 40) * (1 + 0.35 * Math.sin(Math.atan2(tp.getZ(i), tp.getX(i)) * 5)); // roots spread at the foot
    tp.setX(i, tp.getX(i) * flare); tp.setZ(i, tp.getZ(i) * flare);
  }
  trunk.computeVertexNormals();
  // Tall ones frame the clearing on both sides; between them it opens toward the mountain, with only young firs in the way.
  const open = mobile ? 2.1 : 5, vista = mobile ? 0.2 : 3.1, trees: { x: number; z: number; h: number; from: number }[] = [];
  for (const side of [-1, 1]) {
    for (let i = 0; i < (mobile ? 3 : 5); i++) trees.push({ x: side * (open + 0.5 + i * 2.3 + rnd()) + vista, z: line - 0.9 - 2.2 * rnd() - (i % 2) * 1.6, h: 10 + 5 * rnd(), from: 0.2 + 0.12 * rnd() });
    for (let i = 0; i < (mobile ? 3 : 6); i++) trees.push({ x: side * (open * 0.95 + i * 2.6 + 1.6 * rnd()) + vista * 1.5, z: line - 7 - 4 * rnd(), h: 8 + 5 * rnd(), from: 0.08 });
    for (let i = 0; i < (mobile ? 3 : 5); i++) trees.push({ x: side * (open * 0.8 + i * 1.9 + rnd()) + vista, z: line - 0.3 - 0.8 * rnd(), h: 1.3 + 1.9 * rnd(), from: 0.03 });
  }
  for (let i = 0; i < (mobile ? 7 : 13); i++) trees.push({ x: (i / (mobile ? 6 : 12) - 0.5) * (mobile ? 13 : 26) + rnd(), z: line - 14 - 6 * rnd(), h: 1.8 + 1.5 * rnd(), from: 0.04 });
  const PER = mobile ? 170 : 300, trunks = many(trunk, matte({ map: barkMap }), trees.length);
  const boughs = many(bough, matte({ map: boughMap, alphaTest: 0.3, side: THREE.DoubleSide, roughness: 0.85 }), PER * trees.length);
  trees.forEach(({ x, z, h, from }, f) => {
    const r = 0.025 * h, shade = 0.85 + 0.3 * rnd();
    trunks.setMatrixAt(f, place.compose(at.set(x, 0, z), turn.setFromEuler(tilt.set(0, rnd() * 6, 0.02 * (rnd() - 0.5), 'XYZ')), size.set(r, h, r)));
    for (let i = 0; i < PER; i++) {
      const k = Math.pow(i / PER, 0.85), up = from + (1 - from) * k, reach = (h > 7 ? 0.135 * h : 0.25 * h) * (Math.pow(1 - k, 0.75) + 0.08) * (0.6 + 0.6 * rnd());
      turn.setFromEuler(tilt.set(0.25 * (rnd() - 0.5), i * 2.4 + 0.6 * rnd(), 0.5 * k - 0.16 + 0.16 * rnd(), 'YXZ'));
      boughs.setMatrixAt(f * PER + i, place.compose(at.set(x, up * h, z), turn, size.set(reach, reach * 0.8, reach * 1.05)));
      boughs.setColorAt(f * PER + i, colour.setHSL(0.33 + 0.05 * rnd(), 0.24, (0.13 + 0.09 * rnd() + 0.07 * k) * shade));
    }
  });

  // ---- mist between the trees, drifting
  const puff = paintOn(256, 64, (g) => {
    g.clearRect(0, 0, 256, 64);
    for (let i = 0; i < 26; i++) {
      const x = 40 + 176 * rnd(), w = 18 + 22 * rnd();
      g.save(); g.translate(x, 34 + 8 * (rnd() - 0.5)); g.scale(1, 0.5);
      const f = g.createRadialGradient(0, 0, 0, 0, 0, w); f.addColorStop(0, '#ffffff30'); f.addColorStop(1, '#ffffff00');
      g.fillStyle = f; g.fillRect(-w, -w, 2 * w, 2 * w); g.restore();
    }
  });
  const drifts = [[-7, line - 3.4, 17, 0], [8, line - 5.5, 20, 2], [-2, line - 11, 30, 4]].map(([x, z, w, phase]) => {
    const m = add(new THREE.Mesh(keep(new THREE.PlaneGeometry(w, w * 0.2)), keep(new THREE.MeshBasicMaterial({ map: puff, color: look.mist, transparent: true, opacity: 0.85, depthWrite: false, fog: false, toneMapped: false }))));
    m.position.set(x, w * 0.055, z);
    return { m, x, phase };
  });

  // ---- sword ferns: arching fronds from one crown
  const frond: number[] = [];
  for (let f = 0; f < 17; f++) {
    const a = f * 2.4 + rnd() * 0.3, long = 0.75 + 0.3 * rnd(), rise = 0.5 + 0.35 * rnd(), ca = Math.cos(a), sa = Math.sin(a);
    const spine = (t: number) => [long * t, rise * 1.9 * t * (1 - 0.72 * t)];
    for (let i = 1; i < 20; i++) {
      const t = i / 20, [d, y] = spine(t), [d2, y2] = spine(t + 0.047), w = 0.12 * Math.sin(Math.PI * Math.min(1, t * 0.86 + 0.1)) ** 0.8;
      for (const side of [-1, 1]) {
        const p = [[d, y, 0], [d2, y2, 0], [d + 0.04, y - 0.02, side * w]];
        for (const k of side > 0 ? [0, 2, 1] : [0, 1, 2]) frond.push(p[k][0] * ca - p[k][2] * sa, p[k][1], p[k][0] * sa + p[k][2] * ca);
      }
    }
  }
  const fernGeo = keep(new THREE.BufferGeometry());
  fernGeo.setAttribute('position', new THREE.Float32BufferAttribute(frond, 3));
  fernGeo.computeVertexNormals();
  const FERNS = mobile ? 30 : 64, ferns = many(fernGeo, matte({ side: THREE.DoubleSide, roughness: 0.8 }), FERNS), onLog = 3;
  for (let i = 0; i < FERNS; i++) {
    const x = (rnd() - 0.5) * (mobile ? 14 : 27);
    if (i < onLog) at.set(LOG.x - 1.3 + i * 1.15, 0.46, LOG.z - 0.05); // seedlings take root on fallen logs
    else at.set(x, 0, line + 0.7 - 2.6 * rnd() * (0.4 + rnd()));
    ferns.setMatrixAt(i, place.compose(at, turn.setFromEuler(tilt.set(0, rnd() * 6, 0, 'XYZ')), size.setScalar(i < onLog ? 0.3 + 0.12 * rnd() : 0.55 + 0.5 * rnd())));
    ferns.setColorAt(i, colour.setHSL(0.25 + 0.05 * rnd(), 0.34, 0.13 + 0.08 * rnd()));
  }

  // ---- granite boulders and a fallen log, with moss in patches where the rain lands
  const grain = paintOn(256, 256, (g) => {
    g.fillStyle = '#d8d8d8'; g.fillRect(0, 0, 256, 256);
    for (let i = 0; i < 9000; i++) { const v = Math.round(120 + 135 * rnd()); g.fillStyle = `rgba(${v},${v},${v},.5)`; g.fillRect(rnd() * 256, rnd() * 256, 1 + 2.5 * rnd(), 1 + 2.5 * rnd()); }
  });
  grain.wrapS = grain.wrapT = THREE.RepeatWrapping;
  grain.repeat.set(4, 3);
  const lumps = (x: number, y: number, z: number) => Math.sin(x * 5.1 + z * 3) * Math.cos(y * 4.3 + x * 2) + 0.5 * Math.sin(z * 9 + y * 7) * Math.cos(x * 8) + 0.22 * Math.sin(x * 23 + y * 17) * Math.cos(z * 21);
  const mossy = (geo: THREE.BufferGeometry, bare: (i: number) => string, much: number) => {
    const p = geo.attributes.position, nrm = geo.attributes.normal, c = new Float32Array(p.count * 3), green = new THREE.Color();
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i), wet = THREE.MathUtils.smoothstep(nrm.getY(i) + 0.45 * lumps(x * 1.6, y, z * 1.6), 1 - much, 1.25 - much);
      colour.set(bare(i));
      colour.lerp(green.setHSL(0.225 + 0.03 * rnd(), 0.36, 0.17 + 0.07 * rnd()), wet).toArray(c, i * 3);
    }
    geo.setAttribute('color', new THREE.BufferAttribute(c, 3));
    return keep(geo);
  };
  const rock = new THREE.SphereGeometry(1, 90, 60), rp = rock.attributes.position;
  for (let i = 0; i < rp.count; i++) {
    at.fromBufferAttribute(rp, i);
    const k = 1 + 0.1 * lumps(at.x, at.y, at.z) - 0.16 * Math.max(0, at.x * 0.5 + at.y * 0.6 + at.z * 0.6 - 0.62); // one face split off flat
    rp.setXYZ(i, at.x * k, at.y * k, at.z * k);
  }
  rock.computeVertexNormals();
  mossy(rock, () => mix('#5d605c', '#7b7d77', rnd()), 0.62);
  const stoneMat = matte({ vertexColors: true, map: grain });
  for (const [x, z, w, h] of mobile ? [[-2.9, line + 0.5, 0.7, 0.5], [3.3, line + 0.2, 0.55, 0.42]] : [[-5, line + 0.5, 0.95, 0.68], [-6.2, line + 0.8, 0.45, 0.3], [6.9, line + 0.3, 1.1, 0.8]]) {
    const m = add(new THREE.Mesh(rock, stoneMat));
    m.position.set(x, h * 0.35, z);
    m.rotation.y = x * 2;
    m.scale.set(w, h, w * 0.8);
  }
  const fallen = new THREE.CylinderGeometry(0.2, 0.3, 4.8, 30, 90), fp = fallen.attributes.position, ends = new Set<number>();
  for (let i = 0; i < fp.count; i++) {
    const x = fp.getX(i), y = fp.getY(i), z = fp.getZ(i);
    if (Math.abs(fallen.attributes.normal.getY(i)) > 0.9) ends.add(i);
    const k = 1 + 0.05 * lumps(x * 3, y, z * 3), ragged = Math.abs(y) > 2.39 ? 0.12 * Math.sin(Math.atan2(z, x) * 7) * Math.hypot(x, z) * 4 : 0;
    fp.setXYZ(i, x * k + 0.07 * Math.sin(y * 1.1), y + ragged, z * k); // a slight bend, and broken ends
  }
  fallen.rotateZ(Math.PI / 2);
  fallen.computeVertexNormals();
  mossy(fallen, (i) => (ends.has(i) ? '#8f7357' : '#a59483'), 0.5);
  const logBark = keep(barkMap.clone());
  logBark.repeat.set(3, 3);
  const log = add(new THREE.Mesh(fallen, matte({ vertexColors: true, map: logBark })));
  log.position.set(LOG.x, 0.24, LOG.z);
  log.rotation.set(0, 0.14, -0.02);

  return { group, step(dt) {
    if (still) return;
    wind.value += dt;
    for (const { m, x, phase } of drifts) m.position.x = x + 1.6 * Math.sin(wind.value * 0.07 + phase);
  }, dispose() { for (const t of trash) t.dispose(); } };
}
