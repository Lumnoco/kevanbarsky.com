// Film production chapter diorama (KEV-416): Kevan's camera and lighting gear knolled on a
// cutting mat, in two squared-up rows. Back: plasma light (Hive), camera drone, medium-format
// still camera. Front: cinema camera, slate, telephoto lens. Motion lives in diorama.ts.
import * as THREE from 'three';
import { CINEMA_CAMERA, CUTTING_MAT, DRONE, PLASMA_LIGHT, SLATE, STILL_CAMERA, TELEPHOTO } from './models';
import { startDiorama, type Diorama, type DioramaDef } from './diorama';

const MAT = { w: 5.6, d: 4.7, top: 0.018, z: 0.1, scale: 5 }; // the model is 1.12 x 0.94 m
const BACK = -0.95, FRONT = 1.65; // row lines (world z)

const FILM: DioramaDef = {
  name: 'film',
  desk: { halfW: 3.1, z0: -2.6, z1: 2.9 },
  look: new THREE.Vector3(0, 0.2, 0.15),
  frame: [-2.7, 2.7].flatMap((x) => [0, 1.0].flatMap((y) => [-2.0, 2.25].map((z) => new THREE.Vector3(x, y, z)))),
  models: [STILL_CAMERA, CINEMA_CAMERA, DRONE, PLASMA_LIGHT, TELEPHOTO, SLATE, CUTTING_MAT],
  build({ solid, addModel, addScenery }) {
    addScenery(CUTTING_MAT, MAT.scale, 0, MAT.z);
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
    addModel(SLATE, 4.6, COL[1], FRONT + 0.44, y); // its origin is the board's front edge
    addModel(TELEPHOTO, 6.4, COL[2], FRONT, y, -Math.PI / 2); // glass to the left, so its switches face us
  },
};

export type Film = Diorama;
export const startFilm = (canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}) => startDiorama(canvas, FILM, opts);
