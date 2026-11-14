// The pile's objects (KEV-416), split out of pile.ts (KEV-417) so the MIN-mode wireframe hero
// can reuse them without loading the physics engine. pile.ts re-exports everything here.
import * as THREE from 'three';

// ---------------------------------------------------------------- parts and shapes

export type Color = number | string; // a fixed colour, or a key picked once per object
export interface Part {
  geo: THREE.BufferGeometry;
  /** The same primitive made thicker, drawn back-faces only in black: the ink outline. */
  shell: THREE.BufferGeometry | null;
  matrix: THREE.Matrix4;
  color: Color;
  /** Draw with a merle coat (see zoe.ts merleCoat) instead of a flat colour. */
  merle?: boolean;
  /** The joint this part moves with (a key of Kind.bones); absent = the body. */
  bone?: string;
}
export type ColliderDef =
  | { kind: 'box'; half: [number, number, number]; pos: [number, number, number] }
  | { kind: 'cyl'; r: number; halfH: number; pos: [number, number, number]; axis: 'x' | 'y' | 'z' };
export interface Kind {
  name: string;
  parts: Part[];
  colliders: ColliderDef[];
  variants: Record<string, number[]>;
  /** Joint pivots in the object's space, for animation: parts with `bone` turn about these. */
  bones?: Record<string, [number, number, number]>;
}

export const AXIS_ROT = { x: new THREE.Euler(0, 0, Math.PI / 2), y: new THREE.Euler(), z: new THREE.Euler(Math.PI / 2, 0, 0) };

/** Builds the parts of one object type. `t` is the outline thickness in local units. */
export function builder(t: number) {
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
    /** A box turned by `rot` (for diagonal strokes like a checkmark). */
    boxR(w: number, h: number, d: number, x: number, y: number, z: number, rot: THREE.Euler, color: Color, outline = false) {
      parts.push({
        geo: new THREE.BoxGeometry(w, h, d),
        shell: outline ? new THREE.BoxGeometry(w + 2 * t, h + 2 * t, d + 2 * t) : null,
        matrix: place(x, y, z, rot),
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
    sphere(r: number, x: number, y: number, z: number, color: Color, outline = true, seg = 24) {
      parts.push({
        geo: new THREE.SphereGeometry(r, seg, Math.round(seg * 0.75)),
        shell: outline ? new THREE.SphereGeometry(r + t, seg, Math.round(seg * 0.75)) : null,
        matrix: place(x, y, z, AXIS_ROT.y),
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

export const STEEL = 0xc9d1dc;
export const STEEL_DARK = 0x9aa4b2;
export const BLACK = 0x2b2c34;
export const CORAL = 0xf26b5b;
export const MUSTARD = 0xf2b33d;
export const TEAL = 0x2bb3a3;
export const BLUE = 0x3d7be0;

export function portafilter(t: number): Kind {
  const b = builder(t);
  const k = 0.72; // it was the biggest thing in the pile
  // Bottomless (naked) portafilter: a shallow collar with the basket's bare bottom showing.
  b.cyl(0.3 * k, 0.08 * k, 0, 0.03 * k, 0, STEEL); // collar
  b.cyl(0.255 * k, 0.02 * k, 0, 0.07 * k, 0, 0x5b3a29, 'y', false); // the coffee puck
  b.ring(0.3 * k, 0.026 * k, 0, 0.07 * k, 0, STEEL_DARK);
  b.box(0.08 * k, 0.04 * k, 0.12 * k, 0, 0.05 * k, 0.33 * k, STEEL_DARK); // bayonet ears
  b.box(0.08 * k, 0.04 * k, 0.12 * k, 0, 0.05 * k, -0.33 * k, STEEL_DARK);
  b.cyl(0.24 * k, 0.1 * k, 0, -0.06 * k, 0, 0xdfe4ea); // the basket hanging below, no spout
  // Perforated basket bottom: an even field of small holes, no single centre spot.
  for (const [x, z] of [[0, 0], [0.07, 0], [-0.07, 0], [0.035, 0.06], [-0.035, 0.06], [0.035, -0.06], [-0.035, -0.06],
    [0.14, 0], [-0.14, 0], [0.105, 0.06], [-0.105, 0.06], [0.105, -0.06], [-0.105, -0.06], [0.07, 0.12], [-0.07, 0.12],
    [0, 0.12], [0.07, -0.12], [-0.07, -0.12], [0, -0.12]]) {
    b.cyl(0.014 * k, 0.006 * k, x * k, -0.112 * k, z * k, 0x45474f, 'y', false, 8);
  }
  b.cyl(0.05 * k, 0.18 * k, 0.37 * k, 0, 0, STEEL, 'x');
  b.cyl(0.068 * k, 0.5 * k, 0.7 * k, -0.01 * k, 0, 'handle', 'x');
  b.cyl(0.074 * k, 0.04 * k, 0.96 * k, -0.01 * k, 0, STEEL, 'x');
  b.ccyl(0.32 * k, 0.12 * k, 0, 0.03 * k, 0);
  b.ccyl(0.25 * k, 0.12 * k, 0, -0.06 * k, 0);
  b.ccyl(0.075 * k, 0.7 * k, 0.65 * k, -0.01 * k, 0, 'x');
  return { name: 'portafilter', ...b, variants: { handle: [0x9a6234, 0x7a4a26, BLACK, CORAL, TEAL] } };
}


export function dslr(t: number): Kind {
  const b = builder(t);
  // Medium-format SLR in the Mamiya 645 mould: long and narrow front to back, a big film back,
  // waist-level finder on top, film advance crank on the left, shutter speed dial on the right, no grip. Lens faces +z.
  b.box(0.34, 0.36, 0.3, 0, 0, 0.02, 'body');
  b.box(0.36, 0.03, 0.32, 0, 0.17, 0.02, STEEL, false); // chrome trim along the top edge
  b.box(0.34, 0.42, 0.22, 0, 0.01, -0.24, 0x1a1b20); // big film back, flush with the body sides
  b.box(0.344, 0.44, 0.025, 0, 0.01, -0.125, STEEL, false); // chrome seam where the back clips on
  b.box(0.3, 0.02, 0.2, 0, 0.23, -0.24, STEEL_DARK, false); // film back top plate
  // Waist-level finder: a low open hood on top, ground glass sunk inside.
  b.box(0.3, 0.04, 0.3, 0, 0.2, 0.0, 0x24252b); // finder base
  b.box(0.22, 0.012, 0.22, 0, 0.226, 0.0, 0x4a5a6a, false); // ground glass
  b.box(0.3, 0.14, 0.025, 0, 0.29, 0.1375, 0x1e1f25); // hood walls: front, back, left, right
  b.box(0.3, 0.14, 0.025, 0, 0.29, -0.1375, 0x1e1f25);
  b.box(0.025, 0.14, 0.25, 0.1375, 0.29, 0.0, 0x1e1f25);
  b.box(0.025, 0.14, 0.25, -0.1375, 0.29, 0.0, 0x1e1f25);
  b.cyl(0.16, 0.2, 0, -0.01, 0.27, 0x1e1f25, 'z'); // lens
  b.cyl(0.172, 0.08, 0, -0.01, 0.31, 0x45474f, 'z'); // focus ring
  b.cyl(0.168, 0.03, 0, -0.01, 0.37, 'accent', 'z');
  b.cyl(0.125, 0.01, 0, -0.01, 0.386, 0x3d6fb8, 'z', false); // glass
  b.box(0.045, 0.045, 0.006, -0.035, 0.03, 0.392, 0xffffff, false); // glint
  // Film advance crank on the left side: a hub with a folding lever and a knob.
  b.cyl(0.08, 0.04, -0.19, 0.04, -0.04, STEEL, 'x');
  b.box(0.03, 0.16, 0.035, -0.215, -0.04, -0.04, STEEL_DARK);
  b.cyl(0.03, 0.05, -0.24, -0.12, -0.04, 'accent', 'x');
  // Shutter speed dial on the opposite side: a knurled knob with an index mark.
  b.cyl(0.075, 0.05, 0.195, 0.04, -0.02, 0x45474f, 'x', true, 16);
  b.cyl(0.06, 0.012, 0.226, 0.04, -0.02, STEEL, 'x', false);
  b.box(0.008, 0.05, 0.012, 0.234, 0.08, -0.02, 'accent', false);
  b.cyl(0.03, 0.04, -0.12, 0.19, 0.12, 'accent'); // shutter release on top
  b.cbox(0.34, 0.42, 0.52, 0, 0.01, -0.09);
  b.cbox(0.3, 0.18, 0.3, 0, 0.27, 0.0);
  b.ccyl(0.17, 0.2, 0, -0.01, 0.3, 'z');
  return { name: 'medium format camera', ...b, variants: { body: [0x2e3038, 0xc9ccd2, 0xc9ccd2], accent: [CORAL, MUSTARD, TEAL] } };
}

export function stickyNote(t: number): Kind {
  const b = builder(t);
  // A thick square pad: reads as a stack of sticky notes, not a single card.
  b.box(0.42, 0.16, 0.42, 0, 0, 0, 'note');
  b.box(0.424, 0.008, 0.424, 0, 0.03, 0, 0xc9c2ad, false); // sheet lines on the sides
  b.box(0.424, 0.008, 0.424, 0, -0.03, 0, 0xc9c2ad, false);
  b.box(0.14, 0.03, 0.14, 0.15, 0.09, 0.15, 0xfff6c8, false); // top sheet's corner peeling up
  // A few scribbled lines on the top sheet.
  b.box(0.26, 0.004, 0.026, -0.03, 0.082, -0.1, 0x34343f, false);
  b.box(0.3, 0.004, 0.026, 0.0, 0.082, 0.0, 0x34343f, false);
  b.box(0.17, 0.004, 0.026, -0.07, 0.082, 0.1, 0x34343f, false);
  b.cbox(0.42, 0.16, 0.42);
  return { name: 'sticky note pad', ...b, variants: { note: [0xffe066, 0xffe066, 0xff8fb1, 0x8ee3c8, 0xffa552, 0x9cc9ff] } };
}

export function piBoard(t: number): Kind {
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

export function drone(t: number): Kind {
  const b = builder(t);
  // Mavic-style folding drone, nose toward +z. Arms are straight offset bars (no rotation).
  b.box(0.2, 0.14, 0.2, 0, 0.02, -0.1, 'body'); // tall rear of the body
  b.box(0.18, 0.1, 0.24, 0, 0.0, 0.1, 'body'); // lower, tapering nose
  b.box(0.12, 0.07, 0.1, 0, -0.01, 0.24, 'body'); // nose tip
  b.box(0.3, 0.04, 0.07, 0.19, 0.02, 0.13, 0x9aa0aa); // front arms, reaching forward and out
  b.box(0.3, 0.04, 0.07, -0.19, 0.02, 0.13, 0x9aa0aa);
  // Rear arms sit 0.002 above the body's underside so the two bottoms don't z-fight (KEV-418).
  b.box(0.26, 0.04, 0.07, 0.17, -0.028, -0.16, 0x9aa0aa); // rear arms, lower and back
  b.box(0.26, 0.04, 0.07, -0.17, -0.028, -0.16, 0x9aa0aa);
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

export function cinemaCamera(t: number): Kind {
  const b = builder(t);
  const k = 1.3;
  // Panavision Millennium XL2, after Panavision's product photos: dark body, a big flat
  // rounded magazine standing upright at the back, black lens and matte box up front, a top
  // handle, and the viewfinder rising at the front of the far (-z) side and running back to
  // an eyepiece. Lens along +x; +z is the side without the viewfinder.
  b.box(0.42 * k, 0.32 * k, 0.24 * k, 0, 0, 0, 'body');
  // Film door on the viewfinder side: nearly the whole side of the body, the way film is
  // threaded through. A raised panel with a hinge at the back, a round latch and a catch.
  b.box(0.38 * k, 0.28 * k, 0.014 * k, 0.0, -0.005 * k, -0.127 * k, 0x45474f, false);
  b.box(0.014 * k, 0.28 * k, 0.022 * k, -0.19 * k, -0.005 * k, -0.129 * k, STEEL_DARK, false); // hinge
  b.cyl(0.055 * k, 0.014 * k, 0.02 * k, -0.02 * k, -0.136 * k, STEEL, 'z', false); // round latch
  b.box(0.012 * k, 0.07 * k, 0.006 * k, 0.02 * k, -0.02 * k, -0.144 * k, 0x2e3038, false); // latch slot
  b.box(0.04 * k, 0.05 * k, 0.02 * k, 0.17 * k, -0.005 * k, -0.137 * k, STEEL, false); // catch
  // Magazine: a tall stadium-shaped slab behind the body, taller than the camera.
  b.box(0.36 * k, 0.34 * k, 0.13 * k, -0.4 * k, 0.06 * k, 0, 'mag');
  b.cyl(0.18 * k, 0.13 * k, -0.4 * k, 0.23 * k, 0, 'mag', 'z', true, 28);
  b.cyl(0.18 * k, 0.13 * k, -0.4 * k, -0.11 * k, 0, 'mag', 'z', true, 28);
  b.cyl(0.075 * k, 0.02 * k, -0.4 * k, 0.06 * k, 0.07 * k, STEEL, 'z', false); // hub
  b.box(0.03 * k, 0.24 * k, 0.006 * k, -0.29 * k, 0.1 * k, 0.067 * k, STEEL_DARK, false); // logo
  b.box(0.08 * k, 0.26 * k, 0.18 * k, -0.24 * k, 0.02 * k, 0, 0x2e3038); // magazine mount
  // Top handle.
  b.box(0.035 * k, 0.12 * k, 0.04 * k, 0.15 * k, 0.22 * k, 0, 0x1e1f25);
  b.box(0.035 * k, 0.12 * k, 0.04 * k, -0.12 * k, 0.22 * k, 0, 0x1e1f25);
  b.box(0.32 * k, 0.04 * k, 0.05 * k, 0.015 * k, 0.29 * k, 0, 0x1e1f25);
  // Lens, follow focus and matte box.
  b.cyl(0.11 * k, 0.3 * k, 0.36 * k, 0, 0, 0x1e1f25, 'x');
  b.cyl(0.118 * k, 0.05 * k, 0.38 * k, 0, 0, STEEL, 'x'); // focus scale ring
  // Follow focus on the viewfinder side: rods under the lens, a gearbox whose gear meets the
  // lens ring, and a big marking wheel facing out.
  b.cyl(0.018 * k, 0.5 * k, 0.32 * k, -0.15 * k, 0.06 * k, STEEL, 'x', false); // rods
  b.cyl(0.018 * k, 0.5 * k, 0.32 * k, -0.15 * k, -0.06 * k, STEEL, 'x', false);
  b.box(0.08 * k, 0.16 * k, 0.07 * k, 0.38 * k, -0.08 * k, -0.15 * k, 0x2e3038); // gearbox
  b.cyl(0.04 * k, 0.04 * k, 0.38 * k, 0.0, -0.105 * k, 0x45474f, 'z'); // gear against the lens ring
  b.cyl(0.08 * k, 0.04 * k, 0.38 * k, -0.08 * k, -0.205 * k, 0x2e3038, 'z'); // focus wheel
  b.cyl(0.06 * k, 0.008 * k, 0.38 * k, -0.08 * k, -0.228 * k, 0xf4f3ef, 'z', false); // white marking disc
  b.box(0.012 * k, 0.05 * k, 0.006 * k, 0.38 * k, -0.04 * k, -0.232 * k, 'accent', false); // index mark
  // Matte box: an open frame, so the lens glass shows through the front.
  b.box(0.1 * k, 0.025 * k, 0.28 * k, 0.56 * k, 0.1175 * k, 0, 0x1e1f25); // top
  b.box(0.1 * k, 0.025 * k, 0.28 * k, 0.56 * k, -0.1175 * k, 0, 0x1e1f25); // bottom
  b.box(0.1 * k, 0.21 * k, 0.025 * k, 0.56 * k, 0, 0.1275 * k, 0x1e1f25); // sides
  b.box(0.1 * k, 0.21 * k, 0.025 * k, 0.56 * k, 0, -0.1275 * k, 0x1e1f25);
  b.box(0.012 * k, 0.21 * k, 0.23 * k, 0.513 * k, 0, 0, 0x2e3038, false); // back panel around the lens
  b.cyl(0.085 * k, 0.012 * k, 0.522 * k, 0, 0, 0x3d6fb8, 'x', false); // front glass
  b.box(0.006 * k, 0.03 * k, 0.03 * k, 0.53 * k, 0.03 * k, -0.03 * k, 0xffffff, false); // glint
  // Short viewfinder on the far side: rises at the front, a stubby tube back to the eyepiece.
  b.box(0.1 * k, 0.16 * k, 0.1 * k, 0.15 * k, 0.1 * k, -0.2 * k, 0x1e1f25); // finder mount, standing off the door
  b.cyl(0.05 * k, 0.08 * k, 0.07 * k, 0.16 * k, -0.23 * k, 0x1e1f25, 'x'); // stubby finder tube
  b.cyl(0.075 * k, 0.08 * k, -0.01 * k, 0.16 * k, -0.23 * k, 0x2e3038, 'x'); // eyepiece cup
  b.box(0.42 * k, 0.04 * k, 0.2 * k, 0, -0.18 * k, 0, 0x2e3038); // baseplate
  b.cbox(0.42 * k, 0.36 * k, 0.24 * k, 0, -0.02 * k, 0);
  b.cbox(0.36 * k, 0.7 * k, 0.13 * k, -0.4 * k, 0.06 * k, 0);
  b.ccyl(0.12 * k, 0.3 * k, 0.36 * k, 0, 0, 'x');
  b.cbox(0.07 * k, 0.26 * k, 0.28 * k, 0.55 * k, 0, 0);
  b.cbox(0.26 * k, 0.18 * k, 0.16 * k, 0.07 * k, 0.14 * k, -0.23 * k);
  return { name: 'cinema camera', ...b, variants: { body: [0x3a3d44, 0x2e3038, 0x5c6b78], mag: [0x24252b, 0x24252b, 0x3a3d44], accent: [BLUE, CORAL, MUSTARD] } };
}

export function telephoto(t: number): Kind {
  const b = builder(t);
  // Nikon-style telephoto: all black, one thin gold ring near the front. Lies along x: rear
  // mount on the left, glass on the right.
  b.cyl(0.12, 0.1, -0.42, 0, 0, 0x1e1f25, 'x');
  b.cyl(0.15, 0.3, -0.22, 0, 0, 'body', 'x');
  // Front barrel runs from the rear barrel's end (-0.07) to the focus ring (0.25), so no gaps.
  b.cyl(0.17, 0.32, 0.09, 0, 0, 'body', 'x');
  b.cyl(0.176, 0.018, 0.231, 0, 0, 'accent', 'x', false); // gold ring, short of the barrel's end (no z-fight)
  b.cyl(0.18, 0.1, 0.3, 0, 0, 0x1e1f25, 'x'); // focus ring
  b.cyl(0.21, 0.16, 0.43, 0, 0, 'body', 'x'); // lens hood
  b.cyl(0.15, 0.02, 0.52, 0, 0, 0x3d6fb8, 'x', false); // glass
  b.box(0.2, 0.07, 0.12, -0.12, -0.18, 0, 0x1e1f25); // tripod foot
  b.ccyl(0.17, 0.9, 0.0, 0, 0, 'x');
  b.cbox(0.2, 0.07, 0.12, -0.12, -0.18, 0);
  return { name: 'telephoto lens', ...b, variants: { body: [0x2a2b31], accent: [0xd4a537] } };
}

export function indexCard(t: number): Kind {
  const b = builder(t);
  // A thin, fanned stack of three white cards: long and flat, unlike the square sticky pad.
  b.box(0.7, 0.02, 0.42, 0.05, -0.04, 0.04, 0xe9e6dd);
  b.box(0.7, 0.02, 0.42, 0.025, -0.02, 0.02, 0xf3f1ea);
  b.box(0.7, 0.02, 0.42, 0, 0, 0, 0xfdfcf8);
  b.box(0.64, 0.006, 0.03, 0, 0.012, -0.15, 'accent', false); // coloured header line
  for (let i = 0; i < 4; i++) b.box(0.64, 0.006, 0.014, 0, 0.012, -0.08 + i * 0.07, 0x9ea3ad, false); // ruled lines
  b.cbox(0.75, 0.06, 0.46, 0.025, -0.02, 0.02);
  return { name: 'index cards', ...b, variants: { accent: [CORAL, CORAL, BLUE, TEAL] } };
}

export function gpu(t: number): Kind {
  const b = builder(t);
  // NVIDIA Founders Edition-style card lying flat: a thick silver aluminium frame, one fan up
  // top at one end, exposed black heatsink fins at the other (flow-through), a lit GeForce
  // strip along the edge with the green logo, bracket and gold contacts.
  b.box(0.8, 0.14, 0.32, 0, 0, 0, 'frame');
  b.box(0.7, 0.012, 0.24, 0.02, 0.071, 0, 0x1e1f25, false); // black top panel
  b.cyl(0.11, 0.02, -0.16, 0.072, 0, 0x2b2c34, 'y', true, 24); // fan well
  b.cyl(0.095, 0.016, -0.16, 0.085, 0, 0x45474f, 'y', false, 9); // blades
  b.cyl(0.035, 0.02, -0.16, 0.092, 0, 0x1e1f25, 'y', false, 16); // hub
  for (let i = 0; i < 6; i++) b.box(0.012, 0.016, 0.22, 0.1 + i * 0.045, 0.078, 0, 0x5c5e66, false); // heatsink fins
  b.box(0.42, 0.03, 0.006, 0.06, 0.0, 0.162, 0x1e1f25, false); // GeForce strip on the edge
  b.box(0.06, 0.03, 0.008, 0.31, 0.0, 0.163, 0x76b900, false); // green logo
  b.box(0.02, 0.2, 0.34, -0.41, 0.0, 0, STEEL_DARK); // I/O bracket
  // PCIe edge: the board pokes out of the long edge opposite the GeForce strip, near the
  // bracket, with its gold fingers. It sticks out well past the cooler (KEV-417) so the card
  // still reads as a GPU from straight above, and the fingers have the key notch near the bracket.
  b.box(0.42, 0.02, 0.1, -0.15, -0.055, -0.2, 0x2e7d4f, true); // board lip
  // Fingers stand 0.002 proud of the board edge so the two edges don't z-fight (KEV-418).
  b.box(0.05, 0.022, 0.06, -0.3, -0.055, -0.222, 0xe0b040, false); // gold fingers, short run
  b.box(0.24, 0.022, 0.06, -0.12, -0.055, -0.222, 0xe0b040, false); // gold fingers, long run
  // Display outputs on the bracket: three DisplayPort and one HDMI.
  for (const z of [-0.11, -0.04, 0.03]) b.box(0.012, 0.03, 0.05, -0.424, 0.0, z, 0x1e1f25, false);
  b.box(0.012, 0.03, 0.06, -0.424, 0.0, 0.11, 0x1e1f25, false);
  // Power connector on the top edge, by the logo strip.
  b.box(0.07, 0.05, 0.03, 0.17, 0.0, 0.17, 0x1e1f25, false);
  b.cbox(0.84, 0.16, 0.42, -0.01, 0.0, -0.04); // reaches the PCIe edge too
  return { name: 'graphics card', ...b, variants: { frame: [0xbfc2c8, 0xbfc2c8, 0x9aa0aa] } };
}

export function marker(t: number): Kind {
  const b = builder(t);
  b.cyl(0.06, 0.4, -0.1, 0, 0, 0xfdfcf8, 'x'); // body
  b.cyl(0.063, 0.14, -0.12, 0, 0, 'cap', 'x', false); // colour band
  b.cyl(0.07, 0.2, 0.2, 0, 0, 'cap', 'x'); // cap
  b.box(0.12, 0.03, 0.04, 0.2, 0.08, 0, 'cap'); // clip
  b.cyl(0.03, 0.08, -0.34, 0, 0, BLACK, 'x'); // tip
  b.ccyl(0.07, 0.68, -0.02, 0, 0, 'x');
  return { name: 'marker', ...b, variants: { cap: [CORAL, MUSTARD, TEAL, BLUE, BLACK] } };
}

export function terminal(t: number): Kind {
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

export function bikeComputer(t: number): Kind {
  const b = builder(t);
  b.box(0.38, 0.56, 0.12, 0, 0, 0, 'body');
  b.box(0.3, 0.4, 0.02, 0, 0.04, 0.065, 0xd7ecd9, false); // map screen
  // The route: a road that jogs across the map.
  b.box(0.04, 0.2, 0.012, -0.06, -0.06, 0.078, 0x9aa0aa, false);
  b.box(0.16, 0.04, 0.012, 0.0, 0.04, 0.078, 0x9aa0aa, false);
  b.box(0.04, 0.16, 0.012, 0.06, 0.13, 0.078, 0x9aa0aa, false);
  // Turn arrow: a shaft and a triangular head (a three-sided cylinder).
  b.box(0.035, 0.12, 0.014, -0.06, -0.08, 0.086, 'arrow', false);
  b.cyl(0.07, 0.016, -0.06, 0.0, 0.088, 'arrow', 'z', false, 4); // diamond: its top half is the head
  b.box(0.04, 0.09, 0.05, -0.21, -0.15, 0, 0x45474f); // side buttons
  b.box(0.04, 0.09, 0.05, 0.21, -0.15, 0, 0x45474f);
  b.box(0.2, 0.16, 0.05, 0, 0, -0.085, 0x45474f); // mount tab
  b.cbox(0.46, 0.56, 0.12);
  b.cbox(0.2, 0.16, 0.05, 0, 0, -0.085);
  return { name: 'bike computer', ...b, variants: { body: [BLACK, BLACK, CORAL, TEAL, BLUE], arrow: [0xe5484d, BLUE, 0xe5484d] } };
}

// ---------------------------------------------------------------- Miris hub objects (KEV-416)
// Shown only in ?gallery until Kevan approves them; the hub diorama imports them directly.

export function phone(t: number): Kind {
  const b = builder(t);
  // Lying face up, long side front to back, a 3D model on screen.
  b.box(0.28, 0.035, 0.54, 0, 0, 0, 'body');
  b.box(0.25, 0.006, 0.48, 0, 0.02, 0, 0x16263d, false); // screen
  b.box(0.1, 0.008, 0.1, 0, 0.024, -0.03, 0x85b7eb, false); // the streamed model
  b.box(0.05, 0.008, 0.05, 0.03, 0.026, -0.06, 0xe6f1fb, false); // its lit side
  b.box(0.08, 0.008, 0.016, 0, 0.024, 0.2, 0xf4f3ef, false); // home bar
  b.box(0.07, 0.008, 0.022, 0, 0.024, -0.215, 0x0b0c10, false); // camera notch
  b.cbox(0.28, 0.035, 0.54);
  return { name: 'phone', ...b, variants: { body: [BLACK, 0xefe6d8, BLUE, CORAL] } };
}

export function vrHeadset(t: number): Kind {
  const b = builder(t);
  // A standalone VR headset: a wide, shallow visor that wraps round at the sides (centre block plus
  // two angled wings), dark glossy front with tracking cameras at the corners, a soft face cushion
  // behind, and a strap loop (side bands, rear band, top strap). Visor faces +z.
  const E = (x = 0, y = 0, z = 0) => new THREE.Euler(x, y, z);
  const GLASS = 0x16171d;
  b.box(0.3, 0.24, 0.16, 0, 0, 0, 'shell'); // visor centre
  b.box(0.3, 0.205, 0.012, 0, -0.005, 0.083, GLASS, false);
  for (const s of [-1, 1]) {
    const th = 0.45 * s; // wings turn back round the sides
    b.boxR(0.16, 0.24, 0.15, 0.215 * s, 0, -0.03, E(0, th, 0), 'shell', true);
    b.boxR(0.15, 0.205, 0.012, 0.247 * s, -0.005, 0.044, E(0, th, 0), GLASS);
    b.boxR(0.05, 0.05, 0.014, 0.27 * s, -0.055, 0.046, E(0, th, 0), 0x7d8cab); // tracking camera
    b.boxR(0.024, 0.024, 0.016, 0.27 * s, -0.055, 0.048, E(0, th, 0), 0x0b0c10);
    b.box(0.03, 0.06, 0.36, 0.28 * s, 0, -0.3, 'strap'); // side band
  }
  b.box(0.1, 0.03, 0.006, -0.07, 0.05, 0.09, 0x6f80a0, false); // gloss streak
  b.box(0.5, 0.2, 0.06, 0, 0, -0.11, 0x4a4b55); // face cushion
  b.box(0.36, 0.11, 0.062, 0, 0, -0.11, 0x1e1f25, false); // the opening for the eyes
  b.box(0.59, 0.06, 0.03, 0, 0, -0.48, 'strap'); // rear band
  b.box(0.06, 0.03, 0.42, 0, 0.135, -0.29, 'strap'); // top strap
  b.box(0.2, 0.13, 0.05, 0, 0.02, -0.492, 'shell'); // rear pad, just behind the band's face (no z-fight)
  b.cbox(0.6, 0.26, 0.24, 0, 0, -0.02);
  b.cbox(0.6, 0.1, 0.42, 0, 0, -0.32);
  return { name: 'vr headset', ...b, variants: { shell: [0xf4f3ef, 0xefe6d8, 0x2b2c34], strap: [0x45474f, BLACK] } };
}

export function splitMonitor(t: number): Kind {
  const b = builder(t);
  // The sales demo: one screen, blocky video stream on the left, crisp Miris render on the right.
  b.box(0.86, 0.5, 0.05, 0, 0.08, 0, 0x2b2c34); // bezel
  b.box(0.06, 0.24, 0.05, 0, -0.19, -0.04, 0x45474f); // neck
  b.box(0.34, 0.03, 0.22, 0, -0.32, 0, 0x45474f); // foot
  // Left half: a coral ball, pixelated into a 4 x 4 grid.
  const blob = ['.##.', '####', '####', '.##.'];
  blob.forEach((row, r) => [...row].forEach((ch, c) => {
    b.box(0.096, 0.104, 0.01, -0.395 + 0.048 + c * 0.096, 0.08 + 0.156 - r * 0.104, 0.03, ch === '#' ? (r + c) % 2 ? CORAL : 0xd9584a : 0x1c3b63, false);
  }));
  b.box(0.012, 0.42, 0.012, 0, 0.08, 0.032, 0xf4f3ef, false); // the split
  // Right half: the same ball, smooth, with a highlight.
  b.box(0.39, 0.42, 0.01, 0.2, 0.08, 0.03, 0x223f66, false);
  b.cyl(0.14, 0.012, 0.2, 0.08, 0.04, CORAL, 'z', false, 32);
  b.cyl(0.04, 0.012, 0.16, 0.13, 0.045, 0xffd2c8, 'z', false, 16);
  b.cbox(0.86, 0.5, 0.05, 0, 0.08, 0);
  b.cbox(0.06, 0.24, 0.05, 0, -0.19, -0.04);
  b.cbox(0.34, 0.03, 0.22, 0, -0.32, 0);
  return { name: 'split-screen monitor', ...b, variants: {} };
}

export function clipboard(t: number): Kind {
  const b = builder(t);
  // Lying flat, clip at the back: a test checklist with three green ticks.
  b.box(0.44, 0.025, 0.6, 0, 0, 0, 'board');
  b.box(0.38, 0.006, 0.5, 0, 0.016, 0.02, 0xfdfcf8, false); // paper
  b.box(0.18, 0.05, 0.08, 0, 0.03, -0.27, STEEL); // clip
  for (let i = 0; i < 3; i++) {
    const z = -0.1 + i * 0.15;
    b.boxR(0.055, 0.008, 0.024, -0.15, 0.022, z + 0.015, new THREE.Euler(0, -0.6435, 0), 0x2bb35a);
    b.boxR(0.12, 0.008, 0.024, -0.093, 0.022, z - 0.017, new THREE.Euler(0, 0.9098, 0), 0x2bb35a);
    b.box(0.17, 0.006, 0.02, 0.07, 0.021, z, 0x9ea3ad, false); // test name
  }
  b.cbox(0.44, 0.05, 0.6);
  return { name: 'clipboard', ...b, variants: { board: [0xb07a45, 0x8a5a32] } };
}

export function docsBooklet(t: number): Kind {
  const b = builder(t);
  // An open booklet lying flat: { } on the left page, text on the right.
  b.box(0.76, 0.03, 0.52, 0, 0, 0, 'cover');
  b.box(0.35, 0.035, 0.48, -0.18, 0.03, 0, 0xfbf9f2);
  b.box(0.35, 0.035, 0.48, 0.18, 0.03, 0, 0xfbf9f2);
  b.box(0.012, 0.006, 0.48, 0, 0.05, 0, 0xc9c2ad, false); // crease
  const brace = (x: number, dir: number) => {
    b.box(0.022, 0.006, 0.1, x, 0.05, -0.075, BLUE, false);
    b.box(0.022, 0.006, 0.1, x, 0.05, 0.075, BLUE, false);
    b.box(0.04, 0.006, 0.022, x + 0.02 * dir, 0.05, -0.125, BLUE, false);
    b.box(0.04, 0.006, 0.022, x + 0.02 * dir, 0.05, 0.125, BLUE, false);
    b.box(0.04, 0.006, 0.022, x - 0.02 * dir, 0.05, 0, BLUE, false);
  };
  brace(-0.25, 1);
  brace(-0.11, -1);
  for (let i = 0; i < 4; i++) b.box(i % 2 ? 0.18 : 0.24, 0.006, 0.022, 0.17 - (i % 2 ? 0.03 : 0), 0.05, -0.12 + i * 0.08, 0x9ea3ad, false);
  b.cbox(0.76, 0.07, 0.52, 0, 0.02, 0);
  return { name: 'docs booklet', ...b, variants: { cover: [BLUE, TEAL, CORAL] } };
}

export function bunny(t: number): Kind {
  const b = builder(t);
  // Our own homage to the classic graphics test bunny, built like the rest of the set from
  // chunky boxes: sitting, hunched, a box head, flat slab ears swept back, a cube tail. Faces +x.
  const E = (x = 0, y = 0, z = 0) => new THREE.Euler(x, y, z);
  b.box(0.32, 0.26, 0.32, -0.1, 0.13, 0, 'fur'); // haunch
  b.boxR(0.24, 0.24, 0.32, -0.15, 0.22, 0, E(0, 0, 0.75), 'fur', true); // rump, bevelled round the back
  b.boxR(0.28, 0.22, 0.28, 0.07, 0.24, 0, E(0, 0, -0.45), 'fur', true); // hunched back and chest
  b.boxR(0.2, 0.16, 0.18, 0.25, 0.38, 0, E(0, 0, -0.2), 'fur', true); // head
  b.boxR(0.07, 0.09, 0.12, 0.36, 0.35, 0, E(0, 0, -0.2), 'fur', true); // muzzle
  for (const s of [-1, 1]) {
    b.boxR(0.3, 0.03, 0.075, 0.07, 0.5, 0.05 * s, E(0.12 * s, -0.1 * s, -0.55), 'fur', true); // ear, swept back
    b.boxR(0.22, 0.012, 0.035, 0.075, 0.518, 0.05 * s, E(0.12 * s, -0.1 * s, -0.55), 0xf2b8bf); // inner ear
    b.box(0.1, 0.05, 0.07, 0.22, 0.025, 0.07 * s, 'fur'); // front paw
    b.box(0.22, 0.06, 0.08, -0.07, 0.03, 0.15 * s, 'fur'); // hind foot
    b.box(0.03, 0.03, 0.012, 0.3, 0.41, 0.092 * s, 0x1b1b24, false); // eye
  }
  b.box(0.02, 0.025, 0.04, 0.4, 0.355, 0, 0xf2a0a8, false); // nose
  b.box(0.09, 0.09, 0.09, -0.29, 0.22, 0, 0xfdfcf8); // tail
  b.cbox(0.7, 0.5, 0.36, 0, 0.25, 0);
  return { name: 'bunny', ...b, variants: { fur: [0xece4d6, 0xe8dcc8] } };
}

// Fillers, about half the size of the rest.





/** The objects that make up the hero pile, in pile order. */
export const PILE_KINDS = [
  portafilter, dslr, stickyNote, piBoard,
  drone, cinemaCamera, telephoto, indexCard, marker,
  terminal, bikeComputer, gpu,
  phone, vrHeadset, splitMonitor, clipboard, docsBooklet, bunny,
];
