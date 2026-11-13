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
}

export const WIRE_DEFAULTS: WireConfig = {
  cell: 104,
  cellMobile: 76,
  size: 0.44,
  speed: 14,
  rowShift: 7,
  view: 90,
  order: [
    'portafilter', 'medium format camera', 'sticky note pad', 'pi board', 'drone', 'cinema camera',
    'telephoto lens', 'index cards', 'marker', 'terminal', 'graphics card', 'bike computer',
    'phone', 'vr headset', 'split-screen monitor', 'clipboard', 'docs booklet', 'bunny',
  ],
  hidden: [],
  poses: {},
};
