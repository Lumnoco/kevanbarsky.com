// Zoë, realistic (KEV-562). public/models/zoe.bin (built by blender/models/zoe.py) holds her skin, her joints and
// about 11,000 fur roots: where each tuft grows, which way it lies, how long it is and what colour. The tufts
// themselves are made here, so the download stays small and slower devices can grow a thinner coat (`coat`).
// The joints carry the names zoe-rig.ts uses. `only: 'head'` gives her head alone, for the monitor (KEV-559).
import * as THREE from 'three';

type Field = [offset: number, type: 'u1' | 'u2' | 'i1', size: number];
type V3 = [number, number, number];
interface Head {
  lo: V3; hi: V3; verts: number; tris: number; strands: number;
  bones: [name: string, parent: string | null, at: V3][];
  eyes: [at: V3, gaze: V3][]; eyeR: number; nose: V3;
  parts: Record<string, Field>;
}
export interface ZoeModel {
  root: THREE.Group;
  bones: Record<string, THREE.Bone>;
  materials: THREE.Material[];
  triangles: number;
  dispose(): void;
}
/** Which part a skin point or tuft belongs to; matches zoe.py. */
const BODY = 0;
const FUR_LENGTH = 0.16, FUR_WIDTH = 0.03; // the ranges zoe.py packs lengths and widths into
const TUFTS = 4; // different tufts drawn side by side in the picture

/** A repeatable random number source, so she looks the same on every visit. */
function random(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** The picture on every tuft: fine hairs side by side, drawn together toward the tip. Root at the bottom. */
function tuftPicture() {
  const W = 128, H = 256, c = document.createElement('canvas'), rnd = random(7);
  c.width = W * TUFTS;
  c.height = H;
  const g = c.getContext('2d')!;
  g.lineCap = 'round';
  for (let k = 0; k < TUFTS; k++) {
    for (let i = 0; i < 46; i++) {
      const u = (i * 0.618034) % 1, x0 = W * (0.1 + 0.8 * u), top = H * (0.03 + 0.5 * rnd() ** 1.6 + 0.35 * Math.abs(u - 0.5));
      const x1 = W * (0.5 + (u - 0.5) * (0.3 + 0.35 * rnd()) + 0.08 * (rnd() - 0.5)), shade = Math.round(120 + 135 * rnd());
      const at = (t: number) => { const s = 1 - t; return [k * W + s * s * x0 + 2 * s * t * (x0 + (x1 - x0) * 0.25) + t * t * x1, H + (top - H) * t]; };
      g.strokeStyle = `rgb(${shade},${shade},${shade})`;
      for (let s = 0; s < 14; s++) { // thinner toward the tip
        const a = at(s / 14), b = at((s + 1) / 14);
        g.lineWidth = 5 * (1 - (s / 14) ** 1.5) + 1;
        g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke();
      }
    }
  }
  // Give the empty gaps the hairs' colour, so distant tufts don't pick up dark edges.
  const img = g.getImageData(0, 0, c.width, H), d = img.data;
  for (let i = 0; i < d.length; i += 4) if (d[i + 3] < 8) d[i] = d[i + 1] = d[i + 2] = 200;
  const tex = new THREE.DataTexture(new Uint8Array(d.buffer.slice(0)), c.width, H, THREE.RGBAFormat);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.anisotropy = 4;
  tex.flipY = false;
  tex.needsUpdate = true;
  return tex;
}

/** Brown iris, wide pupil, dark rim, centred on the ball's +z. */
function eyePicture() {
  const S = 256, c = document.createElement('canvas'), g = c.getContext('2d')!, rnd = random(3), m = S / 2;
  c.width = c.height = S;
  g.fillStyle = '#2a1a14';
  g.fillRect(0, 0, S, S);
  const iris = g.createRadialGradient(m, m, 20, m, m, 106);
  iris.addColorStop(0, '#24110a'); iris.addColorStop(0.55, '#512a16'); iris.addColorStop(0.85, '#3d1e10'); iris.addColorStop(1, '#0d0706');
  g.fillStyle = iris;
  g.beginPath(); g.arc(m, m, 106, 0, 7); g.fill();
  for (let i = 0; i < 150; i++) {
    const a = rnd() * 7, r0 = 44 + 10 * rnd(), r1 = 66 + 26 * rnd();
    g.strokeStyle = `rgba(${rnd() > 0.5 ? '130,72,36' : '40,18,8'},0.3)`;
    g.lineWidth = 1.4;
    g.beginPath(); g.moveTo(m + r0 * Math.cos(a), m + r0 * Math.sin(a)); g.lineTo(m + r1 * Math.cos(a), m + r1 * Math.sin(a)); g.stroke();
  }
  g.fillStyle = '#070505';
  g.beginPath(); g.arc(m, m, 52, 0, 7); g.fill();
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return t;
}

/** Undoes zoe.py's two-number packing of a direction. */
function direction(out: THREE.Vector3, a: ArrayLike<number>, i: number) {
  const x = a[i * 2] / 127, y = a[i * 2 + 1] / 127, z = 1 - Math.abs(x) - Math.abs(y), t = Math.max(-z, 0);
  return out.set(x + (x >= 0 ? -t : t), y + (y >= 0 ? -t : t), z).normalize();
}

export async function loadZoe(url: string, { coat = 1, only }: { coat?: number; only?: 'head' } = {}): Promise<ZoeModel> {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  return buildZoe(await res.arrayBuffer(), { coat, only });
}

export function buildZoe(buf: ArrayBuffer, { coat = 1, only }: { coat?: number; only?: 'head' } = {}): ZoeModel {
  const size = new DataView(buf).getUint32(4, true), start = 8 + size;
  const h = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, size))) as Head;
  const part = (name: string, n: number) => {
    const [off, type, width] = h.parts[name], A = type === 'u2' ? Uint16Array : type === 'u1' ? Uint8Array : Int8Array;
    return new A(buf, start + off, n * width);
  };
  const span = h.hi.map((v, i) => (v - h.lo[i]) / 65535);
  const place = (out: THREE.Vector3, a: ArrayLike<number>, i: number) => out.set(h.lo[0] + a[i * 3] * span[0], h.lo[1] + a[i * 3 + 1] * span[1], h.lo[2] + a[i * 3 + 2] * span[2]);

  // ---- joints
  const at = new Map(h.bones.map(([n, , p]) => [n, p])), bones: Record<string, THREE.Bone> = {};
  for (const [name, parent, p] of h.bones) {
    const b = (bones[name] = new THREE.Bone()), q = parent ? at.get(parent)! : [0, 0, 0];
    b.name = name;
    b.position.set(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
    if (parent) bones[parent].add(b);
  }

  // ---- skin
  const c = new THREE.Color(), v = new THREE.Vector3(), nv = new THREE.Vector3();
  const pos = part('pos', h.verts), nrm = part('nrm', h.verts), col = part('col', h.verts), rough = part('rough', h.verts), tag = part('tag', h.verts);
  const joint = part('joint', h.verts), weight = part('weight', h.verts), index = part('index', h.tris) as Uint16Array;
  const P = new Float32Array(h.verts * 3), N = new Float32Array(h.verts * 3), C = new Float32Array(h.verts * 3);
  for (let i = 0; i < h.verts; i++) {
    place(v, pos, i).toArray(P, i * 3);
    direction(v, nrm, i).toArray(N, i * 3);
    c.setRGB(col[i * 3] / 255, col[i * 3 + 1] / 255, col[i * 3 + 2] / 255, THREE.SRGBColorSpace).toArray(C, i * 3);
  }
  const skin = new THREE.BufferGeometry();
  skin.setAttribute('position', new THREE.BufferAttribute(P, 3));
  skin.setAttribute('normal', new THREE.BufferAttribute(N, 3));
  skin.setAttribute('color', new THREE.BufferAttribute(C, 3));
  skin.setAttribute('sheen', new THREE.BufferAttribute(new Uint8Array(rough), 1, true));
  skin.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint8Array(joint), 4));
  skin.setAttribute('skinWeight', new THREE.BufferAttribute(new Uint8Array(weight), 4, true));
  skin.setIndex(new THREE.BufferAttribute(only ? index.filter((_, i) => tag[index[i - (i % 3)]] !== BODY) : new Uint16Array(index), 1));
  const skinMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 });
  skinMat.onBeforeCompile = (s) => { // nose and lips are wet, skin is not
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float sheen;\nvarying float vSheen;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSheen = sheen;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vSheen;').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * vSheen;');
  };

  // ---- fur: each tuft is a narrow strip of two pieces that lifts off the skin, then falls back toward it
  const fpos = part('fpos', h.strands), fdir = part('fdir', h.strands), flen = part('flen', h.strands), fwid = part('fwid', h.strands);
  const fcol = part('fcol', h.strands), fvert = part('fvert', h.strands), ftag = part('ftag', h.strands);
  const grown: number[] = [];
  for (let i = 0, n = Math.round(h.strands * Math.min(1, coat)); i < n; i++) if (!only || ftag[i] !== BODY) grown.push(i);
  const EACH = 3; // tufts per root, side by side: fuller without a bigger file
  const M = grown.length * EACH, wider = 1 / Math.sqrt(Math.min(1, coat)); // a thinner coat gets wider tufts
  const fp = new Float32Array(M * 18), fn = new Int8Array(M * 24), ft = new Int8Array(M * 24), fc = new Uint8Array(M * 24), fu = new Float32Array(M * 12), fi = new Uint8Array(M * 24), fw = new Uint8Array(M * 24);
  const idx = new Uint32Array(M * 12), rnd = random(11), d = new THREE.Vector3(), side = new THREE.Vector3(), o = new THREE.Vector3(), up = new THREE.Vector3();
  const T = [0, 0.5, 1], WIDE = [0.85, 1, 0.8], SHADE = [0.42, 0.92, 1.2], SHORT = [0.86, 1, 1.06]; // long hair is darker at the root
  for (let m = 0; m < M; m++) {
    const k = grown[Math.floor(m / EACH)];
    place(o, fpos, k);
    direction(d, fdir, k);
    const vert = fvert[k], full = (flen[k] / 65535) * FUR_LENGTH, len = full * (0.82 + 0.36 * rnd()), stray = m % EACH === 2 && rnd() < 0.16 && len > 0.02, half = (fwid[k] / 255) * FUR_WIDTH * (stray ? 0.16 : 0.42) * wider, tuft = Math.floor(rnd() * TUFTS), flip = rnd() > 0.5, fine = Math.min(1, Math.max(0, (len - 0.012) / 0.03)), pale = Math.min(fcol[k * 3], fcol[k * 3 + 2]) / 255, tone = stray ? 1.35 : 1 + (rnd() - 0.5) * (0.12 + 0.3 * fine) * (1 - 0.6 * pale);
    nv.fromArray(N, vert * 3);
    side.crossVectors(nv, d).normalize();
    o.addScaledVector(side, (rnd() - 0.5) * half * 2.6).addScaledVector(d, (rnd() - 0.5) * half * 2);
    d.addScaledVector(side, (rnd() - 0.5) * 0.36).addScaledVector(nv, stray ? 0.3 : 0).normalize(); // a few single hairs stand off the coat
    side.crossVectors(nv, d).normalize().applyAxisAngle(d, (rnd() - 0.5) * (len > 0.06 ? 2.4 : 1.1)); // long hair hangs every which way
    up.crossVectors(d, side);
    if (up.dot(nv) < 0) up.negate();
    c.setRGB(fcol[k * 3] / 255, fcol[k * 3 + 1] / 255, fcol[k * 3 + 2] / 255, THREE.SRGBColorSpace);
    for (let r = 0; r < 3; r++) for (let e = 0; e < 2; e++) {
      const j = m * 6 + r * 2 + e, s = e ? 1 : -1, t = T[r], shade = tone * (SHORT[r] + (SHADE[r] - SHORT[r]) * fine);
      fp[j * 3] = o.x + d.x * len * t - nv.x * len * 0.16 * t * t + side.x * half * s * WIDE[r];
      fp[j * 3 + 1] = o.y + d.y * len * t - nv.y * len * 0.16 * t * t + side.y * half * s * WIDE[r] - len * 0.07 * t * t;
      fp[j * 3 + 2] = o.z + d.z * len * t - nv.z * len * 0.16 * t * t + side.z * half * s * WIDE[r];
      v.copy(nv).multiplyScalar(1.1).addScaledVector(side, 0.45 * s).addScaledVector(up, 0.35).normalize(); // rounded like a lock, lit like the body under it
      fn[j * 4] = v.x * 127; fn[j * 4 + 1] = v.y * 127; fn[j * 4 + 2] = v.z * 127;
      fc[j * 4] = Math.min(255, Math.sqrt(c.r * shade) * 255); fc[j * 4 + 1] = Math.min(255, Math.sqrt(c.g * shade) * 255); fc[j * 4 + 2] = Math.min(255, Math.sqrt(c.b * shade) * 255);
      fu[j * 2] = (tuft + (e === (flip ? 1 : 0) ? 0.02 : 0.98)) / TUFTS;
      fu[j * 2 + 1] = 1 - t;
      ft[j * 4] = d.x * 127; ft[j * 4 + 1] = d.y * 127; ft[j * 4 + 2] = d.z * 127;
      for (let b = 0; b < 4; b++) { fi[j * 4 + b] = joint[vert * 4 + b]; fw[j * 4 + b] = weight[vert * 4 + b]; }
    }
    const a = m * 6;
    idx.set([a, a + 1, a + 2, a + 1, a + 3, a + 2, a + 2, a + 3, a + 4, a + 3, a + 5, a + 4], m * 12);
  }
  const fur = new THREE.BufferGeometry();
  fur.setAttribute('position', new THREE.BufferAttribute(fp, 3));
  fur.setAttribute('normal', new THREE.BufferAttribute(fn, 4, true));
  fur.setAttribute('strand', new THREE.BufferAttribute(ft, 4, true));
  fur.setAttribute('tint', new THREE.BufferAttribute(fc, 4, true));
  fur.setAttribute('uv', new THREE.BufferAttribute(fu, 2));
  fur.setAttribute('skinIndex', new THREE.BufferAttribute(fi, 4));
  fur.setAttribute('skinWeight', new THREE.BufferAttribute(fw, 4, true));
  fur.setIndex(new THREE.BufferAttribute(idx, 1));
  const furMat = new THREE.MeshStandardMaterial({ map: tuftPicture(), roughness: 0.95, side: THREE.DoubleSide, alphaTest: 0.3, alphaToCoverage: true });
  furMat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 tint, strand;\nvarying vec3 vTint, vStrand;')
      .replace('#include <skinnormal_vertex>', `#include <skinnormal_vertex>
        vStrand = normalize(normalMatrix * (skinMatrix * vec4(strand.xyz, 0.0)).xyz);`)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint = tint.rgb * tint.rgb;'); // packed as square roots
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTint, vStrand;')
      // Hair thins out in the smaller copies of its picture; add it back (Golus, "Anti-aliased alpha test").
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec2 px = vMapUv * vec2(textureSize(map, 0));
        float lod = max(0.0, 0.5 * log2(max(dot(dFdx(px), dFdx(px)), dot(dFdy(px), dFdy(px)))));
        diffuseColor.a = min(1.0, diffuseColor.a * (1.0 + 0.3 * lod));`)
      .replace('#include <color_fragment>', '#include <color_fragment>\nfloat grey = diffuseColor.r;\ndiffuseColor.rgb *= vTint * 1.6;')
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;') // both faces lit as the outside
      // Shine runs in bands along hair (Kajiya and Kay; two shifted bands after Scheuermann), and light bleeds round it.
      .replace('#include <lights_physical_pars_fragment>', `#include <lights_physical_pars_fragment>
        float band(vec3 t, vec3 h, float e) { float c = dot(t, h); return smoothstep(-1.0, 0.0, c) * pow(sqrt(max(0.0, 1.0 - c * c)), e); }
        void hairLight(const in IncidentLight L, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial m, inout ReflectedLight r) {
          float wrap = saturate((dot(n, L.direction) + 0.3) / 1.3);
          vec3 h = normalize(L.direction + v), t = normalize(vStrand);
          r.directDiffuse += wrap * L.color * BRDF_Lambert(m.diffuseColor);
          r.directSpecular += wrap * L.color * (0.022 * band(normalize(t + 0.12 * n), h, 70.0) + 0.16 * m.diffuseColor * band(normalize(t - 0.1 * n), h, 14.0));
        }
        #undef RE_Direct
        #define RE_Direct hairLight`);
  };

  // ---- put together
  const root = new THREE.Group(), skeleton = new THREE.Skeleton(h.bones.map(([n]) => bones[n]));
  root.name = 'zoe';
  root.add(bones.body);
  root.updateMatrixWorld(true);
  skeleton.calculateInverses();
  for (const [g, m] of [[skin, skinMat], [fur, furMat]] as const) {
    const mesh = new THREE.SkinnedMesh(g, m);
    mesh.frustumCulled = false; // she moves beyond the shape she was built in
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.bind(skeleton, new THREE.Matrix4());
    root.add(mesh);
  }
  const ball = new THREE.SphereGeometry(h.eyeR, 32, 24), uv = ball.attributes.uv, bp = ball.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, 0.5 + (bp.getX(i) / h.eyeR) * 0.5, 0.5 + (bp.getY(i) / h.eyeR) * 0.5); // the picture faces +z
  const eyeMat = new THREE.MeshPhysicalMaterial({ map: eyePicture(), roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.03 });
  for (const [p, gaze] of h.eyes) {
    const eye = new THREE.Mesh(ball, eyeMat), hp = at.get('head')!;
    eye.position.set(p[0] - hp[0], p[1] - hp[1], p[2] - hp[2]);
    eye.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...gaze));
    bones.head.add(eye);
  }
  const materials = [skinMat, furMat, eyeMat];
  return {
    root, bones, materials, triangles: skin.index!.count / 3 + M * 4,
    dispose() {
      for (const g of [skin, fur, ball]) g.dispose();
      for (const m of [furMat, eyeMat]) m.map?.dispose();
      for (const m of materials) m.dispose();
    },
  };
}
