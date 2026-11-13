// Film production chapter diorama (KEV-416): Kevan's camera and lighting gear knolled on a
// cutting mat, in two squared-up rows. Back: high-speed camera in its blast box (Vector Launch),
// studio camera on its pedestal (KPBS), helicopter gimbal ball (live news). Front: plasma light
// (Hive), cinema camera and telephoto lens from the hero pile. Motion lives in diorama.ts.
import * as THREE from 'three';
import { builder, cinemaCamera, telephoto, type Kind } from './pile';
import { blastBox, gimbalBall, plasmaLight, studioCamera } from './film-parts';
import { T_WORLD, startDiorama, type Diorama, type DioramaDef } from './diorama';

const MAT = { w: 5.7, d: 3.7, top: 0.03, z: 0.05 };
const BACK = -0.95, FRONT = 1.05; // row lines (world z)
const COL = [-1.95, 0, 1.95];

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
  desk: { halfW: 3.1, z0: -1.95, z1: 2.3, color: 0x0b4a3d },
  look: new THREE.Vector3(0, 0.25, 0.15),
  frame: [
    ...[-2.75, 2.75].flatMap((x) => [0, 1.0].flatMap((y) => [-1.45, 1.8].map((z) => new THREE.Vector3(x, y, z)))),
    new THREE.Vector3(0, 1.8, BACK - 0.4), // top of the studio camera's viewfinder
  ],
  build({ bakeStatic, solid, add }) {
    bakeStatic(mat(T_WORLD));
    solid(MAT.w / 2, MAT.top / 2, MAT.d / 2, new THREE.Vector3(0, MAT.top / 2, MAT.z));
    const y = MAT.top;
    // Back row: the tall pieces.
    add(blastBox, 1.6, COL[0], BACK, { box: 0x7d8794 }, y);
    add(studioCamera, 1.1, COL[1], BACK - 0.1, { ped: 0x5c6b78, body: 0x3a3d44 }, y);
    add(gimbalBall, 1.55, COL[2], BACK, { shell: 0xeeeeea }, y);
    // Front row: the low pieces, lenses pointing right like a knolled kit.
    add(plasmaLight, 1.55, COL[0], FRONT, { body: 0xf26b5b, accent: 0x2bb3a3 }, y);
    add(cinemaCamera, 1.2, COL[1] - 0.15, FRONT, { body: 0x3a3d44, mag: 0x24252b, accent: 0x3d7be0 }, y);
    add(telephoto, 1.55, COL[2], FRONT, { body: 0xf4f3ef, accent: 0xf26b5b }, y);
  },
};

export type Film = Diorama;
export const startFilm = (canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}) => startDiorama(canvas, FILM, opts);
