// Personal projects chapter diorama (KEV-416): things Kevan builds on his own time, knolled on a
// sheet of kraft pattern paper (a nod to the bag pattern designer). Back: a studio monitor (home
// audio), an industrial sewing machine, the bike computer lying flat. Front: espresso portafilter, Raspberry Pi
// board, fabric shears. Same desk, footprint and grid as Film (KEV-423). Motion lives in diorama.ts.
import * as THREE from 'three';
import { BIKE_COMPUTER, PATTERN_SHEET, PI_BOARD, PORTAFILTER, SEWING_MACHINE, SHEARS, SPEAKER } from './models';
import { startDiorama, type Diorama, type DioramaDef } from './diorama';

const SHEET = { w: 5.6, d: 4.7, top: 0.01, z: 0.1, scale: 5 }; // same footprint as Film's cutting mat; the model is 1.12 x 0.94 m
const BACK = -0.78, FRONT = 1.38; // rows pulled inward to use the sheet's centre (world z)

const PROJECTS: DioramaDef = {
  name: 'projects',
  desk: { halfW: 3.1, z0: -2.6, z1: 2.9 },
  look: new THREE.Vector3(0, 0.2, 0.15),
  frame: [-2.7, 2.7].flatMap((x) => [0, 1.0].flatMap((y) => [-2.0, 2.25].map((z) => new THREE.Vector3(x, y, z)))),
  models: [SPEAKER, SEWING_MACHINE, BIKE_COMPUTER, PORTAFILTER, PI_BOARD, SHEARS, PATTERN_SHEET],
  build({ solid, addModel, addScenery }) {
    addScenery(PATTERN_SHEET, SHEET.scale, 0, SHEET.z);
    solid(SHEET.w / 2, SHEET.top / 2, SHEET.d / 2, new THREE.Vector3(0, SHEET.top / 2, SHEET.z));
    const y = SHEET.top;
    // Same layout as Film: two rows of three on shared columns, every piece squared to the sheet
    // (no yaw). Scales are by eye, so small things read as well as big ones. The offsets centre
    // pieces whose origin is not their middle: the basket, the shears' pivot, front edges.
    const COL = [-1.75, 0, 1.75];
    addModel(SPEAKER, 4.3, COL[0], BACK, y);
    addModel(SEWING_MACHINE, 4.3, COL[1], BACK, y); // same scale as the speaker, so the two are true to size
    addModel(BIKE_COMPUTER, 9.6, COL[2], BACK + 0.56, y);
    addModel(PORTAFILTER, 6.4, COL[0] - 0.5, FRONT, y);
    addModel(PI_BOARD, 14, COL[1] - 0.55, FRONT + 0.39, y);
    addModel(SHEARS, 5.4, COL[2] + 0.09, FRONT - 0.13, y);
  },
};

export type Projects = Diorama;
export const startProjects = (canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}) => startDiorama(canvas, PROJECTS, opts);
