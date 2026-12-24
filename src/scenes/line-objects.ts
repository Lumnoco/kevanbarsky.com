// What the home page grid draws (KEV-566), shared by hero-grid.ts and scripts/make-line-objects.mjs.
// `file` is the model in public/models/objects; `yaw` its turn and `pitch` the angle it's seen from above
// (degrees); `href` the page it opens; `hidden` the parts that only show while it moves on Projects;
// `only` takes one part of the model;
// `tones` sets a material's lightness (0.3 to 0.92) where black on black would draw no line;
// `contrast` turns a material's print and pictures into plain light and dark;
// `crisp` gives rounded edges a line; `size` enlarges it on the page;
// `drop` the materials left out: glass that would cover a screen, and paper fibres;
// `error` how far trimming may move a surface (a share of its size), lower for fine print.
// Anything never seen from its angle is trimmed away, so after any change but `href`: node scripts/make-line-objects.mjs
const digits = (name: string) => Array.from({ length: 10 }, (_, i) => `${name}-${i}`);

export interface LineObject { file: string; only?: string; yaw: number; pitch: number; href: string; hidden?: string[]; drop?: string[]; tones?: Record<string, number>; contrast?: string[]; crisp?: boolean; size?: number; error?: number }

export const LINE_OBJECTS: LineObject[] = [
  { file: 'still-camera', yaw: -32, pitch: 16, href: '/projects/film/', drop: ['frontglass'], tones: { grip: 0.55, lens: 0.46 }, crisp: true, error: 0.0006 },
  { file: 'espresso-machine', yaw: -26, pitch: 16, href: '/projects/exact-extract/', hidden: ['playhead', 'button-stop', 'figure-dot', ...digits('figure')], contrast: ['picture'], crisp: true, size: 1.2, error: 0.0004 },
  { file: 'headset', yaw: -30, pitch: 18, href: '/projects/build/' },
  { file: 'drone', yaw: -30, pitch: 32, href: '/projects/film/' },
  { file: 'mini-rack', yaw: -32, pitch: 16, href: '/projects/tinker/#home-pi' },
  { file: 'monitor', yaw: -28, pitch: 14, href: '/projects/build/', drop: ['frontglass', 'picture'], error: 0.001 },
  { file: 'cinema-camera', yaw: -50, pitch: 14, href: '/projects/film/', error: 0.003 },
  { file: 'handlebars', only: 'computer', yaw: -22, pitch: 62, href: '/projects/tinker/#garmin-ride', hidden: ['map-far', 'speed-dot', ...digits('speed')], drop: ['frontglass'], crisp: true, error: 0.0005 },
  { file: 'terminal', yaw: -30, pitch: 18, href: '/projects/build/', hidden: [0, 1, 2, 3, 5, 6, 7].map((i) => `type-${i}`), error: 0.0007 },
  { file: 'plasma-light', yaw: -35, pitch: 14, href: '/projects/film/' },
  { file: 'sewing-machine', yaw: -28, pitch: 18, href: '/projects/bag-designer/' },
  { file: 'graphics-card', yaw: -30, pitch: 40, href: '/projects/build/', error: 0.0005 },
  { file: 'slate', yaw: -25, pitch: 60, href: '/projects/film/', drop: ['ledoff'], tones: { led: 0.75, wood: 0.78, rawwood: 0.78, green: 0.62, yellow: 0.9, blue: 0.62, red: 0.9, chipwhite: 0.62, grey1: 0.9, grey2: 0.62, grey3: 0.9 }, crisp: true, error: 0.0004 },
  { file: 'speaker', yaw: -30, pitch: 18, href: '/projects/tinker/', tones: { surround: 0.6, lens: 0.5, dome: 0.8 }, crisp: true, error: 0.0004 },
  { file: 'scanner', yaw: -30, pitch: 20, href: '/projects/build/' },
  { file: 'telephoto', yaw: -60, pitch: 18, href: '/projects/film/' },
  { file: 'phone', yaw: -25, pitch: 60, href: '/projects/build/', drop: ['frontglass'], tones: { sgrid: 0.6, sctop: 0.92, scleft: 0.74, scright: 0.56, sbtop: 0.92, sbleft: 0.74, sbright: 0.56 }, crisp: true, error: 0.0004 },
  { file: 'clipboard', yaw: -25, pitch: 60, href: '/projects/build/', hidden: ['tick'], drop: ['fibre', 'fibrepale', 'rubbed', 'scuff'], error: 0.0007 },
];
