// The realistic objects (KEV-553): modelled in Blender (blender/models/*.py), built and compressed by
// scripts/build-models.sh. One mesh per object, one draw call per material. Units are metres, the
// front faces +z, up is +y. Colliders are simple boxes and cylinders in the same units.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { addGrain } from './grain';
import type { ColliderDef } from './pile-parts';

export interface ModelDef {
  name: string;
  url: string;
  colliders: ColliderDef[];
}

const box = (x0: number, x1: number, y0: number, y1: number, z0: number, z1: number): ColliderDef => ({
  kind: 'box', half: [(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2], pos: [(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2],
});

/** Medium-format film camera with a prism finder. */
export const STILL_CAMERA: ModelDef = {
  name: 'still camera',
  url: '/models/objects/still-camera.glb',
  colliders: [
    box(-0.0485, 0.05, 0, 0.088, -0.065, 0.064),
    box(-0.036, 0.04, 0.088, 0.135, -0.074, 0.05),
    { kind: 'cyl', r: 0.021, halfH: 0.009, pos: [-0.0575, 0.05, 0.029], axis: 'x' }, // winding crank
    { kind: 'cyl', r: 0.036, halfH: 0.02, pos: [0.004, 0.0474, 0.084], axis: 'z' },
  ],
};

export async function loadModel(def: ModelDef): Promise<THREE.Group> {
  const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(def.url);
  scene.updateMatrixWorld(true);
  const plain = import.meta.env.DEV && new URLSearchParams(location.search).has('nograin'); // dev only: compare without grain
  scene.traverse((m) => {
    if (!(m instanceof THREE.Mesh)) return;
    m.castShadow = m.receiveShadow = true;
    // Compression stores positions in its own units; the mesh's scale turns them back into metres.
    if (!plain) addGrain(m.material, m.matrixWorld.getMaxScaleOnAxis());
  });
  return scene;
}
