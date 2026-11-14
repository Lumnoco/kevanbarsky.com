// Film production chapter objects (KEV-416): Kevan's film and imaging jobs as generic
// "-style" gear of our own, built from primitives like the rest of the pile. No brand marks.
// Each stands upright on y = 0-ish; +z faces the viewer.
import * as THREE from 'three';
import { BLACK, CORAL, MUSTARD, STEEL, STEEL_DARK, TEAL, builder, type Kind } from './pile-parts';

const GLASS = 0x3d6fb8;
const DARK = 0x1e1f25;
const GREY = 0x2e3038;

/** TV production at KPBS: a studio broadcast camera with a box lens, on a pedestal. */
export function studioCamera(t: number): Kind {
  const b = builder(t);
  // Pedestal: a round skirt on three casters, a two-stage column and the steering ring.
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2 + Math.PI / 6;
    b.box(0.08, 0.07, 0.08, Math.sin(a) * 0.34, 0.035, Math.cos(a) * 0.34, DARK);
  }
  b.cyl(0.44, 0.12, 0, 0.13, 0, 'ped');
  b.cyl(0.11, 0.42, 0, 0.4, 0, 'ped');
  b.cyl(0.08, 0.36, 0, 0.78, 0, STEEL);
  b.ring(0.32, 0.024, 0, 0.62, 0, STEEL_DARK); // steering ring
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2;
    b.boxR(0.2, 0.02, 0.025, Math.sin(a) * 0.21, 0.62, Math.cos(a) * 0.21, new THREE.Euler(0, a + Math.PI / 2, 0), STEEL_DARK);
  }
  // Pan and tilt head.
  b.box(0.3, 0.1, 0.32, 0, 1.0, 0, GREY);
  // Camera: body, a big white box lens out front, and the viewfinder on top at the back.
  b.box(0.3, 0.3, 0.46, 0, 1.2, -0.06, 'body');
  b.box(0.36, 0.34, 0.44, 0, 1.22, 0.38, 0xe8e6df); // box lens
  b.box(0.37, 0.05, 0.1, 0, 1.22, 0.24, MUSTARD, false); // zoom band
  b.cyl(0.13, 0.05, 0, 1.22, 0.62, DARK, 'z'); // front ring
  b.cyl(0.1, 0.02, 0, 1.22, 0.65, GLASS, 'z', false);
  b.box(0.04, 0.04, 0.01, -0.04, 1.26, 0.66, 0xffffff, false); // glint
  b.box(0.26, 0.2, 0.26, 0, 1.47, -0.12, DARK); // viewfinder
  b.box(0.2, 0.14, 0.01, 0, 1.47, -0.255, 0x16263d, false); // its screen, facing the operator
  b.box(0.05, 0.03, 0.03, 0.08, 1.585, -0.02, CORAL, false); // tally light
  // Pan bars, back and down from the head.
  for (const s of [-1, 1]) b.boxR(0.04, 0.04, 0.5, s * 0.17, 0.92, -0.38, new THREE.Euler(-0.4, s * 0.25, 0), BLACK, true);
  b.ccyl(0.44, 0.19, 0, 0.095, 0);
  b.ccyl(0.11, 0.8, 0, 0.55, 0);
  b.cbox(0.36, 0.62, 0.9, 0, 1.25, 0.15);
  return { name: 'studio camera', ...b, variants: { ped: [0x5c6b78, 0x45474f], body: [0x3a3d44, 0x5c6b78] } };
}

/** A 1000 W plasma light for cinema at Hive: a finned head with barn doors, hung from a yoke with a stand spigot on top. */
export function plasmaLight(t: number): Kind {
  const b = builder(t);
  const Y = 0.34; // head centre height (it rests on its lower barn door)
  const TOP = Y + 0.3; // yoke crossbar
  // Yoke over the head: arms down to the tilt locks, and the spigot that drops into a light stand.
  b.box(0.52, 0.045, 0.07, 0, TOP, 0, BLACK);
  for (const s of [-1, 1]) {
    b.box(0.045, 0.32, 0.07, s * 0.24, Y + 0.15, 0, BLACK);
    b.cyl(0.045, 0.05, s * 0.285, Y, 0, STEEL, 'x'); // tilt lock knobs
  }
  b.cyl(0.035, 0.2, 0, TOP + 0.122, 0, STEEL); // spigot (its base clears the collar's, no z-fight)
  b.cyl(0.05, 0.03, 0, TOP + 0.035, 0, STEEL_DARK); // its collar
  // Head: a drum with cooling fins at the back and a bright plasma lens up front.
  b.cyl(0.19, 0.4, 0, Y, -0.02, 'body', 'z');
  for (let i = 0; i < 4; i++) b.cyl(0.205, 0.02, 0, Y, -0.2 + i * 0.05, GREY, 'z', false);
  b.cyl(0.21, 0.05, 0, Y, 0.19, BLACK, 'z'); // bezel
  b.cyl(0.16, 0.01, 0, Y, 0.218, 0xfff1c2, 'z', false); // the light
  b.cyl(0.07, 0.012, 0, Y, 0.22, 0xffffff, 'z', false);
  // Barn doors, opened out.
  b.boxR(0.36, 0.012, 0.16, 0, Y + 0.24, 0.27, new THREE.Euler(-0.5, 0, 0), BLACK, true);
  b.boxR(0.36, 0.012, 0.16, 0, Y - 0.24, 0.27, new THREE.Euler(0.5, 0, 0), BLACK, true);
  b.boxR(0.012, 0.3, 0.13, -0.24, Y, 0.26, new THREE.Euler(0, 0.5, 0), BLACK, true);
  b.boxR(0.012, 0.3, 0.13, 0.24, Y, 0.26, new THREE.Euler(0, -0.5, 0), BLACK, true);
  b.ccyl(0.21, 0.46, 0, Y, 0.02, 'z');
  b.cbox(0.36, 0.08, 0.16, 0, Y - 0.27, 0.27); // lower barn door: its lowest point
  b.cbox(0.52, 0.32, 0.07, 0, Y + 0.16, 0);
  b.ccyl(0.035, 0.2, 0, TOP + 0.12, 0);
  return { name: 'plasma light', ...b, variants: { body: [CORAL, 0x3a3d44, TEAL] } };
}

/**
 * A timecode clapperboard lying face up, closed. The two sticks sit side by side along the top
 * edge; their stripes slant opposite ways, so with the clapper shut they line up into chevrons
 * across the seam (the visual sync mark for the clap). Below: a hinge block, a black timecode
 * strip, and a white board ruled into roll/scene/take, prod, dir/DoP and note/date boxes.
 */
export function slate(t: number): Kind {
  const b = builder(t);
  const W = 0.66, D = 0.5; // board width (x) and depth (z, toward the viewer)
  const ST = 0.042, SD = 0.075; // stick thickness and depth
  const INKL = 0x16171c, FACE = 0xf4f3ef, BOARD = 0x2b2c34;
  const top = 0.03; // board top
  const fy = top + 0.002; // white face
  // Board: dark body, white face inset so a dark frame shows round it.
  b.box(W, top, D, 0, top / 2, 0, BOARD);
  b.box(W - 0.026, 0.004, D - 0.026, 0, fy, 0, FACE, false);
  // Timecode strip with 8 seven-segment digits in pairs.
  const tz0 = -D / 2 + 0.025, tz1 = tz0 + 0.1, tzc = (tz0 + tz1) / 2;
  b.box(W - 0.05, 0.004, tz1 - tz0, 0, fy + 0.003, tzc, INKL, false);
  const LED = 0xd5dbe4, ly = fy + 0.0055, sw = 0.007, dw = 0.042, dh = 0.066;
  const digit = (cx: number) => {
    for (const z of [-dh / 2, 0, dh / 2]) b.box(dw - sw, 0.002, sw, cx, ly, tzc + z, LED, false); // across
    for (const x of [-dw / 2, dw / 2]) for (const z of [-dh / 4, dh / 4]) b.box(sw, 0.002, dh / 2 - sw, cx + x, ly, tzc + z, LED, false); // down
  };
  const pairW = 2 * dw + 0.018, colon = 0.03;
  const total = 4 * pairW + 3 * colon;
  for (let p = 0; p < 4; p++) {
    const x0 = -total / 2 + p * (pairW + colon);
    digit(x0 + dw / 2);
    digit(x0 + dw * 1.5 + 0.018);
    if (p < 3) for (const z of [-0.016, 0.016]) b.box(0.008, 0.002, 0.008, x0 + pairW + colon / 2, ly, tzc + z, LED, false);
  }
  // Ruled boxes on the white part, each with a short label dash in its corner.
  const gz0 = tz1 + 0.012, gz1 = D / 2 - 0.02, gx0 = -W / 2 + 0.02, gx1 = W / 2 - 0.02;
  const rows = [gz0, gz0 + 0.085, gz0 + 0.155, gz0 + 0.235, gz1];
  const line = (w: number, d: number, x: number, z: number) => b.box(w, 0.002, d, x, fy + 0.003, z, INKL, false);
  for (const z of rows.slice(1, -1)) line(gx1 - gx0, 0.006, 0, z);
  const cells: [number, number, number][] = []; // x0, x1, row
  const third = (gx1 - gx0) / 3;
  line(0.006, rows[1] - rows[0], gx0 + third, (rows[0] + rows[1]) / 2);
  line(0.006, rows[1] - rows[0], gx0 + 2 * third, (rows[0] + rows[1]) / 2);
  cells.push([gx0, gx0 + third, 0], [gx0 + third, gx0 + 2 * third, 0], [gx0 + 2 * third, gx1, 0], [gx0, gx1, 1]);
  const mid = 0.05;
  for (const r of [2, 3]) {
    line(0.006, rows[r + 1] - rows[r], mid, (rows[r] + rows[r + 1]) / 2);
    cells.push([gx0, mid, r], [mid, gx1, r]);
  }
  for (const [x0, , r] of cells) line(0.05, 0.012, x0 + 0.04, rows[r] + 0.02);
  // Clapper sticks behind the board: the fixed one against it, the hinged one behind that, shut.
  const zL = -D / 2 - SD / 2, zU = -D / 2 - SD * 1.5;
  const HB = 0.1; // hinge block width
  const sx0 = -W / 2 + HB, sx1 = W / 2;
  for (const z of [zL, zU]) b.box(sx1 - sx0, ST, SD, (sx0 + sx1) / 2, ST / 2, z, 0x3a3d44);
  b.box(HB, ST + 0.006, SD * 2, -W / 2 + HB / 2, (ST + 0.006) / 2, (zL + zU) / 2, 0x6b6e76);
  for (const x of [-W / 2 + 0.03, -W / 2 + HB - 0.03]) for (const z of [zL, zU]) b.cyl(0.011, 0.006, x, ST + 0.007, z, 0x2b2c34, 'y', false, 10);
  // Chevrons: colour chips, then a black-to-white grey scale. Slant opposite ways on the two
  // sticks so each stripe meets its partner exactly at the seam.
  const chips = [0x2fbf4f, 0xf5e04a, 0x2f8ff0, 0xe8333a, 0x16171c, 0x55585f, 0x868991, 0xb3b6bc, 0xdcdde0, 0xffffff];
  const slant = 0.5, n = chips.length, pitch = (sx1 - sx0 - 0.02) / n;
  const len = (SD - 0.012) / Math.cos(slant);
  chips.forEach((col, i) => {
    const xc = sx0 + 0.01 + pitch * (i + 0.5) - (Math.tan(slant) * SD) / 2; // centre so the seam crossing is shared
    b.boxR(pitch * 0.78, 0.003, len, xc, ST + 0.0015, zU, new THREE.Euler(0, slant, 0), col, false);
    b.boxR(pitch * 0.78, 0.003, len, xc, ST + 0.0015, zL, new THREE.Euler(0, -slant, 0), col, false);
  });
  b.cbox(W, top, D, 0, top / 2, 0);
  b.cbox(W, ST + 0.006, SD * 2, 0, (ST + 0.006) / 2, (zL + zU) / 2);
  return { name: 'slate', ...b, variants: {} };
}

export const FILM_KINDS = [studioCamera, plasmaLight, slate];
