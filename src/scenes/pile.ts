// "The pile" (KEV-416): an invisible glass box that fills up with cel-shaded objects from
// Kevan's life when the page loads. Everything is built from three.js primitives and drawn
// with instancing (one draw call per part, for all copies). Rapier does the physics; bodies
// fall asleep once the pile settles, and the runtime stops drawing until someone pokes it.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import type { HeroScene, SceneOptions } from './types';

const INK = 0x1b1b24;

// Colour trial: ?colors=mono turns the pile black-and-white with a few palette-coloured objects.
const MONO = typeof location !== 'undefined' && new URLSearchParams(location.search).get('colors') === 'mono';
const MONO_ACCENT_SHARE = 0.07;
const MONO_PALETTE = [0xef9f27, 0xed93b1, 0x85b7eb]; // golden hour orange and pink, midday blue
const GREYS = [0x24252b, 0x5c5e66, 0xbfc2c8, 0xf4f3ef];
/** Map a colour to one of four greys by brightness, so parts stay distinct but colourless. */
function toGrey(hex: number) {
  const r = (hex >> 16) & 255, g = (hex >> 8) & 255, b = hex & 255;
  const lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  return GREYS[Math.min(GREYS.length - 1, Math.floor(lum * GREYS.length))];
}
const FOV_HALF = THREE.MathUtils.degToRad(16); // the runtime's camera has a 32° fov
const DIST = 11; // camera distance from the middle of the box
const HALF_D = 1.2; // half depth of the box (deep enough for the larger objects to lie flat)
const GRAVITY = 22;

// ---------------------------------------------------------------- parts and shapes

type Color = number | string; // a fixed colour, or a key picked once per object
interface Part {
  geo: THREE.BufferGeometry;
  /** The same primitive made thicker, drawn back-faces only in black: the ink outline. */
  shell: THREE.BufferGeometry | null;
  matrix: THREE.Matrix4;
  color: Color;
}
type ColliderDef =
  | { kind: 'box'; half: [number, number, number]; pos: [number, number, number] }
  | { kind: 'cyl'; r: number; halfH: number; pos: [number, number, number]; axis: 'x' | 'y' | 'z' };
interface Kind {
  name: string;
  parts: Part[];
  colliders: ColliderDef[];
  variants: Record<string, number[]>;
}

const AXIS_ROT = { x: new THREE.Euler(0, 0, Math.PI / 2), y: new THREE.Euler(), z: new THREE.Euler(Math.PI / 2, 0, 0) };

/** Builds the parts of one object type. `t` is the outline thickness in local units. */
function builder(t: number) {
  const parts: Part[] = [];
  const colliders: ColliderDef[] = [];
  const place = (x: number, y: number, z: number, rot: THREE.Euler) =>
    new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(rot), new THREE.Vector3(1, 1, 1));
  return {
    parts,
    colliders,
    box(w: number, h: number, d: number, x: number, y: number, z: number, color: Color, outline = true) {
      parts.push({
        geo: new THREE.BoxGeometry(w, h, d),
        shell: outline ? new THREE.BoxGeometry(w + 2 * t, h + 2 * t, d + 2 * t) : null,
        matrix: place(x, y, z, AXIS_ROT.y),
        color,
      });
    },
    cyl(r: number, h: number, x: number, y: number, z: number, color: Color, axis: 'x' | 'y' | 'z' = 'y', outline = true, seg = 20) {
      parts.push({
        geo: new THREE.CylinderGeometry(r, r, h, seg),
        shell: outline ? new THREE.CylinderGeometry(r + t, r + t, h + 2 * t, seg) : null,
        matrix: place(x, y, z, AXIS_ROT[axis]),
        color,
      });
    },
    /** Torus lying flat (ring around the y axis). A fatter tube is the same as pushing along normals. */
    ring(R: number, r: number, x: number, y: number, z: number, color: Color) {
      parts.push({
        geo: new THREE.TorusGeometry(R, r, 8, 28),
        shell: new THREE.TorusGeometry(R, r + t, 8, 28),
        matrix: place(x, y, z, new THREE.Euler(Math.PI / 2, 0, 0)),
        color,
      });
    },
    cbox(w: number, h: number, d: number, x = 0, y = 0, z = 0) {
      colliders.push({ kind: 'box', half: [w / 2, h / 2, d / 2], pos: [x, y, z] });
    },
    ccyl(r: number, h: number, x = 0, y = 0, z = 0, axis: 'x' | 'y' | 'z' = 'y') {
      colliders.push({ kind: 'cyl', r, halfH: h / 2, pos: [x, y, z], axis });
    },
  };
}

const STEEL = 0xc9d1dc;
const STEEL_DARK = 0x9aa4b2;
const BLACK = 0x2b2c34;
const CORAL = 0xf26b5b;
const MUSTARD = 0xf2b33d;
const TEAL = 0x2bb3a3;
const BLUE = 0x3d7be0;

function portafilter(t: number): Kind {
  const b = builder(t);
  b.cyl(0.3, 0.14, 0, 0, 0, STEEL);
  b.cyl(0.255, 0.02, 0, 0.07, 0, 0x5b3a29, 'y', false); // the coffee puck
  b.ring(0.3, 0.026, 0, 0.07, 0, STEEL_DARK);
  b.box(0.08, 0.04, 0.12, 0, 0.05, 0.33, STEEL_DARK); // bayonet ears
  b.box(0.08, 0.04, 0.12, 0, 0.05, -0.33, STEEL_DARK);
  b.box(0.12, 0.08, 0.12, 0, -0.11, 0, STEEL); // spout
  b.cyl(0.05, 0.18, 0.37, 0, 0, STEEL, 'x');
  b.cyl(0.068, 0.5, 0.7, -0.01, 0, 'handle', 'x');
  b.cyl(0.074, 0.04, 0.96, -0.01, 0, STEEL, 'x');
  b.ccyl(0.32, 0.18);
  b.ccyl(0.075, 0.7, 0.65, -0.01, 0, 'x');
  return { name: 'portafilter', ...b, variants: { handle: [0x9a6234, 0x7a4a26, BLACK, CORAL, TEAL] } };
}

function filmReel(t: number): Kind {
  const b = builder(t);
  b.cyl(0.43, 0.026, 0, 0.072, 0, 'reel', 'y', true, 28);
  b.cyl(0.43, 0.026, 0, -0.072, 0, 'reel', 'y', true, 28);
  b.cyl(0.33, 0.12, 0, 0, 0, 0x3a2e2a, 'y', true, 28); // wound film
  b.cyl(0.085, 0.19, 0, 0, 0, 0xe8ecf1);
  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * Math.PI * 2;
    const x = Math.cos(a) * 0.24;
    const z = Math.sin(a) * 0.24;
    b.cyl(0.07, 0.008, x, 0.087, z, 0x24242c, 'y', false, 14); // holes in the flanges
    b.cyl(0.07, 0.008, x, -0.087, z, 0x24242c, 'y', false, 14);
  }
  b.ccyl(0.43, 0.17);
  return { name: 'film reel', ...b, variants: { reel: [STEEL, STEEL, 0xe5484d, BLUE, MUSTARD] } };
}

function dslr(t: number): Kind {
  const b = builder(t);
  b.box(0.64, 0.42, 0.26, 0, 0, 0, 'body');
  b.box(0.15, 0.38, 0.1, -0.24, -0.01, 0.17, 0x1e1f25); // grip
  b.box(0.22, 0.13, 0.2, 0.04, 0.26, -0.01, 'body'); // prism hump
  b.cyl(0.15, 0.22, 0.04, -0.02, 0.24, 0x1e1f25, 'z');
  b.cyl(0.162, 0.07, 0.04, -0.02, 0.27, 0x45474f, 'z'); // focus ring
  b.cyl(0.156, 0.03, 0.04, -0.02, 0.365, 'accent', 'z');
  b.cyl(0.11, 0.01, 0.04, -0.02, 0.382, 0x3d6fb8, 'z', false); // glass
  b.box(0.045, 0.045, 0.006, 0.0, 0.02, 0.388, 0xffffff, false); // glint
  b.cyl(0.035, 0.05, -0.22, 0.23, 0.05, 'accent');
  b.cyl(0.06, 0.05, 0.2, 0.235, -0.02, 0x45474f);
  b.cbox(0.64, 0.42, 0.26);
  b.cbox(0.22, 0.13, 0.2, 0.04, 0.26, -0.01);
  b.ccyl(0.162, 0.26, 0.04, -0.02, 0.25, 'z');
  return { name: 'dslr', ...b, variants: { body: [0x2e3038, 0x2e3038, 0xefe6d8], accent: [CORAL, MUSTARD, TEAL] } };
}

function stickyNote(t: number): Kind {
  const b = builder(t);
  b.box(0.42, 0.07, 0.42, 0, 0, 0, 'note');
  // A few scribbled lines on the top sheet.
  b.box(0.26, 0.004, 0.026, -0.03, 0.037, -0.1, 0x34343f, false);
  b.box(0.3, 0.004, 0.026, 0.0, 0.037, 0.0, 0x34343f, false);
  b.box(0.17, 0.004, 0.026, -0.07, 0.037, 0.1, 0x34343f, false);
  b.cbox(0.42, 0.07, 0.42);
  return { name: 'sticky note', ...b, variants: { note: [0xffe066, 0xffe066, 0xff8fb1, 0x8ee3c8, 0xffa552, 0x9cc9ff] } };
}

function piBoard(t: number): Kind {
  const b = builder(t);
  b.box(0.56, 0.03, 0.37, 0, 0, 0, 0x2e9e5b);
  b.box(0.15, 0.14, 0.12, 0.21, 0.085, -0.115, STEEL); // USB stacks
  b.box(0.15, 0.14, 0.12, 0.21, 0.085, 0.01, STEEL);
  b.box(0.15, 0.12, 0.11, 0.21, 0.075, 0.13, 0xdde3ea); // ethernet
  b.box(0.36, 0.07, 0.05, -0.07, 0.05, -0.155, 0x22222a); // GPIO header
  b.box(0.12, 0.022, 0.12, -0.05, 0.026, 0.04, STEEL_DARK); // SoC
  b.box(0.1, 0.02, 0.08, -0.2, 0.025, 0.06, 0x22222a); // RAM
  b.box(0.025, 0.012, 0.025, -0.25, 0.021, 0.15, 0xe5484d, false); // LED
  b.cbox(0.56, 0.03, 0.37);
  b.cbox(0.15, 0.14, 0.37, 0.21, 0.085, 0.0);
  b.cbox(0.36, 0.07, 0.05, -0.07, 0.05, -0.155);
  return { name: 'pi board', ...b, variants: {} };
}

// ---------------------------------------------------------------- more objects
// Nothing here rotates a part (the builder has no per-part rotation), so splayed things are
// faked with straight, offset pieces.

function drone(t: number): Kind {
  const b = builder(t);
  // Mavic-style folding drone, nose toward +z. Arms are straight offset bars (no rotation).
  b.box(0.2, 0.14, 0.2, 0, 0.02, -0.1, 'body'); // tall rear of the body
  b.box(0.18, 0.1, 0.24, 0, 0.0, 0.1, 'body'); // lower, tapering nose
  b.box(0.12, 0.07, 0.1, 0, -0.01, 0.24, 'body'); // nose tip
  b.box(0.3, 0.04, 0.07, 0.19, 0.02, 0.13, 0x9aa0aa); // front arms, reaching forward and out
  b.box(0.3, 0.04, 0.07, -0.19, 0.02, 0.13, 0x9aa0aa);
  b.box(0.26, 0.04, 0.07, 0.17, -0.03, -0.16, 0x9aa0aa); // rear arms, lower and back
  b.box(0.26, 0.04, 0.07, -0.17, -0.03, -0.16, 0x9aa0aa);
  b.cyl(0.05, 0.07, 0.32, 0.04, 0.2, 0x45474f); // motor caps
  b.cyl(0.05, 0.07, -0.32, 0.04, 0.2, 0x45474f);
  b.cyl(0.05, 0.07, 0.28, -0.01, -0.22, 0x45474f);
  b.cyl(0.05, 0.07, -0.28, -0.01, -0.22, 0x45474f);
  b.box(0.38, 0.03, 0.07, 0.32, 0.095, 0.2, 'prop'); // flat two-blade props
  b.box(0.38, 0.03, 0.07, -0.32, 0.095, 0.2, 'prop');
  b.box(0.07, 0.03, 0.38, 0.28, 0.045, -0.22, 'prop');
  b.box(0.07, 0.03, 0.38, -0.28, 0.045, -0.22, 'prop');
  b.box(0.1, 0.09, 0.1, 0, -0.085, 0.24, 0x1e1f25); // gimbal camera at the nose
  b.cyl(0.035, 0.04, 0, -0.085, 0.3, 0x3d6fb8, 'z');
  b.cbox(0.2, 0.14, 0.5, 0, 0.01, 0.0);
  b.cbox(0.78, 0.1, 0.38, 0, 0.03, 0.2);
  b.cbox(0.7, 0.1, 0.38, 0, 0.0, -0.22);
  b.cbox(0.1, 0.09, 0.14, 0, -0.085, 0.26);
  return { name: 'drone', ...b, variants: { body: [0xcfd2d8, 0xcfd2d8, 0xf4f3ef, 0x5c5e66], prop: [BLACK, BLACK, 0x45474f, CORAL] } };
}

function cinemaCamera(t: number): Kind {
  const b = builder(t);
  b.box(0.5, 0.3, 0.26, 0, 0, 0, 'body');
  b.cyl(0.13, 0.12, -0.14, 0.27, 0, 0x2e3038, 'z'); // film magazines, the Mickey ears
  b.cyl(0.13, 0.12, 0.14, 0.27, 0, 0x2e3038, 'z');
  b.cyl(0.05, 0.14, -0.14, 0.27, 0, 'accent', 'z');
  b.cyl(0.05, 0.14, 0.14, 0.27, 0, 'accent', 'z');
  b.cyl(0.1, 0.24, 0, 0, 0.25, 0x1e1f25, 'z'); // lens barrel
  b.cyl(0.108, 0.05, 0, 0, 0.3, 0x45474f, 'z'); // focus ring
  b.box(0.3, 0.26, 0.1, 0, 0, 0.42, 0x2e3038); // matte box
  b.box(0.2, 0.08, 0.14, 0, -0.19, -0.02, 0x45474f); // handle/baseplate
  b.cbox(0.5, 0.3, 0.26);
  b.cbox(0.42, 0.26, 0.14, 0, 0.27, 0);
  b.ccyl(0.11, 0.3, 0, 0, 0.3, 'z');
  b.cbox(0.3, 0.26, 0.1, 0, 0, 0.42);
  return { name: 'cinema camera', ...b, variants: { body: [0x2e3038, 0xefe6d8, 0x5c6b78], accent: [CORAL, MUSTARD, TEAL, STEEL] } };
}

function telephoto(t: number): Kind {
  const b = builder(t);
  // Lies along x: rear mount on the left, glass on the right.
  b.cyl(0.12, 0.1, -0.42, 0, 0, 0x1e1f25, 'x');
  b.cyl(0.15, 0.3, -0.22, 0, 0, 'body', 'x');
  b.cyl(0.156, 0.03, -0.02, 0, 0, 'accent', 'x');
  b.cyl(0.17, 0.25, 0.12, 0, 0, 'body', 'x');
  b.cyl(0.18, 0.1, 0.3, 0, 0, 0x1e1f25, 'x'); // focus ring
  b.cyl(0.21, 0.16, 0.43, 0, 0, 0x2e3038, 'x'); // lens hood
  b.cyl(0.15, 0.02, 0.52, 0, 0, 0x3d6fb8, 'x', false); // glass
  b.box(0.2, 0.07, 0.12, -0.12, -0.18, 0, 0x2e3038); // tripod foot
  b.ccyl(0.17, 0.9, 0.0, 0, 0, 'x');
  b.cbox(0.2, 0.07, 0.12, -0.12, -0.18, 0);
  return { name: 'telephoto lens', ...b, variants: { body: [0xf4f3ef, 0xf4f3ef, 0x2e3038], accent: [CORAL, MUSTARD, TEAL, BLUE] } };
}

function indexCard(t: number): Kind {
  const b = builder(t);
  b.box(0.62, 0.05, 0.4, 0, 0, 0, 0xfdfcf8);
  b.box(0.56, 0.006, 0.03, 0, 0.027, -0.14, 'accent', false); // coloured header line
  for (let i = 0; i < 4; i++) b.box(0.56, 0.006, 0.014, 0, 0.027, -0.07 + i * 0.07, 0x9ea3ad, false); // ruled lines
  b.cbox(0.62, 0.05, 0.4);
  return { name: 'index card', ...b, variants: { accent: [CORAL, MUSTARD, TEAL, BLUE] } };
}

function marker(t: number): Kind {
  const b = builder(t);
  b.cyl(0.06, 0.4, -0.1, 0, 0, 0xfdfcf8, 'x'); // body
  b.cyl(0.063, 0.14, -0.12, 0, 0, 'cap', 'x', false); // colour band
  b.cyl(0.07, 0.2, 0.2, 0, 0, 'cap', 'x'); // cap
  b.box(0.12, 0.03, 0.04, 0.2, 0.08, 0, 'cap'); // clip
  b.cyl(0.03, 0.08, -0.34, 0, 0, BLACK, 'x'); // tip
  b.ccyl(0.07, 0.68, -0.02, 0, 0, 'x');
  return { name: 'marker', ...b, variants: { cap: [CORAL, MUSTARD, TEAL, BLUE, BLACK] } };
}

function terminal(t: number): Kind {
  const b = builder(t);
  b.box(0.6, 0.46, 0.26, 0, 0.04, 0, 'shell');
  b.box(0.5, 0.34, 0.02, 0, 0.04, 0.131, 0x15171c, false); // dark screen face
  b.box(0.04, 0.04, 0.012, -0.2, 0.12, 0.145, 0x4be38a, false); // prompt
  b.box(0.2, 0.03, 0.012, -0.06, 0.12, 0.145, 0x4be38a, false); // text lines
  b.box(0.32, 0.03, 0.012, -0.01, 0.05, 0.145, 0xf4f3ef, false);
  b.box(0.16, 0.03, 0.012, -0.09, -0.02, 0.145, 0x4be38a, false);
  b.box(0.3, 0.06, 0.2, 0, -0.22, 0, 'shell'); // stand
  b.cbox(0.6, 0.46, 0.26, 0, 0.04, 0);
  b.cbox(0.3, 0.06, 0.2, 0, -0.22, 0);
  return { name: 'terminal', ...b, variants: { shell: [0xb9bcc4, 0xefe6d8, 0x5c5e66, TEAL, CORAL] } };
}

function bikeComputer(t: number): Kind {
  const b = builder(t);
  b.box(0.38, 0.56, 0.12, 0, 0, 0, 'body');
  b.box(0.3, 0.32, 0.02, 0, 0.07, 0.065, 0xcfe8d8, false); // screen
  b.box(0.18, 0.04, 0.012, -0.03, 0.14, 0.08, 0x2e3038, false); // readouts
  b.box(0.12, 0.04, 0.012, -0.06, 0.06, 0.08, 0x3d7be0, false);
  b.box(0.04, 0.09, 0.05, -0.21, -0.15, 0, 0x45474f); // side buttons
  b.box(0.04, 0.09, 0.05, 0.21, -0.15, 0, 0x45474f);
  b.box(0.2, 0.16, 0.05, 0, 0, -0.085, 0x45474f); // mount tab
  b.cbox(0.46, 0.56, 0.12);
  b.cbox(0.2, 0.16, 0.05, 0, 0, -0.085);
  return { name: 'bike computer', ...b, variants: { body: [BLACK, BLACK, CORAL, TEAL, BLUE] } };
}

function espressoMachine(t: number): Kind {
  const b = builder(t);
  b.box(0.6, 0.5, 0.3, 0, 0.1, -0.05, 'body');
  b.cyl(0.09, 0.1, 0, -0.01, 0.17, STEEL); // group head
  b.cyl(0.075, 0.06, 0, -0.08, 0.17, STEEL_DARK); // portafilter basket
  b.cyl(0.035, 0.2, 0, -0.08, 0.31, BLACK, 'z'); // handle
  b.box(0.5, 0.06, 0.28, 0, -0.18, 0.1, STEEL); // drip tray
  b.cyl(0.05, 0.05, -0.2, 0.22, 0.12, 'accent', 'z'); // knobs
  b.cyl(0.05, 0.05, 0.2, 0.22, 0.12, 'accent', 'z');
  b.cbox(0.6, 0.5, 0.3, 0, 0.1, -0.05);
  b.cbox(0.5, 0.1, 0.34, 0, -0.14, 0.12);
  return { name: 'espresso machine', ...b, variants: { body: [0xefe6d8, STEEL, CORAL, TEAL, BLACK], accent: [BLACK, CORAL, MUSTARD, STEEL] } };
}

// Fillers, about half the size of the rest.

function coffeeBean(t: number): Kind {
  const b = builder(t);
  b.cyl(0.07, 0.18, -0.062, 0, 0, 'bean', 'z', true, 14); // two squashed halves
  b.cyl(0.07, 0.18, 0.062, 0, 0, 'bean', 'z', true, 14);
  b.box(0.03, 0.03, 0.17, 0, 0.065, 0, 0x1a0f0a, false); // seam
  b.cbox(0.26, 0.14, 0.18);
  return { name: 'coffee bean', ...b, variants: { bean: [0x6b4128, 0x4a2c1c, 0x8a5a36] } };
}

function sdCard(t: number): Kind {
  const b = builder(t);
  b.box(0.2, 0.04, 0.28, 0, 0, 0, 'card');
  b.box(0.15, 0.012, 0.1, 0, 0.024, -0.04, 0xf4f3ef, false); // label
  b.box(0.15, 0.012, 0.05, 0, 0.024, 0.1, 0xe0b84a, false); // contacts
  b.box(0.04, 0.05, 0.04, 0.08, 0, -0.12, 0x2e3038, false); // the clipped corner, faked
  b.cbox(0.2, 0.04, 0.28);
  return { name: 'sd card', ...b, variants: { card: [BLACK, BLUE, CORAL, 0x5c5e66] } };
}

function filmCanister(t: number): Kind {
  const b = builder(t);
  b.cyl(0.1, 0.26, 0, 0, 0, 'can');
  b.cyl(0.103, 0.1, 0, 0, 0, 0xf4f3ef, 'y', false); // label band
  b.cyl(0.105, 0.03, 0, 0.145, 0, 0xdde3ea); // lighter end caps
  b.cyl(0.105, 0.03, 0, -0.145, 0, 0xdde3ea);
  b.cyl(0.03, 0.06, 0, 0.19, 0, STEEL_DARK); // spool nub
  b.ccyl(0.105, 0.32);
  return { name: 'film canister', ...b, variants: { can: [BLACK, MUSTARD, CORAL, TEAL] } };
}

// ---------------------------------------------------------------- the scene

function toonRamp() {
  // Three flat bands: shadow, mid, light.
  const tex = new THREE.DataTexture(new Uint8Array([105, 180, 255]), 3, 1, THREE.RedFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

interface Obj {
  kind: number;
  slot: number;
  body: RAPIER.RigidBody;
  /** Fill checks in a row this object has been still; one paused mid-bounce doesn't count as resting. */
  still: number;
}

export default async function createPile({ mobile, reducedMotion }: SceneOptions): Promise<HeroScene> {
  await RAPIER.init();

  // Objects scale with the box; on phones the box is narrow, so each object reads big.
  const S = mobile ? 2.0 : 1.85;
  const CAP = mobile ? 60 : 160;
  const OUTLINE = 0.024 / S;

  const scene = new THREE.Scene();
  const ramp = toonRamp();
  const fill = new THREE.MeshToonMaterial({ color: 0xffffff, gradientMap: ramp });
  fill.toneMapped = false;
  const ink = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
  ink.toneMapped = false;

  const hemi = new THREE.AmbientLight(0xffffff, 1.25);
  const sun = new THREE.DirectionalLight(0xffffff, 2.6);
  sun.position.set(-4, 7, 6);
  scene.add(hemi, sun);

  const kinds = [
    portafilter, filmReel, dslr, stickyNote, piBoard,
    drone, cinemaCamera, telephoto, indexCard, marker,
    terminal, bikeComputer, espressoMachine, coffeeBean, sdCard, filmCanister,
  ].map((k) => k(OUTLINE));
  const perKind = Math.ceil(CAP / kinds.length);
  const scaleM = new THREE.Matrix4().makeScale(S, S, S);

  // One instanced mesh per part (and one for its outline, sharing the same matrices).
  const meshes = kinds.map((k) =>
    k.parts.map((p) => {
      const m = new THREE.InstancedMesh(p.geo, fill, perKind);
      m.count = 0;
      m.frustumCulled = false;
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      m.setColorAt(0, new THREE.Color());
      scene.add(m);
      let outline: THREE.InstancedMesh | null = null;
      if (p.shell) {
        outline = new THREE.InstancedMesh(p.shell, ink, perKind);
        outline.instanceMatrix = m.instanceMatrix;
        outline.count = 0;
        outline.frustumCulled = false;
        scene.add(outline);
      }
      return { fill: m, outline, local: new THREE.Matrix4().multiplyMatrices(scaleM, p.matrix) };
    }),
  );
  const counts = kinds.map(() => 0);

  // ---- physics
  const world = new RAPIER.World({ x: 0, y: -GRAVITY, z: 0 });
  world.timestep = 1 / 60;
  const walls = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
  let wallColliders: RAPIER.Collider[] = [];
  const box = { halfW: 3, floor: -3.5, top: 3 };

  function buildWalls(aspect: number) {
    const tan = Math.tan(FOV_HALF);
    const backHalfH = (DIST + HALF_D) * tan;
    // Side walls sit at the edge of the view at the back of the box, so the pile runs off-screen.
    box.halfW = backHalfH * aspect;
    box.floor = -backHalfH - 0.15;
    box.top = (DIST - HALF_D) * tan; // top edge of the view at the front of the box
    for (const c of wallColliders) world.removeCollider(c, false);
    const W = box.halfW;
    const H = 40;
    const add = (hx: number, hy: number, hz: number, x: number, y: number, z: number, friction = 0.6) =>
      world.createCollider(
        RAPIER.ColliderDesc.cuboid(hx, hy, hz)
          .setTranslation(x, y, z)
          .setFriction(friction)
          .setFrictionCombineRule(RAPIER.CoefficientCombineRule.Min),
        walls,
      );
    // Front and back walls are frictionless: a long object turned across the box's depth would
    // otherwise wedge between them and hang in mid-air at the top of the view.
    wallColliders = [
      add(W + 2, 1, HALF_D + 2, 0, box.floor - 1, 0),
      add(1, H, HALF_D + 2, -W - 1, box.floor + H, 0),
      add(1, H, HALF_D + 2, W + 1, box.floor + H, 0),
      add(W + 2, H, 1, 0, box.floor + H, -HALF_D - 1, 0),
      add(W + 2, H, 1, 0, box.floor + H, HALF_D + 1, 0),
    ];
    // Wake everything so nothing is left floating past a wall that moved.
    world.forEachRigidBody((b) => b.wakeUp());
  }

  const objs: Obj[] = [];
  const bodyToObj = new Map<number, Obj>();
  const tmpColor = new THREE.Color();
  const rand = (a: number, b: number) => a + Math.random() * (b - a);
  const pick = <T>(xs: T[]) => xs[Math.floor(Math.random() * xs.length)];
  // Shuffled order so the mix stays even.
  let bag: number[] = [];
  const nextKind = () => {
    if (!bag.length) bag = kinds.map((_, i) => i).sort(() => Math.random() - 0.5);
    return bag.pop()!;
  };

  function spawn(y: number) {
    const ki = nextKind();
    if (counts[ki] >= perKind) return;
    const k = kinds[ki];
    const slot = counts[ki]++;
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(rand(0, 6.3), rand(0, 6.3), rand(0, 6.3)));
    const body = world.createRigidBody(
      RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(dropX(), y, rand(-HALF_D + 0.3, HALF_D - 0.3))
        .setRotation(q)
        .setLinvel(0, -rand(1, 4), 0)
        .setAngvel({ x: rand(-3, 3), y: rand(-3, 3), z: rand(-3, 3) })
        .setLinearDamping(0.05)
        .setAngularDamping(0.4),
    );
    for (const c of k.colliders) {
      const pos = { x: c.pos[0] * S, y: c.pos[1] * S, z: c.pos[2] * S };
      const desc =
        c.kind === 'box'
          ? RAPIER.ColliderDesc.cuboid(c.half[0] * S, c.half[1] * S, c.half[2] * S)
          : RAPIER.ColliderDesc.cylinder(c.halfH * S, c.r * S).setRotation(new THREE.Quaternion().setFromEuler(AXIS_ROT[c.axis]));
      world.createCollider(desc.setTranslation(pos.x, pos.y, pos.z).setFriction(0.7).setRestitution(0.12).setDensity(1), body);
    }
    // Colours: one choice per key, so a camera's ring and shutter button match.
    const chosen: Record<string, number> = {};
    for (const [key, list] of Object.entries(k.variants)) chosen[key] = pick(list);
    // Mono trial (?colors=mono): most objects in black, greys and white; a few keep their
    // colour-able parts in the site palette.
    const accent = MONO && Math.random() < MONO_ACCENT_SHARE ? pick(MONO_PALETTE) : null;
    k.parts.forEach((p, pi) => {
      let hex = typeof p.color === 'number' ? p.color : chosen[p.color];
      if (MONO) hex = accent !== null && typeof p.color === 'string' ? accent : toGrey(hex);
      const m = meshes[ki][pi];
      m.fill.setColorAt(slot, tmpColor.setHex(hex));
      m.fill.instanceColor!.needsUpdate = true;
      m.fill.count = counts[ki];
      if (m.outline) m.outline.count = counts[ki];
    });
    const o = { kind: ki, slot, body, still: 0 };
    objs.push(o);
    bodyToObj.set(body.handle, o);
    writeMatrix(o);
  }

  const bodyM = new THREE.Matrix4();
  const partM = new THREE.Matrix4();
  const pv = new THREE.Vector3();
  const pq = new THREE.Quaternion();
  const one = new THREE.Vector3(1, 1, 1);
  const dirty = new Set<number>();
  function writeMatrix(o: Obj) {
    const t = o.body.translation();
    const r = o.body.rotation();
    bodyM.compose(pv.set(t.x, t.y, t.z), pq.set(r.x, r.y, r.z, r.w), one);
    for (const m of meshes[o.kind]) {
      partM.multiplyMatrices(bodyM, m.local);
      m.fill.setMatrixAt(o.slot, partM);
    }
    dirty.add(o.kind);
  }
  function flush() {
    for (const ki of dirty) for (const m of meshes[ki]) m.fill.instanceMatrix.needsUpdate = true;
    dirty.clear();
  }

  // ---- filling: drop objects in from above until the settled pile reaches the top
  // Few objects in the air at once: with big objects, a large airborne batch overshoots the
  // target height and buries the hero.
  const maxInFlight = mobile ? 5 : 14;
  const perFrame = 1;
  let filling = true;
  // The width is split into columns about one object wide. New objects drop into the lower
  // columns, and filling stops once every column's resting pile reaches the top of the view.
  let colTop: number[] = [];
  const columns = () => Math.min(16, Math.max(3, Math.round((2 * box.halfW) / (0.9 * S))));
  function fillStep() {
    if (!filling) return;
    const K = columns();
    colTop = new Array(K).fill(box.floor);
    let inFlight = 0;
    for (const o of objs) {
      const v = o.body.linvel();
      const speed = Math.hypot(v.x, v.y, v.z);
      o.still = speed < 0.6 ? o.still + 1 : 0;
      if (o.still >= 10) {
        const t = o.body.translation();
        const c = Math.min(K - 1, Math.max(0, Math.floor(((t.x + box.halfW) / (2 * box.halfW)) * K)));
        colTop[c] = Math.max(colTop[c], t.y);
      } else if (speed >= 0.6) inFlight++;
    }
    // Stop at about two-thirds of the view: with big objects a full-height pile jams against the
    // top edge, never settles, and keeps the page drawing.
    const target = box.floor + 0.7 * (box.top - box.floor);
    const avgTop = colTop.reduce((a, b) => a + b, 0) / colTop.length;
    if (objs.length >= CAP || avgTop > target) {
      filling = false;
      return;
    }
    for (let i = 0; i < perFrame && inFlight + i < maxInFlight; i++) spawn(box.top + rand(1.2, 3.5));
  }

  /** x for a new object: the lower of two random columns, jittered within it. */
  function dropX() {
    const K = colTop.length || columns();
    const a = Math.floor(Math.random() * K);
    const b = Math.floor(Math.random() * K);
    const c = (colTop[a] ?? 0) <= (colTop[b] ?? 0) ? a : b;
    const w = (2 * box.halfW) / K;
    const r = 0.5 * S;
    return Math.min(box.halfW - r, Math.max(-box.halfW + r, -box.halfW + w * (c + Math.random())));
  }

  function settle() {
    // Reduced motion: build the pile up front, out of sight, and show it already at rest.
    for (let guard = 0; filling && guard < 400; guard++) {
      fillStep();
      for (let s = 0; s < 4; s++) step();
    }
    for (let s = 0; s < 240 && !allAsleep(); s++) step();
    for (const o of objs) writeMatrix(o);
    flush();
  }

  // Rapier only sleeps a whole touching group at once, and in a pile everything touches, so a
  // few jittery objects would keep the whole pile awake (and the page drawing). Once nearly
  // every object is still for a moment, put them all to sleep together. Anything that escapes
  // the box goes back in from the top.
  let calmSteps = 0;
  function calmDown() {
    let awake = 0;
    let restless = 0;
    for (const o of objs) {
      const b = o.body;
      const t = b.translation();
      if (t.y < box.floor - 2 || Math.abs(t.x) > box.halfW + 3 || Math.abs(t.z) > HALF_D + 3) {
        b.setTranslation({ x: dropX(), y: box.top + rand(1.2, 3), z: 0 }, true);
        b.setLinvel({ x: 0, y: -2, z: 0 }, true);
        b.setAngvel({ x: 0, y: 0, z: 0 }, true);
      }
      if (b.isSleeping()) continue;
      awake++;
      const v = b.linvel();
      const w = b.angvel();
      if (v.x * v.x + v.y * v.y + v.z * v.z > 0.09 * S * S || w.x * w.x + w.y * w.y + w.z * w.z > 0.36) restless++;
    }
    calmSteps = awake && !filling && restless <= Math.max(3, objs.length * 0.05) ? calmSteps + 1 : 0;
    if (calmSteps > 40) {
      for (const o of objs) o.body.sleep();
      calmSteps = 0;
    }
  }
  function step() {
    world.step();
    calmDown();
  }

  function allAsleep() {
    for (const o of objs) if (!o.body.isSleeping()) return false;
    return true;
  }

  let acc = 0;
  let aspect = 16 / 9;
  let built = false;

  // ---- poking
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  function poke(camera: THREE.PerspectiveCamera, canvas: HTMLCanvasElement, clientX: number, clientY: number, strength: number, reachMul = 1.3) {
    const rect = canvas.getBoundingClientRect();
    ndc.set(((clientX - rect.left) / rect.width) * 2 - 1, -((clientY - rect.top) / rect.height) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const o = ray.ray.origin;
    const d = ray.ray.direction;
    const hit = world.castRay(new RAPIER.Ray(o, d), 100, true, undefined, undefined, undefined, walls);
    if (!hit) return false;
    const p = { x: o.x + d.x * hit.timeOfImpact, y: o.y + d.y * hit.timeOfImpact, z: o.z + d.z * hit.timeOfImpact };
    // Kick everything near the touch point outward and up; the one you hit gets the most.
    const reach = reachMul * S;
    for (const obj of objs) {
      const t = obj.body.translation();
      const dx = t.x - p.x, dy = t.y - p.y, dz = t.z - p.z;
      const dist = Math.hypot(dx, dy, dz);
      if (dist > reach) continue;
      const f = (1 - dist / reach) * strength * obj.body.mass();
      const n = Math.max(dist, 0.001);
      obj.body.applyImpulse({ x: (dx / n) * f * 2.5, y: f * 5 + Math.max(0, dy / n) * f * 2, z: (dz / n) * f * 1.5 - d.z * f }, true);
      const spin = 0.05 * Math.min(strength, 1) + 0.08 * Math.max(0, strength - 1);
      obj.body.applyTorqueImpulse({ x: rand(-1, 1) * f * spin, y: rand(-1, 1) * f * spin, z: rand(-1, 1) * f * spin }, true);
    }
    return true;
  }

  return {
    scene,
    poses: [{ pos: [0, 0, DIST], target: [0, 0, 0] }],
    fixed: true,
    resize(camera, w, h) {
      camera.position.set(0, 0, DIST);
      camera.lookAt(0, 0, 0);
      const a = w / h;
      if (built && Math.abs(a - aspect) < 0.02) return;
      aspect = a;
      buildWalls(aspect);
      if (!built) {
        built = true;
        if (reducedMotion) settle();
      }
    },
    attach({ camera, canvas, story, wake }) {
      const zone = story.querySelector<HTMLElement>('.intro') ?? story;
      let down = false;
      let last = 0;
      const ok = (e: PointerEvent) => !(e.target instanceof Element && e.target.closest('a, button'));
      const onDown = (e: PointerEvent) => {
        if (e.button !== 0 || !ok(e)) return;
        down = true;
        // A click is a blast: wide reach, hard kick, lots of spin. Dragging stays a gentle stir.
        if (poke(camera, canvas, e.clientX, e.clientY, 3.5, 3)) wake();
      };
      const onMove = (e: PointerEvent) => {
        if (!down || e.timeStamp - last < 50) return;
        last = e.timeStamp;
        if (poke(camera, canvas, e.clientX, e.clientY, 0.45)) wake();
      };
      const onUp = () => { down = false; };
      zone.addEventListener('pointerdown', onDown);
      zone.addEventListener('pointermove', onMove);
      addEventListener('pointerup', onUp);
      addEventListener('pointercancel', onUp);
      return () => {
        zone.removeEventListener('pointerdown', onDown);
        zone.removeEventListener('pointermove', onMove);
        removeEventListener('pointerup', onUp);
        removeEventListener('pointercancel', onUp);
      };
    },
    awake() {
      return filling || !allAsleep();
    },
    update({ delta }) {
      const t0 = performance.now();
      if (!reducedMotion) fillStep();
      acc = Math.min(acc + delta, 3 / 60);
      let steps = 0;
      while (acc >= 1 / 60) {
        step();
        acc -= 1 / 60;
        steps++;
      }
      world.forEachActiveRigidBody((b) => {
        const o = bodyToObj.get(b.handle);
        if (o) writeMatrix(o);
      });
      flush();
      if (import.meta.env.DEV) {
        // Dev only: CPU cost per physics step (ms), for checking phone headroom.
        const w = window as unknown as { __pile?: { ms: number[]; count: number; filling: boolean } };
        w.__pile ??= { ms: [], count: 0, filling: true };
        w.__pile.filling = filling;
        const sp = objs.filter((o) => !o.body.isSleeping()).map((o) => { const v = o.body.linvel(); const a = o.body.angvel(); return [Math.hypot(v.x, v.y, v.z), Math.hypot(a.x, a.y, a.z)]; });
        sp.sort((x, y) => x[0] - y[0]);
        Object.assign(w.__pile, { awakeCount: sp.length, linMed: sp[sp.length >> 1]?.[0], linMax: sp.at(-1)?.[0], angMed: sp.map((x) => x[1]).sort((x, y) => x - y)[sp.length >> 1] });
        if (steps) w.__pile.ms.push((performance.now() - t0) / steps);
        if (w.__pile.ms.length > 120) w.__pile.ms.shift();
        w.__pile.count = objs.length;
      }
    },
    dispose() {
      world.free();
      for (const list of meshes) for (const m of list) {
        m.fill.geometry.dispose();
        m.outline?.geometry.dispose();
        m.fill.dispose();
      }
      fill.dispose();
      ink.dispose();
      ramp.dispose();
    },
  };
}
