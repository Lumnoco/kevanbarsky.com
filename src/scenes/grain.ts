// Surface grain for the realistic models (KEV-553): a fine moulded texture on plastic and rubber,
// plus broad, faint patches where the finish is a little shinier or duller, like handled gear. One
// small tiling texture is made in code (nothing to download) and projected from three sides, so
// models need no UVs. Mipmaps fade the grain out smoothly when an object is small on screen.
import * as THREE from 'three';

const SIZE = 256;
const GRAIN_TILE = 0.022; // metres covered by one tile of the fine grain
const PATCH_TILE = 0.13; // and of the broad patches
const HEX_PITCH = 0.0027; // metres between holes in the plasma light's lamp screen: 27 across its 74 mm front
const HEX_WIRE = 0.0004; // and the width of its wire

/** Which materials (by their Blender name) get grain: [bump strength, how much the shine varies, grain size, pale flecks]. */
const GRAINED: Record<string, [number, number, number, number]> = {
  body: [0.5, 0.4, 1, 0], prism: [0.18, 0.3, 1, 0], rubber: [0.8, 0.35, 1, 0],
  satin: [0.02, 0.15, 1, 0], satin2: [0.02, 0.15, 1, 0], // the still camera's smooth satin paint
  lens: [0.03, 0.12, 1, 0], // lens barrels are nearly smooth; grip rings, dials, and buttons ("grip") get nothing
  kraft: [0.16, 0.2, 1.6, 0.16], // pattern paper
  vinyl: [0.3, 0.08, 1.3, 0], // speaker cabinet
  coffee: [1.5, 0.2, 0.55, 0.9], // tamped grounds
  matte: [0.12, 0.25, 2.2, 0.06], // cutting mat
  enamel: [0.24, 0.15, 2.6, 0], // the sewing machine's thick, glossy, slightly pebbled paint
  tape: [0.4, 0.25, 0.8, 0.22], // the cinema camera's red cloth tape: a fine matte tooth
  crinkle: [0.3, 0.3, 1.1, 0.2], // the cinema camera's cream paint: small flecks, sized from Panavision's photo
  // Finishes a model picks for one of its materials (ModelDef.finish), checked against close-up photos
  shell: [0.26, 0.25, 0.7, 0], // the drone's grey plastic: a fine moulded tooth
  powder: [0.1, 0.25, 0.7, 0], // the plasma light's smooth satin powder coat
  softgrip: [0.2, 0.2, 0.6, 0], // moulded handles: the plasma light's grip, the bar tape
  hardboard: [0.14, 0.2, 0.5, 0.7], // the clipboard's board: a fine, even mottle
  none: [0, 0, 1, 0],
};

/** Smooth noise that tiles: `cells` bumps across. Seeded, so it looks the same on every visit. */
function noise(cells: number, seed: number) {
  let s = seed;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const g = Array.from({ length: cells * cells }, rnd);
  const ease = (t: number) => t * t * (3 - 2 * t);
  return (x: number, y: number) => {
    const u = (x / SIZE) * cells, v = (y / SIZE) * cells;
    const i = Math.floor(u), j = Math.floor(v), a = ease(u - i), b = ease(v - j);
    const at = (p: number, q: number) => g[(((q % cells) + cells) % cells) * cells + (((p % cells) + cells) % cells)];
    return THREE.MathUtils.lerp(THREE.MathUtils.lerp(at(i, j), at(i + 1, j), a), THREE.MathUtils.lerp(at(i, j + 1), at(i + 1, j + 1), a), b);
  };
}

let shared: THREE.DataTexture | null = null;
/** Red and green: the grain's slope. Blue: the broad patches. Alpha: sparse flecks. */
function grainTexture() {
  if (shared) return shared;
  const fine = noise(64, 11), mid = noise(32, 23), broad = noise(5, 37), broad2 = noise(13, 41), fleck = noise(48, 53);
  const h = (x: number, y: number) => fine(x, y) * 0.65 + mid(x, y) * 0.35;
  const data = new Uint8Array(SIZE * SIZE * 4);
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) {
    const o = (y * SIZE + x) * 4;
    data[o] = 127.5 + 127.5 * THREE.MathUtils.clamp((h(x - 1, y) - h(x + 1, y)) * 1.6, -1, 1);
    data[o + 1] = 127.5 + 127.5 * THREE.MathUtils.clamp((h(x, y - 1) - h(x, y + 1)) * 1.6, -1, 1);
    data[o + 2] = 255 * (broad(x, y) * 0.65 + broad2(x, y) * 0.35);
    data[o + 3] = 255 * THREE.MathUtils.smoothstep(fleck(x, y), 0.68, 0.86);
  }
  const t = new THREE.DataTexture(data, SIZE, SIZE);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 4;
  t.needsUpdate = true;
  return (shared = t);
}

/** Adds grain to a loaded model's plastic and rubber. `unit` = metres per unit of the mesh's own coordinates; `finish` = which row above, when it isn't the material's own name.
 *  `whole`: for one part of a split model, the size of the whole and how far the part sits from its middle, so the grain runs on across parts. */
export function addGrain(material: THREE.Material, unit: number, finish = material.name, whole?: { size: number; shift: THREE.Vector3 }) {
  if (material.name.startsWith('fabric') && material instanceof THREE.MeshStandardMaterial) return addWeave(material, unit);
  if (material.name.startsWith('wood') && material instanceof THREE.MeshStandardMaterial) return addWood(material, unit, whole?.shift);
  const amount = GRAINED[finish];
  if (!amount || !(material instanceof THREE.MeshStandardMaterial)) return;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.grainMap = { value: grainTexture() };
    shader.uniforms.grainAmount = { value: new THREE.Vector4(...amount) };
    if (whole) shader.uniforms.grainAmount.value.x *= unit / whole.size; // normalMatrix below makes the bumps deeper the smaller the part's own unit is
    shader.uniforms.grainUnit = { value: unit };
    shader.uniforms.grainShift = { value: whole?.shift ?? new THREE.Vector3() };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float grainUnit;\nuniform vec3 grainShift;\nvarying vec3 vGrainPos;\nvarying vec3 vGrainNormal;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGrainPos = position * grainUnit + grainShift;\nvGrainNormal = normal;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
uniform sampler2D grainMap;
uniform vec4 grainAmount;
uniform mat3 normalMatrix;
varying vec3 vGrainPos;
varying vec3 vGrainNormal;
vec3 grainWeights() { vec3 w = pow(abs(normalize(vGrainNormal)), vec3(4.0)); return w / (w.x + w.y + w.z); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
if (grainAmount.w > 0.0) {
  vec3 w = grainWeights(), p = vGrainPos / (${GRAIN_TILE.toFixed(4)} * grainAmount.z);
  float fleck = texture2D(grainMap, p.yz).a * w.x + texture2D(grainMap, p.xz).a * w.y + texture2D(grainMap, p.xy).a * w.z;
  diffuseColor.rgb *= 1.0 + (fleck - 0.12) * grainAmount.w;
}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
{
  vec3 w = grainWeights(), p = vGrainPos / ${PATCH_TILE.toFixed(4)};
  float patches = texture2D(grainMap, p.yz).b * w.x + texture2D(grainMap, p.xz).b * w.y + texture2D(grainMap, p.xy).b * w.z;
  roughnessFactor = clamp(roughnessFactor * (1.0 + (patches - 0.5) * 2.0 * grainAmount.y), 0.05, 1.0);
}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec3 w = grainWeights(), p = vGrainPos / (${GRAIN_TILE.toFixed(4)} * grainAmount.z);
  vec2 gx = texture2D(grainMap, p.yz).xy * 2.0 - 1.0, gy = texture2D(grainMap, p.xz).xy * 2.0 - 1.0, gz = texture2D(grainMap, p.xy).xy * 2.0 - 1.0;
  vec3 bump = vec3(0.0, gx) * w.x + vec3(gy.x, 0.0, gy.y) * w.y + vec3(gz, 0.0) * w.z;
  normal = normalize(normal + normalMatrix * bump * grainAmount.x);
}`);
  };
  material.customProgramCacheKey = () => 'grain';
}

/** Woven cloth for materials named fabric*: over-and-under threads; fabricfine is a tighter ribbon weave; fabricgrid also gets a heavier ripstop thread every few millimetres. */
function addWeave(material: THREE.MeshStandardMaterial, unit: number) {
  const grid = material.name.startsWith('fabricgrid'), fine = material.name.startsWith('fabricfine');
  material.onBeforeCompile = (shader) => {
    shader.uniforms.grainMap = { value: grainTexture() };
    shader.uniforms.grainUnit = { value: unit };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float grainUnit;\nvarying vec3 vGrainPos;\nvarying vec3 vGrainNormal;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGrainPos = position * grainUnit;\nvGrainNormal = normal;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
uniform sampler2D grainMap;
uniform mat3 normalMatrix;
varying vec3 vGrainPos;
varying vec3 vGrainNormal;
vec2 weaveUv() { vec3 n = abs(vGrainNormal); return n.x > n.y && n.x > n.z ? vGrainPos.zy : n.y > n.z ? vGrainPos.xz : vGrainPos.xy; }
// x, y: slope of the threads; z: shade; all fade out before the threads get smaller than a pixel
vec3 weave(vec2 p) {
  vec2 q = p / ${fine ? '0.00042' : '0.00085'}, c = fract(q) - 0.5; float over = mod(floor(q.x) + floor(q.y), 2.0);
  float fade = 1.0 - smoothstep(0.35, 1.0, max(fwidth(q.x), fwidth(q.y)));
  vec2 slope = over > 0.5 ? vec2(c.x * 0.7, c.y * 1.7) : vec2(c.x * 1.7, c.y * 0.7);
  float edge = over > 0.5 ? abs(c.y) : abs(c.x);
  return vec3(slope, -0.34 * smoothstep(0.2, 0.5, edge) + 0.05 * over) * fade;
}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  vec2 p = weaveUv();
  diffuseColor.rgb *= 1.0 + weave(p).z + (texture2D(grainMap, p / 0.05).b - 0.5) * 0.22;
${grid ? `  vec2 g = abs(fract(p / 0.0085) - 0.5) * 0.0085; float w = max(fwidth(p.x), fwidth(p.y));
  diffuseColor.rgb *= 1.0 + 0.32 * (1.0 - smoothstep(0.00025, 0.00025 + w, 0.00425 - max(g.x, g.y)));` : ''}
}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec3 n = abs(vGrainNormal); vec2 s = weave(weaveUv()).xy * 0.55;
  vec3 bump = n.x > n.y && n.x > n.z ? vec3(0.0, s.y, s.x) : n.y > n.z ? vec3(s.x, 0.0, s.y) : vec3(s, 0.0);
  normal = normalize(normal + normalMatrix * bump);
}`);
  };
  material.customProgramCacheKey = () => (grid ? 'weave-grid' : fine ? 'weave-fine' : 'weave');
}

/** Wood figure for materials named wood*: growth streaks and fine dark pores running along the model's x axis. */
function addWood(material: THREE.MeshStandardMaterial, unit: number, shift = new THREE.Vector3()) {
  material.onBeforeCompile = (shader) => {
    shader.uniforms.grainMap = { value: grainTexture() };
    shader.uniforms.grainUnit = { value: unit };
    shader.uniforms.grainShift = { value: shift };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform float grainUnit;\nuniform vec3 grainShift;\nvarying vec3 vGrainPos;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGrainPos = position * grainUnit + grainShift;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform sampler2D grainMap;\nvarying vec3 vGrainPos;')
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  vec3 p = vGrainPos;
  float across = p.y * 0.83 + p.z * 0.56 + 0.0022 * sin(p.x * 31.0) + 0.0012 * sin(p.x * 73.0 + p.y * 200.0);
  float streak = texture2D(grainMap, vec2(p.x / 0.9, across / 0.034)).b, fine = texture2D(grainMap, vec2(p.x / 0.5 + 0.37, across / 0.011)).b;
  float pore = texture2D(grainMap, vec2(p.x / 0.12, across / 0.0065)).a;
  diffuseColor.rgb *= mix(vec3(0.5, 0.44, 0.4), vec3(1.42, 1.4, 1.34), smoothstep(0.24, 0.76, streak * 0.6 + fine * 0.4)) * (1.0 - 0.38 * pore);
}`);
  };
  material.customProgramCacheKey = () => 'wood';
}

/** Fine hexagonal wire screen for the material named hexmesh (the plasma light's lamp cage): a tube along z with a flat front.
    The wire is thinner than a pixel at card size, so each pixel gets the exact share of wire it covers, and far away that
    settles into an even veil instead of shimmering. `matrix` takes the mesh's stored positions to metres. */
export function addHexMesh(mesh: THREE.Mesh, matrix: THREE.Matrix4) {
  const material = mesh.material as THREE.MeshStandardMaterial, toMetres = matrix.clone(); // copied now: a card enlarges the model later
  mesh.geometry.computeBoundingBox();
  const box = mesh.geometry.boundingBox!.clone().applyMatrix4(toMetres), c = box.getCenter(new THREE.Vector3());
  const radius = (box.max.x - box.min.x) / 2, around = Math.round((2 * Math.PI * radius) / HEX_PITCH); // whole holes, so the pattern joins up
  mesh.renderOrder = 3; // after the glass bulb inside it
  mesh.castShadow = false; // the shadow would be a solid tube's
  material.side = THREE.DoubleSide;
  material.transparent = true;
  material.depthWrite = false;
  material.opacity = 1; // the stored see-through value only serves the Blender previews
  material.onBeforeCompile = (shader) => {
    shader.uniforms.hexMatrix = { value: toMetres };
    shader.uniforms.hexTube = { value: new THREE.Vector4(c.x, c.y, around / (2 * Math.PI), HEX_PITCH) };
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nuniform mat4 hexMatrix;\nvarying vec3 vHexPos;\nvarying float vHexFront;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvHexPos = (hexMatrix * vec4(position, 1.0)).xyz;\nvHexFront = abs(normal.z);');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
uniform vec4 hexTube;
varying vec3 vHexPos;
varying float vHexFront;
float hexWire(float facing) {
  vec3 p = vec3(vHexPos.xy - hexTube.xy, vHexPos.z), dx = dFdx(vHexPos), dy = dFdy(vHexPos);
  vec2 q, qx, qy; // place on the sheet in holes, and how far one pixel steps across it
  if (vHexFront > 0.5) { q = p.xy / hexTube.w; qx = dx.xy / hexTube.w; qy = dy.xy / hexTube.w; }
  else {
    vec2 turn = vec2(-p.y, p.x) / dot(p.xy, p.xy) * hexTube.z; // worked out by hand: atan jumps where the tube closes
    q = vec2(atan(p.y, p.x) * hexTube.z, p.z / hexTube.w);
    qx = vec2(dot(turn, dx.xy), dx.z / hexTube.w); qy = vec2(dot(turn, dy.xy), dy.z / hexTube.w);
  }
  const vec2 r = vec2(1.0, 1.7320508);
  vec2 a = mod(q, r) - r * 0.5, b = mod(q - r * 0.5, r) - r * 0.5, g = dot(a, a) < dot(b, b) ? a : b;
  vec2 slant = vec2(0.5, 0.8660254) * sign(g);
  vec2 n = abs(g.x) > dot(g, slant) ? vec2(sign(g.x), 0.0) : slant; // towards the nearest wire
  float d = 0.5 - dot(g, n), w = max(length(vec2(dot(n, qx), dot(n, qy))) * 1.2, 1e-4);
  float h = ${(HEX_WIRE / HEX_PITCH / 2).toFixed(4)} * (1.0 + 0.7 * (1.0 - facing)); // half the wire; it has depth, so it looks thicker at a slant
  float cover = clamp((min(d + w * 0.5, h) - max(d - w * 0.5, -h)) / w, 0.0, 1.0);
  float open = 1.0 - 2.0 * h;
  return mix(cover, 1.0 - open * open, smoothstep(0.35, 0.8, max(length(qx), length(qy))));
}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
diffuseColor.a = hexWire(abs(dot(normal, normalize(vViewPosition))));`);
  };
  material.customProgramCacheKey = () => 'hexmesh';
}
