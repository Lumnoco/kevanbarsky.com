// What the home page grid draws (KEV-566), shared by hero-grid.ts and scripts/make-line-objects.mjs.
// `file` is the model in public/models/objects; `yaw` its turn and `pitch` the angle it's seen from above
// (degrees); `href` the page it opens; `hidden` the parts that only show while it moves on Projects;
// `drop` the materials left out: glass that would cover a screen, and paper fibres;
// `error` how far trimming may move a surface (a share of its size), lower for fine print.
// Anything never seen from its angle is trimmed away, so after any change but `href`: node scripts/make-line-objects.mjs
const digits = (name: string) => Array.from({ length: 10 }, (_, i) => `${name}-${i}`);

export interface LineObject { file: string; yaw: number; pitch: number; href: string; hidden?: string[]; drop?: string[]; error?: number }

export const LINE_OBJECTS: LineObject[] = [
  { file: 'still-camera', yaw: -32, pitch: 16, href: '/projects/film/' },
  { file: 'espresso-machine', yaw: -32, pitch: 16, href: '/projects/exact-extract/', hidden: ['playhead', 'button-stop', 'figure-dot', ...digits('figure')] },
  { file: 'headset', yaw: -30, pitch: 18, href: '/projects/build/' },
  { file: 'drone', yaw: -30, pitch: 32, href: '/projects/film/' },
  { file: 'mini-rack', yaw: -32, pitch: 16, href: '/projects/tinker/#home-pi' },
  { file: 'monitor', yaw: -28, pitch: 14, href: '/projects/build/', drop: ['frontglass', 'picture'], error: 0.001 },
  { file: 'cinema-camera', yaw: -50, pitch: 14, href: '/projects/film/' },
  { file: 'handlebars', yaw: -30, pitch: 35, href: '/projects/tinker/#garmin-ride', hidden: ['map-far', 'speed-dot', ...digits('speed')] },
  { file: 'terminal', yaw: -30, pitch: 18, href: '/projects/build/', hidden: [0, 1, 2, 3, 5, 6, 7].map((i) => `type-${i}`), error: 0.0007 },
  { file: 'plasma-light', yaw: -35, pitch: 14, href: '/projects/film/' },
  { file: 'sewing-machine', yaw: -28, pitch: 18, href: '/projects/bag-designer/' },
  { file: 'graphics-card', yaw: -30, pitch: 40, href: '/projects/build/', error: 0.0005 },
  { file: 'slate', yaw: -25, pitch: 60, href: '/projects/film/', drop: ['ledoff'] },
  { file: 'speaker', yaw: -30, pitch: 18, href: '/projects/tinker/' },
  { file: 'scanner', yaw: -30, pitch: 20, href: '/projects/build/' },
  { file: 'telephoto', yaw: -60, pitch: 18, href: '/projects/film/' },
  { file: 'phone', yaw: -25, pitch: 60, href: '/projects/build/', drop: ['frontglass'] },
  { file: 'clipboard', yaw: -25, pitch: 60, href: '/projects/build/', hidden: ['tick'], drop: ['fibre', 'fibrepale', 'rubbed', 'scuff'], error: 0.0007 },
];
