// What the dev pages for the toy dogs still use from the old home page pile (KEV-416). The pile itself, and its physics,
// went when Zoë's game got its own engine (KEV-571); it is in git history before that.
import * as THREE from 'three';

export const INK = 0x1b1b24;

export function toonRamp() {
  // Three flat bands: shadow, mid, light.
  const tex = new THREE.DataTexture(new Uint8Array([105, 180, 255]), 3, 1, THREE.RedFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}
