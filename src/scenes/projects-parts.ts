// Personal projects chapter objects (KEV-416): things Kevan builds on his own time, as generic
// shapes of our own built from primitives like the rest of the pile. No brand marks.
// Each rests on y = 0-ish; +z faces the viewer. The portafilter and Pi board come from the pile.
import * as THREE from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { BLACK, CORAL, MUSTARD, STEEL, STEEL_DARK, TEAL, BLUE, bikeComputer, builder, type Kind } from './pile-parts';

const DARK = 0x1e1f25;

/** The bag pattern designer: a small MYOG zip pouch, rounded top, double zipper sliders with pull tabs. */
export function bag(t: number): Kind {
  const b = builder(t);
  const W = 0.72, H = 0.36, D = 0.26, R = D / 2;
  const TOP = H + R; // top of the rounded lid
  b.box(W, 0.07, D + 0.006, 0, 0.035, 0, 'base'); // bottom panel in a tougher fabric
  b.box(W, H - 0.07, D, 0, 0.07 + (H - 0.07) / 2, 0, 'body');
  b.cyl(R, W, 0, H, 0, 'body', 'x'); // the rounded top
  // Front pocket panel with a stitch line across its top.
  b.box(W * 0.78, H * 0.62, 0.012, 0, 0.07 + H * 0.31, R + 0.006, 'panel');
  b.box(W * 0.74, 0.008, 0.004, 0, 0.07 + H * 0.58, R + 0.014, 0xf4f3ef, false);
  // Zipper along the crown: tape, teeth, two sliders meeting near the middle, each with a pull.
  b.box(W * 0.96, 0.008, 0.06, 0, TOP + 0.002, 0, DARK, false);
  for (let x = -W * 0.46; x <= W * 0.46; x += 0.028) b.box(0.012, 0.012, 0.03, x, TOP + 0.008, 0, STEEL_DARK, false);
  for (const s of [-1, 1]) {
    const x = s * 0.045;
    b.box(0.06, 0.035, 0.07, x, TOP + 0.02, 0, STEEL);
    // The pull: a cord tab draped forward over the lid.
    b.boxR(0.032, 0.012, 0.15, x, TOP - 0.03, 0.08, new THREE.Euler(0.7, 0, 0), 'pull', true);
  }
  // Webbing loop at one end.
  b.box(0.03, 0.12, 0.07, W / 2 + 0.015, H * 0.75, 0, BLACK);
  b.cbox(W + 0.03, H, D, 0, H / 2, 0);
  b.ccyl(R, W, 0, H, 0, 'x');
  return {
    name: 'bag', ...b,
    variants: { body: [MUSTARD, TEAL, CORAL, 0x6b7a3a], panel: [0x3a3d44, 0xefe6d8], base: [BLACK, 0x45474f], pull: [CORAL, MUSTARD, BLUE] },
  };
}

type Pt = [number, number]; // (x, z) on the desk

/** Grows a convex polygon outward by d (miter offset). */
function grow(pts: Pt[], d: number): Pt[] {
  const sign = THREE.ShapeUtils.isClockWise(pts.map(([x, z]) => new THREE.Vector2(x, z))) ? -1 : 1;
  const n = pts.length;
  return pts.map((p, i) => {
    const a = pts[(i + n - 1) % n], c = pts[(i + 1) % n];
    const n1 = new THREE.Vector2(p[1] - a[1], -(p[0] - a[0])).normalize();
    const n2 = new THREE.Vector2(c[1] - p[1], -(c[0] - p[0])).normalize();
    const m = n1.clone().add(n2).normalize();
    const k = d / Math.max(0.3, m.dot(n1));
    return [p[0] - sign * m.x * k, p[1] - sign * m.y * k];
  });
}

/**
 * A flat piece lying on the desk: `shape(g)` draws its outline in (x, z) grown by g, extruded
 * h tall from y0. The ink shell is the same outline grown by the outline thickness.
 */
function flat(b: ReturnType<typeof builder>, t: number, shape: (g: number) => THREE.Shape, y0: number, h: number, color: string | number) {
  // Indexed, like the builder's boxes and cylinders, so bake() can merge them all into one mesh.
  const geo = (g: number, hh: number) => mergeVertices(new THREE.ExtrudeGeometry(shape(g), { depth: hh, bevelEnabled: false, curveSegments: 20 }));
  const at = (y: number) => new THREE.Matrix4().compose(new THREE.Vector3(0, y, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.PI / 2, 0, 0)), new THREE.Vector3(1, 1, 1));
  // The extrusion's local y becomes world -z, so shapes are drawn with z negated.
  b.parts.push({ geo: geo(0, h), shell: null, matrix: at(y0), color });
  const shell = geo(t, h + 2 * t);
  shell.applyMatrix4(new THREE.Matrix4().makeTranslation(0, 0, -t));
  b.parts[b.parts.length - 1].shell = shell;
}
const poly = (pts: Pt[]) => (g: number) => new THREE.Shape(grow(pts, g).map(([x, z]) => new THREE.Vector2(x, -z)));
const loop = (cx: number, cz: number, rx: number, rz: number, ix: number, iz: number) => (g: number) => {
  const s = new THREE.Shape();
  s.absellipse(cx, -cz, rx + g, rz + g, 0, Math.PI * 2, false, 0);
  const hole = new THREE.Path();
  hole.absellipse(cx, -cz, Math.max(0.005, ix - g), Math.max(0.005, iz - g), 0, Math.PI * 2, true, 0);
  s.holes.push(hole);
  return s;
};

/** Fabric shears for cutting patterns, lying flat and slightly open, blades to the right. */
export function scissors(t: number): Kind {
  const b = builder(t);
  const turn = (pts: Pt[], a: number): Pt[] => pts.map(([x, z]) => [x * Math.cos(a) - z * Math.sin(a), x * Math.sin(a) + z * Math.cos(a)]);
  const blade: Pt[] = [[-0.07, -0.012], [0.02, 0.05], [0.32, 0.036], [0.68, 0.002]];
  // Lower blade first (darker steel), then the upper one over it.
  flat(b, t, poly(turn(blade.map(([x, z]) => [x, -z]), 0.06)), 0.012, 0.016, STEEL_DARK);
  flat(b, t, poly(turn(blade, -0.06)), 0.03, 0.016, STEEL);
  // Shanks and handle loops: a small round thumb loop and a long oval finger loop.
  flat(b, t, poly([[-0.03, 0.0], [0.0, 0.03], [-0.2, 0.15], [-0.25, 0.1]]), 0.0, 0.05, 'handle');
  flat(b, t, poly([[-0.03, 0.0], [0.0, -0.03], [-0.2, -0.16], [-0.25, -0.11]]), 0.0, 0.05, 'handle');
  flat(b, t, loop(-0.31, 0.15, 0.09, 0.08, 0.058, 0.05), 0.0, 0.05, 'handle');
  flat(b, t, loop(-0.36, -0.17, 0.16, 0.1, 0.12, 0.062), 0.0, 0.05, 'handle');
  b.cyl(0.026, 0.02, 0, 0.055, 0, STEEL, 'y', true, 12); // pivot screw
  b.cbox(0.75, 0.06, 0.12, 0.3, 0.03, 0);
  b.cbox(0.36, 0.05, 0.56, -0.3, 0.025, 0);
  return { name: 'scissors', ...b, variants: { handle: [CORAL, BLACK, TEAL, MUSTARD] } };
}

/** The home-audio bridge: a powered studio monitor, a tweeter in its waveguide over a white woofer. */
export function speaker(t: number): Kind {
  const b = builder(t);
  const W = 0.44, H = 0.68, D = 0.4;
  const F = D / 2; // front face
  b.box(W, H, D, 0, H / 2, 0, 'body');
  // Tweeter: a shallow round waveguide with the dome inside, and its fixing screws.
  const ty = H - 0.17;
  b.cyl(0.13, 0.02, 0, ty, F + 0.01, DARK, 'z');
  b.cyl(0.095, 0.012, 0, ty, F + 0.022, 0x16171c, 'z', false);
  b.cyl(0.035, 0.03, 0, ty, F + 0.02, 0x3a3d44, 'z', false); // dome
  // Woofer: a thick black surround, the white cone, a grey dust cap and eight screws round the rim.
  const wy = 0.25;
  b.cyl(0.19, 0.03, 0, wy, F + 0.015, DARK, 'z');
  b.cyl(0.155, 0.012, 0, wy, F + 0.033, 0x16171c, 'z', false);
  b.cyl(0.135, 0.012, 0, wy, F + 0.038, 'cone', 'z', false);
  b.cyl(0.055, 0.02, 0, wy, F + 0.04, 0xd5d8de, 'z', false); // dust cap
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2 + Math.PI / 8;
    b.cyl(0.009, 0.008, Math.cos(a) * 0.172, wy + Math.sin(a) * 0.172, F + 0.032, STEEL_DARK, 'z', false, 8);
  }
  b.box(0.018, 0.018, 0.006, W / 2 - 0.045, 0.045, F + 0.003, 0xf4f3ef, false); // power light
  b.cbox(W, H, D, 0, H / 2, 0);
  return { name: 'speaker', ...b, variants: { body: [BLACK, 0xefe6d8], cone: [0xf4f3ef, 0xf2b33d] } };
}

/** The ride app: the pile's bike computer, laid flat on its back with the map facing up. */
export function bikeComputerFlat(t: number): Kind {
  const pc = bikeComputer(t);
  const R = new THREE.Matrix4().makeRotationX(-Math.PI / 2); // (x, y, z) -> (x, z, -y)
  return {
    ...pc,
    name: 'bike computer flat',
    parts: pc.parts.map((p) => ({ ...p, matrix: R.clone().multiply(p.matrix) })),
    colliders: pc.colliders.map((c) => c.kind === 'box'
      ? { kind: 'box', half: [c.half[0], c.half[2], c.half[1]], pos: [c.pos[0], c.pos[2], -c.pos[1]] }
      : c),
  };
}

export const PROJECTS_KINDS = [bag, scissors, speaker, bikeComputerFlat];
