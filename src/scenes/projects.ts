// Personal projects chapter diorama (KEV-416): things Kevan builds on his own time, knolled on a
// sheet of kraft pattern paper (a nod to the bag pattern designer). Back: a studio monitor (home
// audio), a MYOG zip pouch, the bike computer lying flat. Front: espresso portafilter, Raspberry Pi
// board, fabric shears. Motion lives in diorama.ts.
import * as THREE from 'three';
import { builder, piBoard, portafilter, type Kind } from './pile';
import { bag, bikeComputerFlat, scissors, speaker } from './projects-parts';
import { T_WORLD, startDiorama, type Diorama, type DioramaDef } from './diorama';

const SHEET = { w: 5.7, d: 3.7, top: 0.02, z: 0.05 };
const BACK = -0.95, FRONT = 1.05; // row lines (world z)

/** Kraft pattern paper: a pattern piece drawn in dashed seam lines inside a solid cut line, with notches. */
function sheet(t: number): Kind {
  const b = builder(t);
  b.box(SHEET.w, SHEET.top, SHEET.d, 0, SHEET.top / 2, SHEET.z, 0xc4a27a);
  const y = SHEET.top + 0.001, INKL = 0x5a4430, SEAM = 0x8a6a4a;
  // Cut line round a big pattern piece (the bag's panel), and a dashed seam line inset from it.
  const rect = (hw: number, hd: number, color: number, dash: number | null, wid: number) => {
    const edge = (len: number, horiz: boolean, cx: number, cz: number) => {
      if (dash === null) { b.box(horiz ? len : wid, 0.002, horiz ? wid : len, cx, y, cz, color, false); return; }
      const n = Math.floor(len / (dash * 2));
      for (let i = 0; i < n; i++) {
        const o = -len / 2 + dash * (2 * i + 1);
        b.box(horiz ? dash : wid, 0.002, horiz ? wid : dash, cx + (horiz ? o : 0), y, cz + (horiz ? 0 : o), color, false);
      }
    };
    edge(2 * hw, true, 0, SHEET.z - hd); edge(2 * hw, true, 0, SHEET.z + hd);
    edge(2 * hd, false, -hw, SHEET.z); edge(2 * hd, false, hw, SHEET.z);
  };
  rect(2.6, 1.6, INKL, null, 0.02);
  rect(2.45, 1.45, SEAM, 0.08, 0.014);
  // Notches on the cut line, and a grainline arrow down the middle.
  for (const x of [-1.3, 0, 1.3]) for (const s of [-1, 1]) b.box(0.02, 0.003, 0.12, x, y + 0.001, SHEET.z + s * 1.55, INKL, false);
  b.box(0.018, 0.003, 0.9, 2.2, y + 0.001, SHEET.z, INKL, false);
  for (const s of [-1, 1]) b.boxR(0.018, 0.003, 0.12, 2.2 + s * 0.035, y + 0.001, SHEET.z - 0.42, new THREE.Euler(0, s * 0.6, 0), INKL);
  return { name: 'sheet', ...b, variants: {} };
}

const PROJECTS: DioramaDef = {
  name: 'projects',
  desk: { halfW: 3.1, z0: -1.95, z1: 2.3, color: 0x3a3a36 },
  look: new THREE.Vector3(0, 0.2, 0.15),
  frame: [-2.75, 2.75].flatMap((x) => [0, 1.0].flatMap((y) => [-1.45, 1.8].map((z) => new THREE.Vector3(x, y, z)))),
  build({ bakeStatic, solid, add }) {
    bakeStatic(sheet(T_WORLD));
    solid(SHEET.w / 2, SHEET.top / 2, SHEET.d / 2, new THREE.Vector3(0, SHEET.top / 2, SHEET.z));
    const y = SHEET.top;
    // Back row: the taller pieces. Front row: the flat ones, pointing right like a knolled kit.
    add(speaker, 1.7, -1.85, BACK, { body: 0x2b2c34 }, y);
    add(bag, 1.8, 0.05, BACK, {}, y);
    add(bikeComputerFlat, 2.0, 1.85, BACK, { body: 0x2b2c34 }, y, -0.1);
    add(portafilter, 1.7, -2.15, FRONT, { handle: 0x9a6234 }, y);
    add(piBoard, 2.3, 0.15, FRONT, {}, y, 0.12);
    add(scissors, 1.6, 1.75, FRONT, {}, y);
  },
};

export type Projects = Diorama;
export const startProjects = (canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}) => startDiorama(canvas, PROJECTS, opts);
