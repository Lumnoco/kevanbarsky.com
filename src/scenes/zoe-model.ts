// Zoë, realistic (KEV-562). public/models/zoe.bin (built by blender/models/zoe.py) holds her skin, her joints and her
// fur, which is grown here so the download stays small. It has two layers. The pile is the short dense fur all over:
// the skin drawn many times, each a little further out, with only the hairs' cross-sections left in. Over it lie the
// tufts, strips of long hair where hers is long. Slower devices can take a thinner coat (`coat`, 0 to 1).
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
  /** The hair alone, to put on another body with the same joints (zoe-meshy.ts). */
  hair: THREE.SkinnedMesh[];
  dispose(): void;
}
/** Which part a skin point or tuft belongs to; matches zoe.py. */
const BODY = 0, SNOUT = 3;
const FUR_LENGTH = 0.16, FUR_WIDTH = 0.03; // the ranges zoe.py packs lengths and widths into
const TUFTS = 4; // different tufts side by side in the picture

/** A repeatable random number source, so she looks the same on every visit. */
function random(seed: number) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * The picture on every tuft: separate fine hairs, nearly side by side, each its own shade and ending where it likes.
 * They gather in a few loose locks, not in one point, or every tuft reads as a feather. Root at the bottom.
 */
function tuftPicture() {
  const W = 256, H = 512, c = document.createElement('canvas'), rnd = random(7);
  c.width = W * TUFTS;
  c.height = H;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.lineCap = 'round';
  for (let k = 0; k < TUFTS; k++) {
    const lean = (rnd() - 0.5) * 0.24, locks = Array.from({ length: 5 }, (_, i) => ({ x: 0.16 + 0.17 * i + (rnd() - 0.5) * 0.08, to: (rnd() - 0.5) * 0.22, top: 0.02 + 0.34 * rnd(), wave: (rnd() - 0.5) * 0.16 }));
    for (let i = 0; i < 74; i++) {
      const u = (i * 0.618034 + rnd() * 0.02) % 1, out = Math.abs(u - 0.5) * 2; // 0 in the middle of the tuft, 1 at its edge
      const x0 = W * (0.12 + 0.76 * u), lock = locks[Math.min(4, Math.floor(u * 5))], top = H * Math.min(0.9, lock.top + 0.42 * rnd() ** 1.5 + 0.12 * out);
      const x1 = x0 + 0.6 * (W * lock.x - x0) + W * (lean + lock.to * 0.6 + (rnd() - 0.5) * 0.07), bow = W * (lock.wave + (rnd() - 0.5) * 0.06);
      const shade = Math.round(255 * (0.42 + 0.58 * rnd() ** 0.8)), wide = 2.6 + 2.2 * rnd();
      const at = (t: number) => [k * W + Math.min(W - 4, Math.max(4, x0 + (x1 - x0) * t * t + bow * 4 * t * (1 - t))), H + (top - H) * t];
      g.strokeStyle = `rgb(${shade},${shade},${shade})`;
      for (let s = 0; s < 18; s++) { // thinner toward the tip
        const a = at(s / 18), b = at((s + 1) / 18);
        g.lineWidth = wide * (1 - (s / 18) ** 2) + 0.7;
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
  tex.anisotropy = 8;
  tex.flipY = false;
  tex.needsUpdate = true;
  return tex;
}

/** Brown iris that fills the lids, soft wide pupil, dark soft rim, and the upper lid's shadow, centred on the ball's +z. */
function eyePicture() {
  const S = 512, c = document.createElement('canvas'), g = c.getContext('2d')!, rnd = random(3), m = S / 2, R = 226;
  c.width = c.height = S;
  g.fillStyle = '#120b09';
  g.fillRect(0, 0, S, S);
  const iris = g.createRadialGradient(m, m, 60, m, m, R);
  iris.addColorStop(0, '#2a150c'); iris.addColorStop(0.35, '#472713'); iris.addColorStop(0.7, '#3a1f10'); iris.addColorStop(0.88, '#24120b'); iris.addColorStop(1, '#120b09');
  g.fillStyle = iris;
  g.beginPath(); g.arc(m, m, R, 0, 7); g.fill();
  for (let i = 0; i < 520; i++) { // fibres
    const a = rnd() * 6.2832, r0 = 78 + 30 * rnd(), r1 = r0 + 30 + 80 * rnd(), turn = (rnd() - 0.5) * 0.09;
    g.strokeStyle = `rgba(${['132,80,42', '120,68,34', '28,13,7'][Math.floor(rnd() * 3)]},${0.10 + 0.2 * rnd()})`;
    g.lineWidth = 0.8 + 1.4 * rnd();
    g.beginPath(); g.moveTo(m + r0 * Math.cos(a), m + r0 * Math.sin(a)); g.lineTo(m + r1 * Math.cos(a + turn), m + r1 * Math.sin(a + turn)); g.stroke();
  }
  const pupil = g.createRadialGradient(m, m, 66, m, m, 92);
  pupil.addColorStop(0, '#040303'); pupil.addColorStop(0.6, 'rgba(4,3,3,0.85)'); pupil.addColorStop(1, 'rgba(4,3,3,0)');
  g.fillStyle = pupil;
  g.beginPath(); g.arc(m, m, 92, 0, 7); g.fill();
  const lid = g.createLinearGradient(0, m - 150, 0, m + 30);
  lid.addColorStop(0, 'rgba(5,3,3,0.92)'); lid.addColorStop(1, 'rgba(5,3,3,0)');
  g.fillStyle = lid;
  g.fillRect(0, 0, S, S);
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
  const file = await res.arrayBuffer(), [a, b] = new Uint8Array(file, 0, 2);
  const packed = a === 0x1f && b === 0x8b; // gzip, from scripts/slim-zoe.mjs
  const plain = packed ? await new Response(new Blob([file]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : file;
  // Two long pieces of work, with a breath between them so a phone's page doesn't lock up for both at once.
  const tufts = tuftPicture();
  await new Promise((done) => setTimeout(done, 0));
  return buildZoe(plain, { coat, only, tufts });
}

/** Hair edges are drawn by covering part of a pixel. The pixel itself has to stay solid, or the page behind the canvas tints her. */
const SOLID = { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor } as const;
const LAYERS = 11; // of the pile, at full coat
/** Light on hair: shine runs in bands along it (Kajiya and Kay; two shifted bands after Scheuermann), and light bleeds round it. */
const HAIR_LIGHT = /* glsl */ `
  float band(vec3 t, vec3 h, float e) { float c = dot(t, h); return smoothstep(-1.0, 0.0, c) * pow(sqrt(max(0.0, 1.0 - c * c)), e); }
  void hairLight(const in IncidentLight L, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial m, inout ReflectedLight r) {
    float wrap = saturate((dot(n, L.direction) + 0.3) / 1.3);
    vec3 h = normalize(L.direction + v), t = normalize(vStrand);
    r.directDiffuse += wrap * L.color * BRDF_Lambert(m.diffuseColor);
    r.directSpecular += wrap * L.color * (0.022 * band(normalize(t + 0.12 * n), h, 70.0) + 0.16 * m.diffuseColor * band(normalize(t - 0.1 * n), h, 14.0));
  }
  #undef RE_Direct
  #define RE_Direct hairLight`;
const STRAND_NORMAL = '#include <skinnormal_vertex>\nvStrand = normalize(normalMatrix * (skinMatrix * vec4(strand.xyz, 0.0)).xyz);';

/**
 * For phones (KEV-562): works out the same light once at each point of a hair and blends between, not again at every pixel, which was half
 * the work of a whole frame. What the hair's own colour is multiplied by goes in `vLit`, the shine that has no colour of its own in `vGloss`.
 */
function lightAtPoints(s: { vertexShader: string; fragmentShader: string }) {
  s.vertexShader = s.vertexShader
    .replace('#include <shadowmap_pars_vertex>', `#include <shadowmap_pars_vertex>
      varying vec3 vLit, vGloss;
      uniform samplerCube envMap; uniform mat3 envMapRotation; uniform float envMapIntensity;
      struct DirectionalLight { vec3 direction; vec3 color; };
      uniform DirectionalLight directionalLights[1];
      #if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
        uniform highp sampler2DShadow directionalShadowMap[1];
      #endif
      float band(vec3 t, vec3 h, float e) { float c = dot(t, h); return smoothstep(-1.0, 0.0, c) * pow(sqrt(max(0.0, 1.0 - c * c)), e); }`)
    .replace('#include <fog_vertex>', `#include <fog_vertex>
      vec3 n = normalize(vNormal), t = normalize(vStrand), toSun = directionalLights[0].direction, h = normalize(toSun + normalize(vViewPosition)), sun = directionalLights[0].color;
      #if defined(USE_SHADOWMAP) && NUM_DIR_LIGHT_SHADOWS > 0
        vec3 at = vDirectionalShadowCoord[0].xyz / vDirectionalShadowCoord[0].w; at.z += directionalLightShadows[0].shadowBias;
        vec2 wide = directionalLightShadows[0].shadowRadius * 0.7 / directionalLightShadows[0].shadowMapSize;
        if (at.z <= 1.0) sun *= 0.25 * (texture(directionalShadowMap[0], at + vec3(wide, 0.0)) + texture(directionalShadowMap[0], at + vec3(-wide, 0.0))
          + texture(directionalShadowMap[0], at + vec3(wide.x, -wide.y, 0.0)) + texture(directionalShadowMap[0], at + vec3(-wide.x, wide.y, 0.0)));
      #endif
      float round = clamp((dot(n, toSun) + 0.3) / 1.3, 0.0, 1.0);
      vec3 around = textureLod(envMap, envMapRotation * transformNormalByInverseViewMatrix(n, viewMatrix), 10.0).rgb * envMapIntensity;
      vLit = around * 0.955 + round * sun * (RECIPROCAL_PI + 0.16 * band(normalize(t - 0.1 * n), h, 14.0));
      vGloss = around * 0.04 + round * sun * 0.022 * band(normalize(t + 0.12 * n), h, 70.0);`);
  // The fragment shader keeps the hair's shape and colour; everything about light goes, which also makes it quicker to build.
  let f = s.fragmentShader.replace(HAIR_LIGHT, '');
  for (const part of ['envmap_common_pars_fragment', 'envmap_physical_pars_fragment', 'lights_pars_begin', 'normal_pars_fragment', 'lights_physical_pars_fragment', 'transmission_pars_fragment', 'shadowmap_pars_fragment', 'bumpmap_pars_fragment', 'normalmap_pars_fragment', 'clearcoat_pars_fragment', 'iridescence_pars_fragment', 'iridescence_fragment']) f = f.replace(`#include <${part}>`, '');
  f = f.replace(/ReflectedLight reflectedLight = [^;]*;/, '').replace('#include <common>', '#include <common>\nvarying vec3 vLit, vGloss;');
  const from = f.indexOf('#include <roughnessmap_fragment>'), to = f.indexOf('#include <opaque_fragment>');
  s.fragmentShader = `${f.slice(0, from)}vec3 outgoingLight = diffuseColor.rgb * vLit + vGloss;\n${f.slice(to)}`;
}

/** The pile's material. Every layer sees the same hairs, because they are placed by where the skin under them is. */
function pileMaterial(layers: number, simple: boolean) {
  const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, alphaTest: 0.02, alphaToCoverage: true, ...SOLID });
  mat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec4 strand; attribute float pile;
        varying vec3 vStrand, vRest, vRestN; varying float vH, vPile;`)
      .replace('#include <skinnormal_vertex>', STRAND_NORMAL)
      .replace('#include <begin_vertex>', `
        vH = (float(gl_InstanceID) + 1.0) / float(${layers});
        vRest = position; vRestN = normal; vPile = pile;
        vec3 transformed = position + (strand.xyz * vH + normal * 0.22 * vH * (1.0 - vH)) * pile * 0.02;`);
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying vec3 vStrand, vRest, vRestN; varying float vH, vPile;
        vec3 hash3(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
        float lump(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec2 e = vec2(0.0, 1.0);
          return mix(mix(mix(hash3(i).x, hash3(i + e.yxx).x, f.x), mix(hash3(i + e.xyx).x, hash3(i + e.yyx).x, f.x), f.y), mix(mix(hash3(i + e.xxy).x, hash3(i + e.yxy).x, f.x), mix(hash3(i + e.xyy).x, hash3(i + e.yyy).x, f.x), f.y), f.z); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
        if (vPile < 0.02) discard;
        vec3 q = vRest * 1150.0 + 1000.0, c = floor(q), k = hash3(c), f = fract(q) - 0.5 - (k.yzx - 0.5) * 0.45, n0 = normalize(vRestN);
        f -= n0 * dot(f, n0);
        float tip = 0.45 + 0.55 * k.x, size = 0.62 * sqrt(max(0.0, 1.0 - vH / tip)), blur = length(fwidth(q));
        float hair = smoothstep(size + 0.12, size - 0.12, length(f)), many = pow(max(0.0, 1.0 - vH), 1.2) * 0.85; // far away: how much of a pixel the hairs fill
        diffuseColor.a = mix(hair, many, smoothstep(0.9, 2.4, blur));
        diffuseColor.rgb *= mix(0.5, 0.95, smoothstep(0.0, 0.85, vH)) * mix(0.82 + 0.36 * k.z, 1.0, smoothstep(0.9, 2.4, blur));
        diffuseColor.rgb *= 0.74 + 0.5 * lump(vRest * 520.0 + 500.0); // hairs lie in small locks, some darker`)
      .replace('#include <alphatest_fragment>', 'if (diffuseColor.a < 0.04) discard;')
      .replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + HAIR_LIGHT);
    if (simple) lightAtPoints(s);
  };
  return mat;
}

export function buildZoe(buf: ArrayBuffer, { coat = 1, only, tufts = tuftPicture() }: { coat?: number; only?: 'head'; tufts?: THREE.Texture } = {}): ZoeModel {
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
  skin.setAttribute('pebble', new THREE.BufferAttribute(Uint8Array.from(tag, (t) => (t === SNOUT ? 1 : 0)), 1));
  const pdir = part('pdir', h.verts), plen = part('plen', h.verts), PD = new Int8Array(h.verts * 4);
  for (let i = 0; i < h.verts; i++) { direction(v, pdir, i); PD[i * 4] = v.x * 127; PD[i * 4 + 1] = v.y * 127; PD[i * 4 + 2] = v.z * 127; }
  skin.setAttribute('strand', new THREE.BufferAttribute(PD, 4, true));
  skin.setAttribute('pile', new THREE.BufferAttribute(new Uint8Array(plen), 1, true));
  skin.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint8Array(joint), 4));
  skin.setAttribute('skinWeight', new THREE.BufferAttribute(new Uint8Array(weight), 4, true));
  skin.setIndex(new THREE.BufferAttribute(only ? index.filter((_, i) => tag[index[i - (i % 3)]] !== BODY) : new Uint16Array(index), 1));
  // The pile shares the skin's points, leaving out bare places (nose, lips, eyelids, claws, whiskers).
  const layers = Math.max(5, Math.round(LAYERS * Math.sqrt(Math.min(1, coat)))), furry = skin.index!.array.filter((_, i, a) => plen[a[i - (i % 3)]] + plen[a[i - (i % 3) + 1]] + plen[a[i - (i % 3) + 2]] > 0);
  const pile = new THREE.InstancedBufferGeometry();
  pile.attributes = skin.attributes as typeof pile.attributes;
  pile.setIndex(new THREE.BufferAttribute(furry, 1));
  pile.instanceCount = layers;
  const pileMat = pileMaterial(layers, coat < 1);
  const skinMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 });
  skinMat.onBeforeCompile = (s) => { // lips and nose are damp, skin is not; the nose has a dog's pebbled skin
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float sheen, pebble, pile;\nvarying float vBare;\nvarying float vSheen, vPebble;\nvarying vec3 vRest;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvBare = 1.0 - step(0.03, pile); vSheen = sheen; vPebble = pebble; vRest = position;');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>
        varying float vSheen, vPebble, vBare;
        varying vec3 vRest;
        vec3 hash3(vec3 p) { return fract(sin(vec3(dot(p, vec3(127.1, 311.7, 74.7)), dot(p, vec3(269.5, 183.3, 246.1)), dot(p, vec3(113.5, 271.9, 124.6)))) * 43758.5453); }
        float pebbles(vec3 p) { // 0 in the creases between pebbles, 1 on top of one
          vec3 c = floor(p), f = fract(p); float a = 9.0, b = 9.0;
          for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) {
            vec3 o = vec3(x, y, z), q = o + hash3(c + o) * 0.8 - f; float d = dot(q, q);
            if (d < a) { b = a; a = d; } else if (d < b) b = d;
          }
          return smoothstep(0.02, 0.38, sqrt(b) - sqrt(a));
        }`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * vSheen;\ndiffuseColor.rgb *= mix(0.55, 1.0, vBare);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        if (vPebble > 0.5) {
          float hgt = pebbles(vRest * 1150.0) * 0.00008;
          vec3 px = dFdx(vViewPosition), py = dFdy(vViewPosition), r1 = cross(py, normal), r2 = cross(normal, px);
          float det = dot(px, r1);
          normal = normalize(abs(det) * normal - sign(det) * (dFdx(hgt) * r1 + dFdy(hgt) * r2));
          diffuseColor.rgb *= 0.75 + 0.35 * hgt / 0.00008;
          roughnessFactor = min(1.0, roughnessFactor + 0.2 * (1.0 - hgt / 0.00008));
        }`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>
        float cave = vPebble * (1.0 - smoothstep(0.0, 0.006, vColor.r)); // no shine from inside the nostrils
        material.specularColor *= 1.0 - cave; material.specularF90 *= 1.0 - cave;`);
  };

  // ---- fur: each tuft is a narrow strip of two pieces that lifts off the skin, then falls back toward it
  const fpos = part('fpos', h.strands), fdir = part('fdir', h.strands), flen = part('flen', h.strands), fwid = part('fwid', h.strands);
  const fcol = part('fcol', h.strands), ftri = part('ftri', h.strands), fbar = part('fbar', h.strands), ftag = part('ftag', h.strands);
  const grown: number[] = [];
  for (let i = 0, n = Math.round(h.strands * Math.min(1, coat)); i < n; i++) if (!only || ftag[i] !== BODY) grown.push(i);
  const EACH = 3; // tufts per root, side by side: fuller without a bigger file
  const M = grown.length * EACH, wider = 1 / Math.sqrt(Math.min(1, coat)); // a thinner coat gets wider tufts
  const fp = new Float32Array(M * 18), fn = new Int8Array(M * 24), ft = new Int8Array(M * 24), fc = new Uint8Array(M * 24), fu = new Float32Array(M * 12), fi = new Uint8Array(M * 24), fw = new Uint8Array(M * 24);
  const idx = new Uint32Array(M * 12), rnd = random(11), d = new THREE.Vector3(), side = new THREE.Vector3(), o = new THREE.Vector3(), up = new THREE.Vector3(), fall = new THREE.Vector3();
  const T = [0, 0.5, 1], WIDE = [0.9, 1, 1.1], SHADE = [0.6, 0.94, 1.12], SHORT = [0.93, 1, 1.03]; // long hair is darker at the root
  for (let m = 0; m < M; m++) {
    const k = grown[Math.floor(m / EACH)];
    place(o, fpos, k);
    direction(d, fdir, k);
    const tri = ftri[k] * 3, full = (flen[k] / 65535) * FUR_LENGTH, len = full * (full > 0.06 ? 0.65 + 0.5 * rnd() : 0.82 + 0.36 * rnd()), stray = m % EACH === 2 && rnd() < 0.05 && len > 0.02, half = (fwid[k] / 255) * FUR_WIDTH * (stray ? 0.12 : 0.62) * wider, tuft = Math.floor(rnd() * TUFTS), flip = rnd() > 0.5, fine = Math.min(1, Math.max(0, (len - 0.012) / 0.03)), pale = Math.min(fcol[k * 3], fcol[k * 3 + 2]) / 255, tone = stray ? 1.25 : 1 + (rnd() - 0.5) * 0.14 * (1 - 0.6 * pale);
    // Exactly where in its triangle it grows, so it moves with the skin and never drifts off it.
    const b1 = fbar[k * 2] / 255, b2 = fbar[k * 2 + 1] / 255, share = [1 - b1 - b2, b1, b2], pull = new Map<number, number>();
    nv.set(0, 0, 0);
    share.forEach((w, e) => {
      const i = index[tri + e];
      nv.x += w * N[i * 3]; nv.y += w * N[i * 3 + 1]; nv.z += w * N[i * 3 + 2];
      for (let b = 0; b < 4; b++) if (weight[i * 4 + b]) pull.set(joint[i * 4 + b], (pull.get(joint[i * 4 + b]) ?? 0) + w * weight[i * 4 + b]);
    });
    nv.normalize();
    const held = [...pull].sort((x, y) => y[1] - x[1]).slice(0, 4), all = held.reduce((t, x) => t + x[1], 0);
    // Everywhere else hair may bend only a little, or it sinks into her. The plume falls back along the raised tail.
    const plume = h.bones[held[0][0]][0].startsWith('tail'), bend = plume ? 0.32 : 0.06;
    if (plume) fall.copy(d).addScaledVector(nv, -d.dot(nv)).normalize(); else fall.copy(nv);
    side.crossVectors(nv, d).normalize();
    o.addScaledVector(side, (rnd() - 0.5) * half * 1.4).addScaledVector(nv, -Math.min(0.002, len * 0.06)); // rooted under the skin
    d.addScaledVector(side, (rnd() - 0.5) * 0.26).addScaledVector(nv, stray ? 0.08 : 0).normalize(); // a few single hairs lie loose on the coat
    side.crossVectors(nv, d).normalize().applyAxisAngle(d, (rnd() - 0.5) * (len > 0.075 ? 1.3 : 0.4));
    up.crossVectors(d, side);
    if (up.dot(nv) < 0) up.negate();
    c.setRGB(fcol[k * 3] / 255, fcol[k * 3 + 1] / 255, fcol[k * 3 + 2] / 255, THREE.SRGBColorSpace);
    for (let r = 0; r < 3; r++) for (let e = 0; e < 2; e++) {
      const j = m * 6 + r * 2 + e, s = e ? 1 : -1, t = T[r], shade = tone * (SHORT[r] + (SHADE[r] - SHORT[r]) * fine);
      fp[j * 3] = o.x + d.x * len * t - fall.x * len * bend * t * t + side.x * half * s * WIDE[r];
      fp[j * 3 + 1] = o.y + d.y * len * t - fall.y * len * bend * t * t + side.y * half * s * WIDE[r] - (plume ? 0 : len * 0.07 * t * t);
      fp[j * 3 + 2] = o.z + d.z * len * t - fall.z * len * bend * t * t + side.z * half * s * WIDE[r];
      v.copy(nv).multiplyScalar(1.1).addScaledVector(side, 0.14 * s).addScaledVector(up, 0.35).normalize(); // rounded like a lock, lit like the body under it
      fn[j * 4] = v.x * 127; fn[j * 4 + 1] = v.y * 127; fn[j * 4 + 2] = v.z * 127;
      fc[j * 4] = Math.min(255, Math.sqrt(c.r * shade) * 255); fc[j * 4 + 1] = Math.min(255, Math.sqrt(c.g * shade) * 255); fc[j * 4 + 2] = Math.min(255, Math.sqrt(c.b * shade) * 255);
      fu[j * 2] = (tuft + (e === (flip ? 1 : 0) ? 0.02 : 0.98)) / TUFTS;
      fu[j * 2 + 1] = 1 - t;
      ft[j * 4] = d.x * 127; ft[j * 4 + 1] = d.y * 127; ft[j * 4 + 2] = d.z * 127;
      for (let b = 0; b < 4; b++) { fi[j * 4 + b] = held[b]?.[0] ?? 0; fw[j * 4 + b] = held[b] ? Math.round((held[b][1] / all) * 255) : 0; }
    }
    const a = m * 6;
    idx.set([a, a + 1, a + 2, a + 1, a + 3, a + 2, a + 2, a + 3, a + 4, a + 3, a + 5, a + 4], m * 12);
  }
  // On phones a third of the tufts, each as one flat piece, cast her shadow: it is blurred anyway, and drawing them all again is too much there.
  const cast = coat < 1 ? new Uint32Array((M / EACH) * 6) : null;
  cast?.forEach((_, i) => { cast[i] = Math.floor(i / 6) * EACH * 6 + [0, 1, 4, 1, 5, 4][i % 6]; });
  const all = new Uint32Array(idx.length + (cast?.length ?? 0));
  all.set(idx);
  if (cast) all.set(cast, idx.length);
  const fur = new THREE.BufferGeometry();
  fur.setAttribute('position', new THREE.BufferAttribute(fp, 3));
  fur.setAttribute('normal', new THREE.BufferAttribute(fn, 4, true));
  fur.setAttribute('strand', new THREE.BufferAttribute(ft, 4, true));
  fur.setAttribute('tint', new THREE.BufferAttribute(fc, 4, true));
  fur.setAttribute('uv', new THREE.BufferAttribute(fu, 2));
  fur.setAttribute('skinIndex', new THREE.BufferAttribute(fi, 4));
  fur.setAttribute('skinWeight', new THREE.BufferAttribute(fw, 4, true));
  fur.setIndex(new THREE.BufferAttribute(all, 1));
  fur.setDrawRange(0, idx.length);
  const furMat = new THREE.MeshStandardMaterial({ map: tufts, roughness: 0.95, side: THREE.DoubleSide, alphaTest: 0.3, alphaToCoverage: true, ...SOLID });
  furMat.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 tint, strand;\nvarying vec3 vTint, vStrand;')
      .replace('#include <skinnormal_vertex>', STRAND_NORMAL)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTint = tint.rgb * tint.rgb;'); // packed as square roots
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vTint, vStrand;')
      // Hair thins out in the smaller copies of its picture; add it back (Golus, "Anti-aliased alpha test").
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec2 px = vMapUv * vec2(textureSize(map, 0));
        float lod = max(0.0, 0.5 * log2(max(dot(dFdx(px), dFdx(px)), dot(dFdy(px), dFdy(px)))));
        diffuseColor.a = min(1.0, diffuseColor.a * (1.0 + 0.3 * lod));`)
      .replace('#include <color_fragment>', '#include <color_fragment>\nfloat white = dot(vTint, vec3(0.333));\ndiffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.58), 0.45 * smoothstep(0.3, 0.8, white)) * vTint * 1.45;')
      .replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal);\nvec3 nonPerturbedNormal = normal;') // both faces lit as the outside
      .replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + HAIR_LIGHT);
    if (coat < 1) lightAtPoints(s);
  };

  // ---- put together
  const root = new THREE.Group(), skeleton = new THREE.Skeleton(h.bones.map(([n]) => bones[n]));
  root.name = 'zoe';
  root.add(...h.bones.filter(([, parent]) => !parent).map(([n]) => bones[n]));
  root.updateMatrixWorld(true);
  skeleton.calculateInverses();
  const hair: THREE.SkinnedMesh[] = [];
  for (const [g, m] of [[skin, skinMat], [fur, furMat], [pile, pileMat]] as const) {
    const mesh = new THREE.SkinnedMesh(g, m);
    mesh.frustumCulled = false; // she moves beyond the shape she was built in
    mesh.castShadow = m !== pileMat;
    mesh.receiveShadow = true;
    mesh.bind(skeleton, new THREE.Matrix4());
    if (g === fur && cast) {
      mesh.onBeforeShadow = () => fur.setDrawRange(idx.length, cast.length);
      mesh.onAfterShadow = () => fur.setDrawRange(0, idx.length);
    }
    root.add(mesh);
    if (m !== skinMat) hair.push(mesh);
  }
  const ball = new THREE.SphereGeometry(h.eyeR, 32, 24), uv = ball.attributes.uv, bp = ball.attributes.position;
  for (let i = 0; i < uv.count; i++) uv.setXY(i, 0.5 + (bp.getX(i) / h.eyeR) * 0.5, 0.5 + (bp.getY(i) / h.eyeR) * 0.5); // the picture faces +z
  const eyeMat = new THREE.MeshPhysicalMaterial({ map: eyePicture(), roughness: 0.6, clearcoat: 1, clearcoatRoughness: 0.06 });
  for (const [p, gaze] of h.eyes) {
    const eye = new THREE.Mesh(ball, eyeMat), hp = at.get('head')!;
    eye.position.set(p[0] - hp[0], p[1] - hp[1], p[2] - hp[2]);
    eye.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), new THREE.Vector3(...gaze));
    bones.head.add(eye);
  }
  const materials = [skinMat, furMat, pileMat, eyeMat];
  return {
    root, bones, materials, hair, triangles: skin.index!.count / 3 + M * 4 + (furry.length / 3) * layers,
    dispose() {
      for (const g of [skin, fur, pile, ball]) g.dispose();
      for (const m of [furMat, eyeMat]) m.map?.dispose();
      for (const m of materials) m.dispose();
    },
  };
}
