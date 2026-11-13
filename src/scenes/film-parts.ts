// Film production chapter objects (KEV-416): Kevan's film and imaging jobs as generic
// "-style" gear of our own, built from primitives like the rest of the pile. No brand marks.
// Each stands upright on y = 0-ish; +z faces the viewer.
import * as THREE from 'three';
import { BLACK, CORAL, MUSTARD, STEEL, STEEL_DARK, TEAL, builder, type Kind } from './pile';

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

/** Rocket engine tests at Vector Launch: a high-speed camera in an armoured blast box. */
export function blastBox(t: number): Kind {
  const b = builder(t);
  b.box(0.6, 0.44, 0.62, 0, 0.26, 0, 'box');
  b.box(0.62, 0.04, 0.64, 0, 0.02, 0, GREY); // skid plate
  // Thick front window, framed and bolted, with the camera's lens looking out.
  b.box(0.46, 0.34, 0.04, 0, 0.27, 0.32, STEEL_DARK);
  b.box(0.36, 0.24, 0.02, 0, 0.27, 0.345, 0x14202a, false); // dark glass
  b.cyl(0.085, 0.01, 0, 0.27, 0.357, GREY, 'z', false); // lens barrel behind the glass
  b.cyl(0.06, 0.01, 0, 0.27, 0.36, GLASS, 'z', false);
  b.boxR(0.2, 0.025, 0.005, -0.07, 0.33, 0.362, new THREE.Euler(0, 0, 0.6), 0xbfe3ee, false); // glare streak
  for (const x of [-0.2, 0.2]) for (const y of [0.13, 0.41]) b.cyl(0.018, 0.02, x, y, 0.345, STEEL, 'z', false, 10);
  // Hazard band, lifting handles and a cable gland on the side.
  b.box(0.602, 0.05, 0.622, 0, 0.44, 0, MUSTARD, false);
  for (let i = 0; i < 5; i++) b.boxR(0.05, 0.052, 0.01, -0.22 + i * 0.11, 0.44, 0.312, new THREE.Euler(0, 0, 0.7), BLACK, false);
  for (const z of [-0.16, 0.16]) {
    b.box(0.03, 0.08, 0.03, -0.14, 0.52, z, GREY);
    b.box(0.03, 0.08, 0.03, 0.14, 0.52, z, GREY);
    b.box(0.31, 0.03, 0.03, 0, 0.57, z, GREY);
  }
  b.cyl(0.04, 0.06, 0.32, 0.18, -0.12, GREY, 'x');
  b.cbox(0.62, 0.5, 0.66, 0, 0.25, 0.01);
  return { name: 'blast box', ...b, variants: { box: [0x7d8794, 0x6f7a3f] } };
}

/** Live news from helicopters: a gyro-stabilised camera ball on its nose mount. */
export function gimbalBall(t: number): Kind {
  const b = builder(t);
  const R = 0.32;
  b.sphere(R, 0, R, 0, 'shell');
  b.ring(R + 0.002, 0.012, 0, R + 0.06, 0, 0xa7adb6); // seam where the turret turns
  // Two windows on the front: the main zoom lens and a smaller one beside it.
  b.cyl(0.16, 0.08, 0, R, R - 0.03, DARK, 'z');
  b.cyl(0.11, 0.01, 0, R, R + 0.015, GLASS, 'z', false);
  b.box(0.05, 0.05, 0.005, -0.04, R + 0.05, R + 0.022, 0xffffff, false); // glint
  b.cyl(0.05, 0.06, 0.2, R + 0.12, R - 0.1, DARK, 'z');
  b.cyl(0.032, 0.01, 0.2, R + 0.12, R - 0.065, 0x5dcaa5, 'z', false);
  // The neck and mounting plate that would bolt it to the helicopter's nose.
  b.cyl(0.12, 0.14, 0, 2 * R + 0.04, 0, GREY);
  b.box(0.4, 0.04, 0.4, 0, 2 * R + 0.12, 0, DARK);
  b.ccyl(R, 2 * R, 0, R, 0);
  b.cbox(0.4, 0.2, 0.4, 0, 2 * R + 0.06, 0);
  return { name: 'gimbal ball', ...b, variants: { shell: [0xeeeeea, 0x5c6b78] } };
}

/** A 1000 W plasma light for cinema at Hive: a finned head with barn doors, on a yoke over its ballast. */
export function plasmaLight(t: number): Kind {
  const b = builder(t);
  const Y = 0.52; // head centre height
  // Ballast box as the base, with a dial and a switch.
  b.box(0.46, 0.16, 0.32, 0, 0.08, 0, GREY);
  b.cyl(0.035, 0.02, -0.12, 0.08, 0.165, STEEL, 'z', false);
  b.box(0.05, 0.03, 0.01, 0.1, 0.08, 0.162, 'accent', false);
  b.cyl(0.04, 0.12, 0, 0.22, 0, STEEL_DARK); // stem
  // Yoke.
  b.box(0.48, 0.04, 0.06, 0, 0.28, 0, BLACK);
  for (const s of [-1, 1]) {
    b.box(0.04, 0.28, 0.06, s * 0.24, 0.4, 0, BLACK);
    b.cyl(0.045, 0.05, s * 0.275, Y, 0, STEEL, 'x'); // tilt lock knobs
  }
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
  b.cbox(0.46, 0.16, 0.32, 0, 0.08, 0);
  b.ccyl(0.21, 0.46, 0, Y, 0.02, 'z');
  return { name: 'plasma light', ...b, variants: { body: [CORAL, 0x3a3d44, TEAL], accent: [TEAL, CORAL] } };
}

export const FILM_KINDS = [studioCamera, blastBox, gimbalBall, plasmaLight];
