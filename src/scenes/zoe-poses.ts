// Eight equally spaced keys, starting at the left hind strike. Heights in
// thousandths of a model unit, angles in milliradians. Positive curl gathers
// the shoulders toward the hips. Paw tracks span toe-off to the next landing.
const clips = {
  walk: {
    rise: [1, -6, 0, 7, 1, -6, 0, 7],
    pitch: [10, 18, -4, -12, 10, 18, -4, -12],
    curl: [10, 18, -6, -12, 10, 18, -6, -12],
    fore: [0, 10, 30, 43, 39, 26, 15, 6, 0],
    hind: [0, 8, 21, 32, 35, 29, 16, 5, 0],
  },
  trot: {
    rise: [15, -3, -16, -1, 15, -3, -16, -1],
    pitch: [-7, -12, 5, 14, -7, -12, 5, 14],
    curl: [-24, 8, 36, 2, -24, 8, 36, 2],
    fore: [0, 14, 43, 62, 55, 42, 24, 8, 0],
    hind: [0, 12, 32, 49, 55, 45, 24, 7, 0],
  },
  canter: {
    rise: [14, -9, -15, -4, 8, 0, -7, 21],
    pitch: [56, 92, 68, 4, -46, -70, -39, 12],
    curl: [92, 22, -74, -128, -105, 5, 116, 152],
    fore: [0, 18, 56, 85, 76, 51, 32, 9, 0],
    hind: [0, 14, 38, 66, 76, 59, 31, 10, 0],
  },
  gallop: {
    // Hind load, drive, extension, fore catch, compression, gathered flight.
    rise: [12, -16, -4, 19, 2, -18, 5, 43],
    pitch: [60, 124, 98, 8, -76, -97, -43, 24],
    curl: [164, 20, -162, -245, -173, 28, 233, 289],
    fore: [0, 25, 79, 112, 103, 74, 48, 15, 0],
    hind: [0, 20, 53, 90, 106, 84, 45, 13, 0],
  },
};

export type Gait = keyof typeof clips;
export type Blend = (sample: (g: Gait) => number) => number;

// Cubic Hermite interpolation. Cyclic body tracks have matching derivatives
// across the seam; swing tracks meet the ground with zero vertical velocity.
function sample(keys: number[], phase: number, loop = true) {
  const pos = phase * 8;
  const i = Math.floor(pos), t = pos - i;
  const key = (n: number) => keys[loop ? (n + 8) % 8 : Math.max(0, Math.min(8, n))];
  const a = key(i), b = key(i + 1);
  const m = !loop && i === 0 ? 0 : (b - key(i - 1)) / 2;
  const n = !loop && i === 7 ? 0 : (key(i + 2) - a) / 2;
  return (a + t * (m + t * (3 * (b - a) - 2 * m - n + t * (2 * (a - b) + m + n)))) / 1000;
}

export function trunkPose(blend: Blend, cycle: number, moving: number) {
  const track = (name: 'rise' | 'pitch' | 'curl', lag = 0) =>
    moving * blend(g => sample(clips[g][name], cycle - lag));
  return { rise: track('rise'), pitch: track('pitch'), lumbar: track('curl'), thoracic: track('curl', 0.075) };
}

export function pawLift(blend: Blend, front: boolean, swing: number) {
  return blend(g => sample(front ? clips[g].fore : clips[g].hind, swing, false));
}
