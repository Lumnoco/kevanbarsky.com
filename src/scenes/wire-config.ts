// Tunable settings for the MIN-mode hero (KEV-417). Adjust them live at /dev/wire (dev server
// only), press "Copy settings", and paste the result over WIRE_DEFAULTS below.

/** Pitch, roll, yaw in degrees, applied to one object before the view angle. */
export type Pose = [pitch: number, roll: number, yaw: number];

export interface WireConfig {
  /** Px between objects along and across rows, desktop and phone. */
  cell: number;
  cellMobile: number;
  /** Object size as a fraction of `cell` (bounding-sphere radius). */
  size: number;
  /** Px per second along the 45° rows; rows alternate direction. */
  speed: number;
  /** How far each row's sequence is shifted, so objects don't line up down the columns. */
  rowShift: number;
  /** Camera tilt in degrees: 90 looks straight down, 35 is classic isometric. */
  view: number;
  /** Object names in the order they repeat along a row. Names left out are appended. */
  order: string[];
  /** Objects left out of the pattern. */
  hidden: string[];
  /** Per-object pose, by name. Missing means [0, 0, 0]. */
  poses: Record<string, Pose>;
  /** Trampoline hover: the cursor presses a dent into the sheet the objects sit on. */
  dip: Dip;
}

export interface Dip {
  /** Px: how wide the dent is. 0 turns the effect off. */
  radius: number;
  /** How much smaller an object at the bottom of the dent is drawn (0.2 = 20% smaller). */
  scale: number;
  /** Px an object slides toward the cursor at the bottom. */
  pull: number;
  /** Degrees an object leans into the slope. */
  tilt: number;
  /** Spring stiffness: higher snaps faster. */
  spring: number;
  /** Spring damping: lower wobbles more. */
  damp: number;
}

// Tuned by Kevan at /dev/wire, 2026-11-13.
export const WIRE_DEFAULTS: WireConfig = {
  cell: 150,
  cellMobile: 118,
  size: 0.45,
  speed: 20,
  rowShift: 4,
  view: 90,
  order: [
    'medium format camera', 'portafilter', 'sticky note pad', 'pi board', 'drone', 'telephoto lens',
    'bike computer', 'index cards', 'cinema camera', 'marker', 'terminal', 'graphics card',
    'phone', 'vr headset', 'split-screen monitor', 'clipboard', 'docs booklet', 'bunny',
  ],
  hidden: ['marker', 'phone', 'index cards', 'telephoto lens', 'clipboard', 'split-screen monitor'],
  poses: {
    'medium format camera': [0, 90, -90],
    'split-screen monitor': [-90, 0, 0],
    'bike computer': [-90, 0, 0],
    bunny: [-90, 45, -45],
    'graphics card': [0, 0, 180],
    'cinema camera': [90, 180, 0],
    'sticky note pad': [0, 0, 180],
    drone: [-90, 0, 0],
    terminal: [-90, 0, 0],
    'vr headset': [-90, 0, 0],
  },
  dip: { radius: 340, scale: 0.14, pull: 14, tilt: 18, spring: 90, damp: 11 },
};
