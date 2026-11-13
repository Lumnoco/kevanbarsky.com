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
  b.cyl(0.035, 0.2, 0, TOP + 0.12, 0, STEEL); // spigot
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

export const FILM_KINDS = [studioCamera, plasmaLight];
