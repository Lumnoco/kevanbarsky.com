// Technology development chapter diorama (KEV-416): "the PM as the hub". The kanban board (three
// lanes of index cards and sticky pads, dry-erase markers in a tray along the front, our homage
// bunny in the middle lane) fills the middle of a desk, with the team's tools in a row above and below:
// terminal (engineering), clipboard (QA), laser scanner (capture), split-screen monitor (sales demo), phone
// and VR headset. Motion and drawing live in diorama.ts.
import * as THREE from 'three';
import {
  BLACK, BLUE, CORAL, MUSTARD, TEAL, builder, bunny, indexCard, marker, stickyNote, type Kind,
} from './pile';
import { CLIPBOARD, HEADSET, MONITOR, PHONE, SCANNER, TERMINAL } from './models';
import { T_WORLD, startDiorama, type Diorama, type DioramaDef } from './diorama';

// The kanban board, laid out in its own units (top at y = 0, +z toward the viewer), then
// scaled by the layout's board scale and set on the desk.
const OS = 1.3; // card, pad and marker scale on the board (board units)
const LANE_X = [-1.36, 0, 1.36];
const ROW_Z = [-0.88, -0.18, 0.52];
const HEADER_Z = -1.36;
const TRAY_Z = 1.22;
const TRAY_TOP = 0.04;

/** The kanban board (board units): lanes with coloured header strips, and the marker tray. */
function board(t: number): Kind {
  const b = builder(t);
  b.box(4.3, 0.12, 3.5, 0, -0.06, -0.02, 0x1d4436);
  [CORAL, MUSTARD, TEAL].forEach((col, i) => {
    b.box(1.2, 0.008, 2.5, LANE_X[i], 0.004, -0.36, 0x2a5a48, false);
    b.box(1.1, 0.03, 0.2, LANE_X[i], 0.015, HEADER_Z, col);
  });
  b.box(3.5, 0.04, 0.5, 0, TRAY_TOP / 2, TRAY_Z, 0x6b7f76);
  b.box(3.5, 0.12, 0.05, 0, 0.06, TRAY_Z - 0.25, 0x7d9188);
  b.box(3.5, 0.12, 0.05, 0, 0.06, TRAY_Z + 0.25, 0x7d9188);
  b.box(0.05, 0.12, 0.5, -1.75, 0.06, TRAY_Z, 0x7d9188);
  b.box(0.05, 0.12, 0.5, 1.75, 0.06, TRAY_Z, 0x7d9188);
  return { name: 'board', ...b, variants: {} };
}

type Tool = 'terminal' | 'vr' | 'clipboard' | 'monitor' | 'scanner' | 'phone';
interface Layout {
  /** Board scale (board units to world units). */
  bs: number;
  desk: DioramaDef['desk'];
  /** Corners the camera keeps in view: x half-width, back and front z. */
  fx: number; fz0: number; fz1: number;
  /** Tool size multiplier (1 = original). */
  ts?: number;
  /** Each tool's world position (x, z) and yaw. */
  tools: Record<Tool, [number, number, number]>;
}
// KEV-420: a big board with the tools in a row above it and a row below, to fill the
// near-square panel. (The original put a small board between two columns of tools.)
const LAYOUT: Layout = {
  bs: 1.0, ts: 1.35, desk: { halfW: 3.0, z0: -3.7, z1: 3.7 }, fx: 2.55, fz0: -3.15, fz1: 3.3,
  tools: { terminal: [-1.85, -2.75, 0.15], vr: [0.05, -2.75, 0], monitor: [1.9, -2.75, -0.15], clipboard: [-1.85, 2.85, 0.1], scanner: [0.05, 2.8, 0], phone: [1.9, 2.8, -0.15] },
};

function makeHub(L: Layout): DioramaDef {
  const BS = L.bs;
  const LIFT = 0.12 * BS; // board thickness: its top sits this far above the desk
  const W = (x: number, y: number, z: number) => new THREE.Vector3(x * BS, LIFT + y * BS, z * BS);
  return {
    name: 'hub',
    desk: L.desk,
    look: new THREE.Vector3(0, 0, 0.1),
    frame: [-L.fx, L.fx].flatMap((x) => [0, 0.9].flatMap((y) => [L.fz0, L.fz1].map((z) => new THREE.Vector3(x, y, z)))),
    models: [TERMINAL, HEADSET, MONITOR, CLIPBOARD, SCANNER, PHONE],
    build({ scene, bakeStatic, solid, add, addModel }) {
      // The tools stand on the bare desk, which is only the card's background: catch their shadows.
      const desk = new THREE.Mesh(new THREE.PlaneGeometry(12, 12).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ opacity: 0.28 }));
      desk.position.y = 0.002;
      desk.receiveShadow = true;
      scene.add(desk);
      const boardGroup = bakeStatic(board(T_WORLD / BS));
      boardGroup.scale.setScalar(BS);
      boardGroup.position.y = LIFT;
      solid(2.15 * BS, 0.06 * BS, 1.75 * BS, W(0, -0.06, -0.02));
      solid(1.75 * BS, (TRAY_TOP / 2) * BS, 0.25 * BS, W(0, TRAY_TOP / 2, TRAY_Z));
      solid(1.75 * BS, 0.06 * BS, 0.025 * BS, W(0, 0.06, TRAY_Z - 0.25));
      solid(1.75 * BS, 0.06 * BS, 0.025 * BS, W(0, 0.06, TRAY_Z + 0.25));

      // The board, as in v1: To do / Doing / Done in squared-up rows. The bunny takes Doing's last row.
      const lanes = [['card', 'note', 'card'], ['note', 'card'], ['card', 'note', 'card']];
      const cardAccents = [CORAL, BLUE, TEAL, CORAL, BLUE];
      const noteColors = [0xffe066, 0xff8fb1, 0x8ee3c8];
      let nc = 0, nn = 0;
      lanes.forEach((lane, li) => lane.forEach((item, ri) => {
        const isNote = item === 'note';
        const p = W(LANE_X[li] + (isNote ? -0.25 : 0), 0, ROW_Z[ri]);
        if (isNote) add(stickyNote, OS * BS, p.x, p.z, { note: noteColors[nn++ % noteColors.length] }, LIFT);
        else add(indexCard, OS * BS, p.x, p.z, { accent: cardAccents[nc++ % cardAccents.length] }, LIFT);
      }));
      { const p = W(0.05, 0, ROW_Z[2] + 0.02); add(bunny, 1.1 * BS, p.x, p.z, { fur: 0xece4d6 }, LIFT, -0.35); }
      // Dry-erase markers lined up in the tray.
      [BLUE, CORAL, BLACK].forEach((cap, i) => {
        const p = W((i - 1) * 1.08 + 0.05, 0, TRAY_Z);
        add(marker, OS * BS, p.x, p.z, { cap }, LIFT + TRAY_TOP * BS);
      });

      // The team's tools (world units).
      const T = L.tools;
      const k = L.ts ?? 1;
      addModel(TERMINAL, 2.6 * k, T.terminal[0], T.terminal[1], 0, T.terminal[2]); // engineering
      addModel(HEADSET, 4.5 * k, T.vr[0], T.vr[1], 0, T.vr[2]);
      addModel(CLIPBOARD, 2.6 * k, T.clipboard[0], T.clipboard[1], 0, T.clipboard[2]); // QA
      addModel(MONITOR, 1.95 * k, T.monitor[0], T.monitor[1], 0, T.monitor[2]); // sales demo
      addModel(SCANNER, 2.45 * k, T.scanner[0], T.scanner[1], 0, T.scanner[2]); // capture
      addModel(PHONE, 6.0 * k, T.phone[0], T.phone[1], 0, T.phone[2]);
    },
  };
}

const HUB = makeHub(LAYOUT);

export type Hub = Diorama;
export const startHub = (canvas: HTMLCanvasElement, opts: { reducedMotion?: boolean } = {}) => startDiorama(canvas, HUB, opts);
