// Makes the Zoë the site loads (KEV-562) from the full build of blender/models/zoe_rig.py, about a tenth of its size.
//   node scripts/slim-zoe.mjs [folder with the full build] [folder to write to]     (blender/master, public/models)
// Skin that shows (face, paws, lower legs) keeps every triangle and its picture. Skin under hair takes the hair's
// colours, never the picture, so it needs neither its fine triangles nor its part of the picture.
import { readFile, writeFile } from 'node:fs/promises';
import { gzipSync } from 'node:zlib';
import { MeshoptEncoder as E } from 'meshoptimizer/encoder';
import { MeshoptSimplifier as M } from 'meshoptimizer/simplifier';
import sharp from 'sharp';

const [from = 'blender/master', to = 'public/models'] = process.argv.slice(2);
const HIDDEN = 16000; // triangles left under the hair
const FARTHEST = 0.005; // how far that may move her hidden skin, as a part of her size
await Promise.all([E.ready, M.ready]);

// ---- read
const raw = await readFile(`${from}/zoe-rigged.glb`), head = raw.readUInt32LE(12);
const doc = JSON.parse(raw.subarray(20, 20 + head)), bin = raw.subarray(28 + head);
const KIND = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }, WIDTH = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const viewBytes = (i) => { const v = doc.bufferViews[i], o = v.byteOffset ?? 0; return Uint8Array.from(bin.subarray(o, o + v.byteLength)); };
const read = (i) => { const a = doc.accessors[i]; return new KIND[a.componentType](viewBytes(a.bufferView).buffer, a.byteOffset ?? 0, a.count * WIDTH[a.type]); };

// ---- write
const views = [], accessors = [], blobs = [];
let size = 0, unpacked = 0;
const put = (bytes) => { const at = size, pad = -bytes.length & 3; blobs.push(bytes, new Uint8Array(pad)); size += bytes.length + pad; return { buffer: 0, byteOffset: at, byteLength: bytes.length }; };
const bytes = (a) => new Uint8Array(a.buffer, a.byteOffset, a.byteLength);
function add(data, count, stride, accessor, { mode = 'ATTRIBUTES', filter } = {}) {
  const packed = put(E.encodeGltfBuffer(bytes(data), count, stride, mode)), v = { buffer: 1, byteOffset: unpacked, byteLength: count * stride, extensions: { EXT_meshopt_compression: { ...packed, byteStride: stride, count, mode, ...(filter && { filter }) } } };
  if (mode === 'ATTRIBUTES') v.byteStride = stride;
  unpacked += (count * stride + 3) & ~3;
  return accessors.push({ bufferView: views.push(v) - 1, count, ...accessor }) - 1;
}
const TYPE = [, 'SCALAR', 'VEC2', 'VEC3', 'VEC4'];
/** Plain numbers, rounded to `bits` binary digits. */
function floats(a, w, { bits = 16, ends } = {}) {
  const n = a.length / w, more = {};
  if (ends) { more.min = Array(w).fill(Infinity); more.max = Array(w).fill(-Infinity); a.forEach((x, i) => { more.min[i % w] = Math.min(more.min[i % w], x); more.max[i % w] = Math.max(more.max[i % w], x); }); }
  return add(E.encodeFilterExp(a, n, w * 4, bits, 'SharedVector'), n, w * 4, { componentType: 5126, type: TYPE[w], ...more }, { filter: 'EXPONENTIAL' });
}
function directions(a) {
  const n = a.length / 3, four = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) four.set(a.subarray(i * 3, i * 3 + 3), i * 4);
  return add(E.encodeFilterOct(four, n, 8, 11), n, 8, { componentType: 5122, normalized: true, type: 'VEC3' }, { filter: 'OCTAHEDRAL' });
}
const shorts = (a, w) => { // 0 to 1; the bytes must come in fours
  if (a.some((x) => x < 0 || x > 1)) throw new Error('outside 0 to 1');
  return add(Uint16Array.from(a, (x) => Math.round(x * 65535)), a.length / w, w * 2, { componentType: 5123, normalized: true, type: TYPE[w] });
};
const small = (a, normalized) => add(a, a.length / 4, 4, { componentType: 5121, type: 'VEC4', ...(normalized && { normalized }) });
const triangles = (f, points) => { const a = points < 65536 ? Uint16Array.from(f) : f; return add(a, a.length, a.BYTES_PER_ELEMENT, { componentType: points < 65536 ? 5123 : 5125, type: 'SCALAR' }, { mode: 'TRIANGLES' }); };
/** Drops unused points and puts the rest in the order the graphics chip likes; `parts` are [numbers, how many per point]. */
function tidy(f, parts) {
  const [order, count] = E.reorderMesh(f, true, true); // f now holds the new numbers
  return [f, count, parts.map(([a, w]) => { const out = new a.constructor(count * w); order.forEach((to, i) => { if (to !== 0xffffffff) out.set(a.subarray(i * w, i * w + w), to * w); }); return out; })];
}

// ---- her skin
const skin = doc.meshes[0].primitives[0], at = skin.attributes;
const [P, N, UV, J, W, C] = ['POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0', '_PAINT'].map((k) => read(at[k])), F = read(skin.indices), n = P.length / 3;
// Under the hair, points that were only split for the picture become one again.
const hidden = (i) => C[i * 4 + 3] === 255, first = new Map(), spot = new Map(), one = new Uint32Array(n), lock = new Uint8Array(n);
for (let i = 0; i < n; i++) {
  const place = `${P[i * 3]},${P[i * 3 + 1]},${P[i * 3 + 2]}`, held = `${J.subarray(i * 4, i * 4 + 4)}|${W.subarray(i * 4, i * 4 + 4)}`, key = hidden(i) ? `${place}|${held}` : i;
  if (!first.has(key)) first.set(key, i);
  one[i] = first.get(key);
  if (!spot.has(place)) spot.set(place, { held, points: [] });
  const s = spot.get(place);
  s.points.push(i);
  s.cut ||= s.held !== held; // her lips: same place, different joints
}
for (const s of spot.values()) if (s.cut) for (const i of s.points) lock[i] = 1;
const seen = [], under = [];
for (let i = 0; i < F.length; i += 3) { const t = F.subarray(i, i + 3); if (t.every(hidden)) under.push(...t.map((x) => one[x])); else seen.push(...t); }
// A place on the edge of the skin that shows stays, whichever of its points is used there.
const edge = new Set(seen.map((i) => `${P[i * 3]},${P[i * 3 + 1]},${P[i * 3 + 2]}`));
for (const [place, s] of spot) if (edge.has(place)) for (const i of s.points) lock[i] = 1;
// What else must survive besides the shape: which way it faces, its colour, and how it moves (the average place of its joints).
const joint = new Map(), walk = (i, p) => { const d = doc.nodes[i], q = p.map((x, k) => x + (d.translation?.[k] ?? 0)); joint.set(i, q); d.children?.forEach((c) => walk(c, q)); };
walk(0, [0, 0, 0]);
const extra = new Float32Array(n * 9);
for (let i = 0; i < n; i++) {
  for (let k = 0; k < 3; k++) { extra[i * 9 + k] = N[i * 3 + k]; extra[i * 9 + 3 + k] = C[i * 4 + k] / 255; }
  for (let b = 0; b < 4; b++) for (let k = 0; k < 3; k++) extra[i * 9 + 6 + k] += (W[i * 4 + b] / 255) * joint.get(doc.skins[0].joints[J[i * 4 + b]])[k];
}
const [thin, error] = M.simplifyWithAttributes(Uint32Array.from(under), P, 3, extra, 9, [0.3, 0.3, 0.3, 0.6, 0.6, 0.6, 1.5, 1.5, 1.5], lock, HIDDEN * 3, FARTHEST, ['Permissive']);
console.log('skin:', F.length / 3, 'triangles;', seen.length / 3, 'show and stay;', under.length / 3, 'under hair ->', thin.length / 3, '; error', error.toFixed(4));
if (thin.length > HIDDEN * 3.1) throw new Error('her hidden skin did not get thin enough');
{
  const all = new Uint32Array(seen.length + thin.length);
  all.set(seen); all.set(thin, seen.length);
  const [f, count, [p, q, uv, j, w, c]] = tidy(all, [[P, 3], [N, 3], [UV, 2], [J, 4], [W, 4], [C, 4]]);
  skin.attributes = { POSITION: floats(p, 3, { ends: true }), NORMAL: directions(q), TEXCOORD_0: shorts(uv, 2), JOINTS_0: small(j), WEIGHTS_0: small(w, true), _PAINT: small(c, true) };
  skin.indices = triangles(f, count);
}
// ---- her lids and mouth: every triangle stays
const named = (x) => doc.meshes.find((m) => m.name === x).primitives[0], lids = named('lids'), mouth = named('mouth');
{
  const src = [lids.attributes, ...lids.targets], keys = src.flatMap((o, k) => Object.keys(o).map((name) => [k, name, WIDTH[doc.accessors[o[name]].type]]));
  const [f, count, parts] = tidy(Uint32Array.from(read(lids.indices)), keys.map(([k, name, w]) => [read(src[k][name]), w]));
  keys.forEach(([k, name, w], i) => { src[k][name] = floats(parts[i], w, { ends: name === 'POSITION' }); });
  lids.indices = triangles(f, count);
}
{
  const a = mouth.attributes, [f, count, [p, q, c, j, w]] = tidy(Uint32Array.from(read(mouth.indices)), [[read(a.POSITION), 3], [read(a.NORMAL), 3], [read(a.COLOR_0), 4], [read(a.JOINTS_0), 4], [read(a.WEIGHTS_0), 4]]);
  mouth.attributes = { POSITION: floats(p, 3, { ends: true }), NORMAL: directions(q), COLOR_0: shorts(c, 4), JOINTS_0: small(j), WEIGHTS_0: small(w, true) };
  mouth.indices = triangles(f, count);
}
{
  const a = doc.accessors[doc.skins[0].inverseBindMatrices];
  doc.skins[0].inverseBindMatrices = accessors.push({ ...a, byteOffset: 0, bufferView: views.push(put(viewBytes(a.bufferView))) - 1 }) - 1;
}
// ---- her picture: where hair covers it, only a blur is left, which costs almost nothing
const coat = sharp(viewBytes(doc.images[0].bufferView)), { width: S } = await coat.metadata(), shows = new Uint8Array(S * S);
for (let i = 0; i < seen.length; i += 3) {
  const [a, b, c] = [0, 1, 2].map((k) => [UV[seen[i + k] * 2] * S, UV[seen[i + k] * 2 + 1] * S]);
  const xs = [a[0], b[0], c[0]], ys = [a[1], b[1], c[1]], R = 8; // the whole box round the triangle, and 8 pixels more for the smaller copies
  if (Math.max(...xs) - Math.min(...xs) > S / 4 || Math.max(...ys) - Math.min(...ys) > S / 4) throw new Error('a triangle runs right across the picture');
  for (let y = Math.max(0, Math.floor(Math.min(...ys)) - R); y <= Math.min(S - 1, Math.max(...ys) + R); y++) shows.fill(1, y * S + Math.max(0, Math.floor(Math.min(...xs)) - R), y * S + Math.min(S, Math.ceil(Math.max(...xs)) + R));
}
const sharpPx = await coat.clone().removeAlpha().raw().toBuffer(), px = await sharp(await coat.clone().removeAlpha().resize(S / 32, S / 32).png().toBuffer()).resize(S, S, { kernel: 'cubic' }).removeAlpha().raw().toBuffer();
let kept = 0;
for (let i = 0; i < S * S; i++) if (shows[i]) { kept++; sharpPx.copy(px, i * 3, i * 3, i * 3 + 3); }
const label = doc.asset.extras?.xmp; // Meshy's note that AI made her: its terms say it must stay in
if (!label?.includes('AIGenerated')) throw new Error('the AI label is missing from the full build');
const pictures = [
  await sharp(px, { raw: { width: S, height: S, channels: 3 } }).webp({ quality: 92, smartSubsample: true, effort: 6 }).withXmp(label).toBuffer(),
  await sharp(viewBytes(doc.images[1].bufferView)).webp({ quality: 92, alphaQuality: 100, smartSubsample: true, exact: true, effort: 6 }).withXmp(label).toBuffer(), // exact: the open lids use the colours where it is see-through
];
console.log('picture:', S, 'wide,', Math.round((100 * kept) / S / S) + '% of it shows;', pictures.map((p) => p.length).join(' + '), 'bytes');
doc.images = pictures.map((p) => ({ bufferView: views.push(put(p)) - 1, mimeType: 'image/webp' }));
doc.textures = doc.textures.map(({ source, ...t }) => ({ ...t, extensions: { EXT_texture_webp: { source } } }));

// ---- put together
const used = ['EXT_meshopt_compression', 'KHR_mesh_quantization', 'EXT_texture_webp'];
Object.assign(doc, { accessors, bufferViews: views, buffers: [{ byteLength: size }, { byteLength: unpacked, extensions: { EXT_meshopt_compression: { fallback: true } } }], extensionsUsed: used, extensionsRequired: used });
let json = Buffer.from(JSON.stringify(doc));
json = Buffer.concat([json, Buffer.alloc(-json.length & 3, ' ')]);
const word = (...v) => Buffer.from(Uint32Array.from(v).buffer), glb = Buffer.concat([word(0x46546c67, 2, 28 + json.length + size, json.length, 0x4e4f534a), json, word(size, 0x004e4942), ...blobs]);
const hair = gzipSync(await readFile(`${from}/zoe-coat.bin`), { level: 9 }); // zoe-model.ts unpacks it
await Promise.all([writeFile(`${to}/zoe-rigged.glb`, glb), writeFile(`${to}/zoe-coat.bin`, hair)]);
console.log('DONE', raw.length, '->', glb.length, 'bytes; coat', hair.length);
