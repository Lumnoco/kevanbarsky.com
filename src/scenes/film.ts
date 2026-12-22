// Film production chapter diorama (KEV-416): Kevan's camera and lighting gear knolled on a
// cutting mat, in two squared-up rows. Back: plasma light (Hive), camera drone, medium-format
// still camera. Front: cinema camera, slate, telephoto lens. Motion lives in diorama.ts.
import * as THREE from 'three';
import { builder, type Kind } from './pile';
import { CINEMA_CAMERA, DRONE, PLASMA_LIGHT, STILL_CAMERA, TELEPHOTO } from './models';
import { slate } from './film-parts';
import { T_WORLD, startDiorama, type Diorama, type DioramaDef } from './diorama';

const MAT = { w: 5.6, d: 4.7, top: 0.03, z: 0.1 };
const BACK = -0.95, FRONT = 1.65; // row lines (world z)

/** A self-healing cutting mat: grid lines, a heavier line every fifth, a ruler strip on the front edge. */
function mat(t: number): Kind {
  const b = builder(t);
  b.box(MAT.w, MAT.top, MAT.d, 0, MAT.top / 2, MAT.z, 0x1d5e4c);
  const line = (major: boolean) => (major ? 0x3f8f77 : 0x2a6f5b);
  const step = 0.3;
  for (let i = 1; i * step < MAT.w - 0.05; i++) {
    const x = -MAT.w / 2 + i * step;
    b.box(i % 5 ? 0.012 : 0.02, 0.002, MAT.d - 0.3, x, MAT.top + 0.001, MAT.z - 0.1, line(i % 5 === 0), false);
  }
  for (let j = 1; j * step < MAT.d - 0.35; j++) {
    const z = MAT.z - MAT.d / 2 + j * step;
    b.box(MAT.w - 0.1, 0.002, j % 5 ? 0.012 : 0.02, 0, MAT.top + 0.001, z, line(j % 5 === 0), false);
  }
  b.box(MAT.w, 0.003, 0.18, 0, MAT.top + 0.0015, MAT.z + MAT.d / 2 - 0.09, 0x15493b, false); // ruler strip
  for (let i = 0; i <= 20; i++) {
    const x = -MAT.w / 2 + 0.15 + i * ((MAT.w - 0.3) / 20);
    b.box(0.014, 0.003, i % 5 ? 0.06 : 0.11, x, MAT.top + 0.003, MAT.z + MAT.d / 2 - 0.09 - (i % 5 ? 0.03 : 0.0), 0xe1f5ee, false);
  }
  return { name: 'mat', ...b, variants: {} };
}

const FILM: DioramaDef = {
  name: 'film',
  desk: { halfW: 3.1, z0: -2.6, z1: 2.9 },
  look: new THREE.Vector3(0, 0.2, 0.15),
  frame: [-2.7, 2.7].flatMap((x) => [0, 1.0].flatMap((y) => [-2.0, 2.25].map((z) => new THREE.Vector3(x, y, z)))),
  models: [STILL_CAMERA, CINEMA_CAMERA, DRONE, PLASMA_LIGHT, TELEPHOTO],
  build({ bakeStatic, solid, add, addModel }) {
    bakeStatic(mat(T_WORLD));
    solid(MAT.w / 2, MAT.top / 2, MAT.d / 2, new THREE.Vector3(0, MAT.top / 2, MAT.z));
    const y = MAT.top;
    // KEV-421: two rows of three, tall and low pieces alternating so neither side or row is
    // heavier. Back: plasma light, drone, still camera. Front: cinema camera, slate, telephoto.
    // Three columns shared by both rows, every piece squared to the mat (no yaw).
    const COL = [-1.75, 0, 1.75];
    addModel(PLASMA_LIGHT, 3.0, COL[0], BACK, y);
    addModel(DRONE, 4.1, COL[1], BACK, y);
    addModel(STILL_CAMERA, 6.4, COL[2], BACK, y); // same scale as the telephoto, so the two are true to life side by side
    addModel(CINEMA_CAMERA, 2.75, COL[0], FRONT, y, Math.PI / 2); // lens to the right, as before
    add(slate, 2.0, COL[1], FRONT, {}, y);
    addModel(TELEPHOTO, 6.4, COL[2], FRONT, y, -Math.PI / 2); // glass to the left, so its switches face us
  },
};

export type Film = Diorama;
export const startFilm = (canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}) => startDiorama(canvas, FILM, opts);
