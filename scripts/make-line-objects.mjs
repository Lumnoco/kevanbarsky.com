// Makes public/models/home-lines.bin: small, line-only copies of the Projects models for the home page
// grid (KEV-566). The grid draws only outlines, so each copy keeps shape, surface direction, and one
// light-or-dark tone per spot. It drops materials, pictures, and every triangle that can't be seen from the
// object's own angle, however far the cursor's dent tips it; then it evens out what is too fine to see.
//   node scripts/make-line-objects.mjs            (after changing line-objects.ts or a model in it)
// File: uint32 header length, JSON header (padded to 4), then each object's vertices and triangles, meshopt-compressed.
import { readFile, writeFile } from 'node:fs/promises';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { LINE_OBJECTS } from '../src/scenes/line-objects.ts';

const ERROR = 0.002; // how far a surface may move, as a share of the object's size
const LEAN = 33; // degrees the dent can tip an object, with a little to spare (DIP.tilt in hero-grid.ts is 29)
const VIEW = 800; // pixels across when checking what can be seen; the page never draws one larger than about 350
const root = new URL('../', import.meta.url);
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);

/** The model without its pictures, which Node can't open and lines don't need. */
function withoutImages(file) {
  const length = file.readUInt32LE(12), json = JSON.parse(file.subarray(20, 20 + length).toString());
  delete json.images; delete json.textures;
  for (const m of json.materials ?? []) {
    for (const o of [m, m.pbrMetallicRoughness ?? {}, ...Object.values(m.extensions ?? {})]) for (const k of Object.keys(o)) if (k.endsWith('Texture')) delete o[k];
  }
  let text = Buffer.from(JSON.stringify(json));
  text = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, 32)]);
  const out = Buffer.concat([file.subarray(0, 20), text, file.subarray(20 + length)]);
  out.writeUInt32LE(out.length, 8);
  out.writeUInt32LE(text.length, 12);
  return out.buffer.slice(out.byteOffset, out.byteOffset + out.length);
}

/** Rounded edges draw no line, because the surface turns too slowly. So on every separate piece that is mostly
 *  flat faces, each vertex takes the direction of the face it's nearest to, which puts a crisp corner mid-curve. */
function crispen(P, index, nor) {
  const ids = new Map(), parent = [], spot = [];
  const find = (a) => { while (parent[a] !== a) a = parent[a] = parent[parent[a]]; return a; };
  for (let i = 0; i < P.length / 3; i++) {
    const key = [0, 1, 2].map((a) => Math.round(P[i * 3 + a] * 20000)).join();
    if (!ids.has(key)) { ids.set(key, parent.length); parent.push(parent.length); }
    spot.push(ids.get(key));
  }
  for (let i = 0; i < index.length; i += 3) { const a = find(spot[index[i]]); parent[find(spot[index[i + 1]])] = a; parent[find(spot[index[i + 2]])] = a; }
  const pieces = new Map(), at = (i) => new THREE.Vector3().fromArray(P, index[i] * 3);
  for (let i = 0; i < index.length; i += 3) {
    const a = at(i), n = at(i + 1).sub(a).cross(at(i + 2).sub(a)), area = n.length();
    if (!area) continue;
    n.divideScalar(area);
    if (n.dot(new THREE.Vector3().fromArray(nor, index[i] * 3)) < 0) n.negate();
    const id = find(spot[index[i]]), piece = pieces.get(id) ?? pieces.set(id, { area: 0, faces: new Map() }).get(id);
    const key = n.toArray().map((x) => Math.round(x * 25)).join(), face = piece.faces.get(key) ?? piece.faces.set(key, { area: 0, n }).get(key);
    face.area += area; piece.area += area;
  }
  for (const piece of pieces.values()) {
    piece.flat = [];
    for (const f of [...piece.faces.values()].sort((a, b) => b.area - a.area)) {
      if (f.area < piece.area * 0.02) break;
      if (piece.flat.every((g) => g.n.dot(f.n) < 0.94)) piece.flat.push(f);
    }
    if (piece.flat.reduce((sum, f) => sum + f.area, 0) < piece.area * 0.55) piece.flat = [];
  }
  const n = new THREE.Vector3();
  for (let i = 0; i < spot.length; i++) {
    const flat = pieces.get(find(spot[i]))?.flat;
    if (!flat?.length) continue;
    n.fromArray(nor, i * 3);
    const best = flat.reduce((a, b) => (b.n.dot(n) > a.n.dot(n) ? b : a));
    if (best.n.dot(n) > 0.6) best.n.toArray(nor, i * 3);
  }
}

/** Zoë's portrait on the monitor as flat patches the grid can outline: background, dark fur, light fur.
 *  Left of the divider in the same 20 x 22 blocks as the model, right of it finely. */
async function portrait(add) {
  const read = (w, h) => sharp(new URL('blender/maps/monitor-zoe.webp', root).pathname).removeAlpha().resize(w, h, { fit: 'fill' }).blur(w > 100 ? 1.6 : 0.3).raw().toBuffer();
  const patch = ([r, g, b]) => (b - r > 45 ? 0 : 0.299 * r + 0.587 * g + 0.114 * b < 88 ? 1 : 2);
  add(0, 0, 1, 1, 0); // background behind everything
  for (const [w, h, from, to] of [[40, 22, 0, 20], [192, 108, 96, 192]]) {
    const px = await read(w, h), at = (x, y) => patch(px.subarray((y * w + x) * 3));
    // Strips as long as one kind of fur lasts, a hair taller than a row so no gap shows between rows.
    for (let y = 0; y < h; y++) for (let x = from, x1; x < to; x = x1) {
      const kind = at(x, y);
      for (x1 = x + 1; x1 < to && at(x1, y) === kind; x1++);
      if (kind) add(x / w, y / h, x1 / w, Math.min(1, (y + 1.05) / h), kind);
    }
  }
}

/** The triangles that show at least one pixel from any angle the page can reach. */
function seenOnly(pos, index, yaw, pitch) {
  const DEG = Math.PI / 180, keep = new Uint8Array(index.length / 3), count = pos.length / 3;
  const pose = new THREE.Matrix4().makeRotationX(pitch * DEG).multiply(new THREE.Matrix4().makeRotationY(-yaw * DEG));
  const views = [new THREE.Matrix4()];
  for (const lean of [LEAN / 2, LEAN]) for (let i = 0; i < 8; i++) {
    views.push(new THREE.Matrix4().makeRotationAxis(new THREE.Vector3(Math.cos((i * Math.PI) / 4), Math.sin((i * Math.PI) / 4), 0), lean * DEG));
  }
  const p = new Float32Array(count * 3), depth = new Float32Array(VIEW * VIEW), owner = new Int32Array(VIEW * VIEW);
  for (const view of views) {
    const e = view.multiply(pose).elements;
    for (let i = 0; i < count * 3; i += 3) {
      const [x, y, z] = [pos[i], pos[i + 1], pos[i + 2]];
      p[i] = ((e[0] * x + e[4] * y + e[8] * z + 1) * VIEW) / 2;
      p[i + 1] = ((e[1] * x + e[5] * y + e[9] * z + 1) * VIEW) / 2;
      p[i + 2] = e[2] * x + e[6] * y + e[10] * z;
    }
    depth.fill(-Infinity); owner.fill(-1);
    for (let t = 0; t < index.length; t += 3) {
      const a = index[t] * 3, b = index[t + 1] * 3, c = index[t + 2] * 3;
      const ax = p[a], ay = p[a + 1], bx = p[b], by = p[b + 1], cx = p[c], cy = p[c + 1];
      const area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay);
      if (!area) continue;
      const x1 = Math.min(VIEW - 1, Math.floor(Math.max(ax, bx, cx))), y1 = Math.min(VIEW - 1, Math.floor(Math.max(ay, by, cy)));
      for (let y = Math.max(0, Math.floor(Math.min(ay, by, cy))); y <= y1; y++) for (let x = Math.max(0, Math.floor(Math.min(ax, bx, cx))); x <= x1; x++) {
        const px = x + 0.5, py = y + 0.5;
        const v = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / area, w = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / area;
        if (v < 0 || w < 0 || v + w > 1) continue;
        const z = p[a + 2] + v * (p[b + 2] - p[a + 2]) + w * (p[c + 2] - p[a + 2]);
        if (z > depth[y * VIEW + x]) { depth[y * VIEW + x] = z; owner[y * VIEW + x] = t / 3; }
      }
    }
    for (const t of owner) if (t >= 0) keep[t] = 1;
  }
  return index.filter((_, i) => keep[(i / 3) | 0]);
}

async function bake({ file, only, yaw, pitch, hidden = [], drop = [], tones = {}, contrast = [], crisp = false, size = 1, error = ERROR }) {
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const { scene } = await loader.parseAsync(withoutImages(await readFile(new URL(`public/models/objects/${file}.glb`, root))), '');
  for (const name of hidden) {
    const o = scene.getObjectByName(name);
    if (!o) throw new Error(`${file} has no part called ${name}`);
    o.visible = false;
  }
  let whole = scene;
  if (only) { // one part of a model, standing straight instead of as it's mounted there
    whole = scene.getObjectByName(only);
    if (!whole) throw new Error(`${file} has no part called ${only}`);
    whole.removeFromParent();
    whole.quaternion.identity();
  }
  whole.updateMatrixWorld(true);
  const pos = [], nor = [], tone = [], index = [];
  const screens = [], drawn = new Set(); // `drawn`: vertices of the portrait, which smoothing would melt
  const v = new THREE.Vector3(), n = new THREE.Vector3(), nm = new THREE.Matrix3();
  whole.traverseVisible((m) => {
    if (!m.isMesh || drop.includes(m.material.name)) return;
    if (file === 'monitor' && m.material.name === 'screen') { screens.push(m); return; }
    const g = m.geometry, P = g.attributes.position, N = g.attributes.normal, C = g.attributes.color, base = pos.length / 3;
    nm.getNormalMatrix(m.matrixWorld);
    for (let i = 0; i < P.count; i++) {
      n.fromBufferAttribute(N, i).applyMatrix3(nm).normalize();
      v.fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld);
      if (file === 'monitor' && ['sbar', 'swhite'].includes(m.material.name)) v.addScaledVector(n, 0.003); // divider and labels stay in front of the portrait
      pos.push(v.x, v.y, v.z); nor.push(n.x, n.y, n.z);
      const c = m.material.color, k = (a, b) => c[a] * (C ? C[b](i) : 1);
      tone.push(tones[m.material.name] ?? 0.3 + 0.62 * Math.sqrt(Math.min(1, 0.2126 * k('r', 'getX') + 0.7152 * k('g', 'getY') + 0.0722 * k('b', 'getZ'))));
      if (contrast.includes(m.material.name)) tone.push(tone.pop() > 0.5 ? 0.92 : 0.33);
    }
    for (let i = 0; i < (g.index ? g.index.count : P.count); i++) index.push(base + (g.index ? g.index.getX(i) : i));
  });

  for (const m of screens) {
    // One flat rectangle: its corners by where they fall in the picture (0 0 is the top left).
    const { position: P, uv, normal } = m.geometry.attributes, corner = {};
    const mid = (get) => { const all = Array.from({ length: P.count }, (_, i) => uv[get](i)); return (Math.min(...all) + Math.max(...all)) / 2; };
    const mu = mid('getX'), mv = mid('getY');
    for (let i = 0; i < P.count; i++) corner[`${+(uv.getX(i) > mu)}${+(uv.getY(i) > mv)}`] = new THREE.Vector3().fromBufferAttribute(P, i).applyMatrix4(m.matrixWorld);
    n.fromBufferAttribute(normal, 0).applyMatrix3(nm.getNormalMatrix(m.matrixWorld)).normalize();
    const right = corner['10'].clone().sub(corner['00']), down = corner['01'].clone().sub(corner['00']);
    const lift = right.length() * 0.0008; // each kind a hair in front of the last
    await portrait((x0, y0, x1, y1, kind) => {
      const base = pos.length / 3;
      for (const [x, y] of [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]) {
        v.copy(corner['00']).addScaledVector(right, x).addScaledVector(down, y).addScaledVector(n, kind * lift);
        pos.push(v.x, v.y, v.z); nor.push(n.x, n.y, n.z); tone.push([0.32, 0.58, 0.9][kind]);
        drawn.add(pos.length / 3 - 1);
      }
      index.push(base, base + 1, base + 2, base, base + 2, base + 3);
    });
  }

  // Centered, with a bounding radius of 1, as the grid expects.
  const box = new THREE.Box3().setFromArray(pos), mid = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length() / 2 / size;
  if (crisp) crispen(pos.map((x) => x / r), index, nor);
  // 12 bytes a vertex: position (3 x int16, 1 spare), direction (3 x int8), tone (uint8). Then identical ones are merged.
  const seen = new Map(), verts = [], map = [];
  for (let i = 0; i < pos.length / 3; i++) {
    const q = [0, 1, 2].map((a) => Math.round(((pos[i * 3 + a] - mid.getComponent(a)) / r) * 2047) * 16).concat(
      [0, 1, 2].map((a) => Math.round(nor[i * 3 + a] * 31) * 4), Math.round(tone[i] * 255));
    const key = q.join();
    if (!seen.has(key)) { seen.set(key, verts.length); verts.push(q); }
    map.push(seen.get(key));
  }
  const flat = new Set([...drawn].map((i) => map[i])), tris = [];
  for (let i = 0; i < index.length; i += 3) {
    const [a, b, c] = [map[index[i]], map[index[i + 1]], map[index[i + 2]]];
    if (a !== b && b !== c && c !== a) tris.push(a, b, c);
  }
  const P = new Float32Array(verts.flatMap((q) => [q[0] / 32767, q[1] / 32767, q[2] / 32767]));
  const visible = seenOnly(P, tris, yaw, pitch);
  const A = new Float32Array(verts.flatMap((q) => [q[3] / 127, q[4] / 127, q[5] / 127, q[6] / 255]));
  const isFlat = (_, i) => flat.has(visible[i - (i % 3)]);
  const [even] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(visible.filter((v, i) => !isFlat(v, i))), P, 3, A, 4, [0.03, 0.03, 0.03, 1], null, 0, error, ['Prune', 'Permissive']);
  const small = new Uint32Array([...even, ...visible.filter(isFlat)]);
  const [remap, count] = MeshoptEncoder.reorderMesh(small, true, true);
  const bytes = new DataView(new ArrayBuffer(count * 12));
  verts.forEach((q, i) => {
    const o = remap[i] * 12;
    if (remap[i] === 0xffffffff) return;
    for (let a = 0; a < 3; a++) { bytes.setInt16(o + a * 2, q[a], true); bytes.setInt8(o + 8 + a, q[3 + a]); }
    bytes.setUint8(o + 11, q[6]);
  });
  return {
    before: index.length / 3, seen: visible.length / 3, count, indices: small.length,
    vertices: MeshoptEncoder.encodeGltfBuffer(new Uint8Array(bytes.buffer), count, 12, 'ATTRIBUTES'),
    triangles: MeshoptEncoder.encodeGltfBuffer(new Uint8Array(small.buffer, small.byteOffset, small.byteLength), small.length, 4, 'TRIANGLES'),
  };
}

const header = [], chunks = [];
for (const def of LINE_OBJECTS) {
  const b = await bake(def);
  header.push({ file: def.only ?? def.file, count: b.count, indices: b.indices, bytes: [b.vertices.length, b.triangles.length] });
  chunks.push(b.vertices, b.triangles);
  console.log((def.only ?? def.file).padEnd(18), `${b.before} -> ${b.seen} seen -> ${b.indices / 3} triangles, ${b.vertices.length + b.triangles.length} bytes`);
}
let head = Buffer.from(JSON.stringify(header));
head = Buffer.concat([head, Buffer.alloc((4 - (head.length % 4)) % 4, 32)]);
const length = Buffer.alloc(4);
length.writeUInt32LE(head.length);
const out = Buffer.concat([length, head, ...chunks]);
await writeFile(new URL('public/models/home-lines.bin', root), out);
console.log('total', out.length, 'bytes');
