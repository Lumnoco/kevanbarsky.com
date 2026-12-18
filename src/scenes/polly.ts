// Polly's Escape (KEV-431): the hidden /polly side scroller. A plain 2D canvas at 320×180, scaled
// up with no smoothing; a fixed-step loop; one button (jump, hold for higher). Polly runs on her own
// through each level, dodging what she hates and grabbing toys, which are power-ups. Getting hit
// never ends the game, and never costs a toy: it only ends the power that's running.
// The page (src/pages/polly.astro) owns the DOM: cards, buttons, input, the aria-live region.
import { buildFrames, tint, type Frames, type ToyKind } from './polly-sprites';
import { buildObstacles, touchUp, rect, disc, resumeSheet, W, H, GROUND, LEVELS, type Level, type ObKind, type ObArt } from './polly-levels';

export type Phase = 'loading' | 'title' | 'card' | 'run' | 'exit' | 'escape' | 'cleared' | 'finale' | 'done';
export interface PollyOptions {
  canvas: HTMLCanvasElement;
  /** The phase changed: the page shows the matching card. */
  onPhase?(phase: Phase, level: Level): void;
  /** Something to read out (aria-live). */
  onAnnounce?(text: string): void;
  /** Polly reached this level (the page remembers it for "Continue"). */
  onReached?(level: number): void;
  /** Finale: where the "Dad's resume" bubble should point (canvas CSS px), and whether to show it. */
  onBubble?(x: number, y: number, show: boolean): void;
  /** Finale: the last beat is over (the page opens the resume). */
  onFinale?(): void;
  /** Still mode (reduced motion): no loop; the page asks for frames with snapshot(). */
  still?: boolean;
  /** Where the level PNGs live (default /polly/). */
  assets?: string;
}
export interface PollyGame {
  /** The one button went down / up (tap, click, Space, ↑, W). */
  press(): void;
  release(): void;
  /** Is this point (client px) on Polly? The title screen uses it for her snarl. */
  hitPolly(clientX: number, clientY: number): boolean;
  /** Start a level (1-based). `keep` carries the toy row over from the level before. */
  start(level?: number, keep?: boolean): Promise<void>;
  /** Leave a title card early. */
  advance(): void;
  pause(on: boolean): void;
  readonly paused: boolean;
  readonly phase: Phase;
  /** Dev aids: state, manual stepping, jumping ahead, and a bot that plays. */
  debug(): unknown;
  step(seconds: number): void;
  seek(levelX: number): void;
  autoplay(on: boolean): void;
  give(kind: ToyKind): void;
  /** Paint one still frame: a level at a level x with Polly mid-jump, or the finale tug-of-war. */
  snapshot(level: number | 'finale', x?: number): Promise<HTMLCanvasElement>;
  dispose(): void;
}

const DT = 1 / 120;          // fixed physics step
const SPEED = 64;            // px/s: a level of 3,840 px takes about a minute
const GRAV = 600;              // floaty: she's all legs
const JUMP_V = 290;          // full hold: ~70 px high, ~1 s in the air
const CUT_V = 110;           // releasing early cuts the rise to this
const MIN_RISE = 0.1;        // a tap still rises at least this long (~37 px)
const COYOTE = 0.08, BUFFER = 0.1;
const POWER_T = 4;
const PX = 52;               // Polly's home screen x (sprite left)
const TOY_ORDER: ToyKind[] = ['bone', 'cheese', 'eagle', 'dragon', 'mug'];

interface Ob { kind: ObKind; x: number; y: number; vx: number; vy: number; state: 'wait' | 'fly' | 'still' | 'gone'; t: number; art: ObArt; i: number; spin: number }
interface Toy { kind: ToyKind; x: number; y: number; taken: boolean }
interface Part { x: number; y: number; vx: number; vy: number; life: number; max: number; c: string; r: number; g: number; screen: boolean }

const DIGITS = ['111101101101111', '010110010010111', '111001111100111', '111001111001111', '101101111001001', '111100111001111', '111100111101111', '111001010010010', '111101111101111', '111101111001111'];

export async function startPolly(opt: PollyOptions): Promise<PollyGame> {
  const view = opt.canvas;
  const vg = view.getContext('2d')!;
  const buf = document.createElement('canvas');
  buf.width = W; buf.height = H;
  const g = buf.getContext('2d')!;
  g.imageSmoothingEnabled = false;
  const F: Frames = buildFrames();
  const white = tint(F.idle, '#ffffff');
  const OB = buildObstacles();
  const arts = new Map<string, { room: HTMLCanvasElement; outside: HTMLCanvasElement; fore: HTMLCanvasElement }>();

  async function loadArt(lv: Level) {
    const hit = arts.get(lv.strip);
    if (hit) return hit;
    const load = (name: string) => new Promise<HTMLImageElement>((res, rej) => {
      const im = new Image();
      im.onload = () => res(im); im.onerror = rej;
      im.src = `${opt.assets ?? '/polly/'}${lv.strip}-${name}.png`;
    });
    const [room, outside, fore] = await Promise.all([load('room'), load('outside'), load('fore')]);
    const toCanvas = (im: HTMLImageElement) => { const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; c.getContext('2d')!.drawImage(im, 0, 0); return c; };
    const a = { room: touchUp(room), outside: toCanvas(outside), fore: toCanvas(fore) };
    arts.set(lv.strip, a);
    return a;
  }

  // ---------------- state ----------------
  let level = LEVELS[0];
  let art = await loadArt(level);
  let phase: Phase = 'title';
  let paused = false;
  let scroll = 0, worldT = 0, phaseT = 0, clock = 0;
  const P = { x: PX, y: GROUND, vy: 0, ground: true, coyote: 0, buffer: 0, held: false, rise: 0, knock: 0, inv: 0, face: 0, run: 0 };
  let obs: Ob[] = [], toys: Toy[] = [], parts: Part[] = [];
  const count: Record<ToyKind, number> = { bone: 0, cheese: 0, eagle: 0, dragon: 0, mug: 0 };
  let power: { kind: ToyKind; t: number } | null = null;
  let hits = 0, bot = false, botHold = 0;
  const hitLog: string[] = [];
  let snarl = 0, yawnT = 0;

  function reset(lv: Level) {
    level = lv;
    scroll = 0; worldT = 0;
    Object.assign(P, { x: PX, y: GROUND, vy: 0, ground: true, coyote: 0, buffer: 0, held: false, rise: 0, knock: 0, inv: 0, face: 0 });
    obs = lv.obstacles.map((o, i) => {
      const a = OB[o.kind];
      // brushes hang in the air like gulls (vy holds their base altitude)
      const base = o.kind === 'brush' ? 114 + (i % 3) * 5 : 0;
      return { kind: o.kind, x: o.x, y: o.kind === 'brush' ? base : GROUND, vx: 0, vy: base, state: o.kind === 'towel' ? 'wait' : 'still', t: 0, art: a, i, spin: 0 } as Ob;
    });
    toys = lv.toys.map((t) => ({ ...t, taken: false }));
    parts = []; power = null;
  }
  reset(level);

  function setPhase(p: Phase) {
    phase = p; phaseT = 0;
    opt.onPhase?.(p, level);
  }

  // ---------------- particles ----------------
  const puff = (x: number, y: number, n: number, c: string, sp = 40, life = 0.6, r = 1, gr = 0, screen = false) => {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * Math.PI * 2, v = sp * (0.4 + Math.random() * 0.6);
      parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life, max: life, c, r, g: gr, screen });
    }
  };

  // ---------------- input ----------------
  function press() {
    if (P.held) return;
    P.held = true;
    if (phase === 'run' || phase === 'card') { P.buffer = BUFFER; }
    if (phase === 'card' && phaseT > 0.25) beginRun();
  }
  function release() {
    P.held = false;
    if (P.vy < -CUT_V && P.rise >= MIN_RISE && power?.kind !== 'eagle') P.vy = -CUT_V;
  }

  function beginRun() {
    P.buffer = 0;
    setPhase('run');
    opt.onAnnounce?.(`Level ${level.n}: ${level.title}. Polly is running through ${level.place}. Press Space or tap to jump; hold to jump higher.`);
  }

  // ---------------- simulation ----------------
  const hitbox = () => ({ l: scroll + P.x + 14, r: scroll + P.x + 27, t: P.y - 17, b: P.y - 1 });
  const grabbox = () => ({ l: scroll + P.x + 8, r: scroll + P.x + 34, t: P.y - 30, b: P.y });
  const obBox = (o: Ob) => {
    // forgiving boxes: a few pixels inside the art on every side
    if (o.kind === 'towel') return { l: o.x + 3, r: o.x + 15, t: o.y - 6, b: o.y };
    if (o.kind === 'umbrella' && !o.t) return { l: o.x + 12, r: o.x + 18, t: o.y - 24, b: o.y }; // still furled
    if (o.kind === 'brush') return { l: o.x + 2, r: o.x + 16, t: o.y - 7, b: o.y };
    if (o.kind === 'wave') return { l: o.x + 3, r: o.x + 43, t: o.y - 3, b: o.y };
    if (o.art.ground) return { l: o.x + 3, r: o.x + o.art.w - 3, t: o.y - 3, b: o.y };
    return { l: o.x + 3, r: o.x + o.art.w - 3, t: o.y - o.art.h + 4, b: o.y };
  };
  /** A wave washes over its strip of sand for a moment every few seconds. */
  const waveOn = (o: Ob) => Math.sin(worldT * 1.6 + o.i * 1.3) > 0.1;
  const overlap = (a: { l: number; r: number; t: number; b: number }, b: { l: number; r: number; t: number; b: number }) => a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t;

  function hurt(o: Ob) {
    if (o.kind === 'wave' && (power?.kind === 'cheese' || power?.kind === 'bone')) return; // zoomies and the shield splash straight through
    if (power?.kind === 'bone') {
      // the shield takes it: she chomps the obstacle
      o.state = 'gone'; power = null;
      puff(o.x + o.art.w / 2, o.y - 8, 14, '#ede4d0', 60, 0.5, 1, 200);
      return;
    }
    if (power?.kind === 'cheese') {
      // zoomies: it bounces off her
      o.state = 'fly'; o.vx = 160; o.vy = -220; o.spin = 1;
      puff(o.x, o.y - 8, 8, '#fff6c8', 50, 0.4);
      return;
    }
    hits++;
    hitLog.push(`${o.kind}@${o.x}${P.ground ? '' : ' air'}`);
    P.inv = 1; P.face = 0.6; P.knock = 18; P.vy = Math.min(P.vy, -150); P.ground = false;
    try { navigator.vibrate?.(60); } catch { /* not on iOS */ }
    // she keeps her toys (KEV-431, Kevan 2026-11-14), but the hit ends whatever power was running
    power = null;
    puff(scroll + P.x + 30, P.y - 22, 6, '#ffffff', 50, 0.4);
  }

  function grab(t: Toy) {
    t.taken = true; count[t.kind]++;
    power = { kind: t.kind, t: POWER_T };
    puff(t.x + 8, t.y, 12, '#fff6c8', 70, 0.5);
    if (t.kind === 'eagle') P.vy = Math.min(P.vy, -120);
  }

  function stepRun(dt: number) {
    const slow = power?.kind === 'mug' ? 0.35 : 1;
    const speed = SPEED * (power?.kind === 'cheese' ? 1.6 : 1);
    const end = level.length - W;
    worldT += dt * slow;
    scroll = Math.min(end, scroll + speed * dt);
    P.run += dt * (speed / SPEED);
    if (P.knock > 0) P.knock = Math.max(0, P.knock - 30 * dt);
    P.x = PX - P.knock;
    P.inv = Math.max(0, P.inv - dt); P.face = Math.max(0, P.face - dt);
    if (power) { power.t -= dt; if (power.t <= 0) power = null; }

    // jump: coyote time after leaving the ground, buffered presses before landing
    P.coyote = P.ground ? COYOTE : Math.max(0, P.coyote - dt);
    P.buffer = Math.max(0, P.buffer - dt);
    if (power?.kind === 'eagle') {
      // flight: holding rises, letting go glides
      if (P.held) P.vy = Math.max(-150, P.vy - 1500 * dt);
      else P.vy = Math.min(45, P.vy + 300 * dt);
      if (P.y < 46) { P.y = 46; P.vy = Math.max(0, P.vy); }
      P.buffer = 0;
    } else {
      if (P.buffer > 0 && P.coyote > 0) { P.vy = -JUMP_V; P.ground = false; P.coyote = 0; P.buffer = 0; P.rise = 0; }
      if (P.vy < 0) { P.rise += dt; if (!P.held && P.rise >= MIN_RISE && P.vy < -CUT_V) P.vy = -CUT_V; }
      P.vy += GRAV * dt;
    }
    P.y += P.vy * dt;
    if (P.y >= GROUND) { P.y = GROUND; P.vy = 0; P.ground = true; } else P.ground = false;
    if (bot) runBot(dt);

    // obstacles
    const hb = hitbox();
    for (const o of obs) {
      if (o.state === 'gone') continue;
      if (o.state === 'wait' && o.x + 120 - scroll <= W + 10) {
        o.state = 'fly'; o.x += 120; o.y = 70; o.vx = -114; o.vy = -60;
      }
      if (o.state === 'fly') {
        o.t += dt * slow;
        o.x += o.vx * dt * slow; o.vy += (o.spin ? 600 : 260) * dt * slow; o.y += o.vy * dt * slow;
        if (!o.spin && o.y >= GROUND) { o.y = GROUND; o.state = 'still'; o.art = OB.heap; puff(o.x + 9, GROUND - 2, 5, '#f2b07a', 30, 0.3); }
        if (o.spin && o.y > H + 40) o.state = 'gone';
      }
      if (o.state !== 'still' || o.spin) continue; // thrown towels only count once they land
      if (o.kind === 'umbrella' && !o.t && o.x - (scroll + P.x + 27) < 110) { o.t = 1; puff(o.x + 14, o.y - 22, 6, '#c9d2d6', 40, 0.3); }
      if (o.kind === 'file' && o.x - scroll < W + 20) o.x -= 40 * dt * slow;
      if (o.kind === 'comb' && o.x - scroll < W + 20) { o.x -= 30 * dt * slow; o.y = GROUND - Math.abs(Math.sin(worldT * 5 + o.i)) * 5; }
      if (o.kind === 'brush') o.y = o.vy + Math.sin(worldT * 2.2 + o.i) * 7;
      if (o.kind === 'wave' && !waveOn(o)) continue;
      if (o.x - scroll > W + 10 || o.x + 40 - scroll < -20) continue;
      // fire breath burns what's just ahead of her
      if (power?.kind === 'dragon' && o.kind !== 'wave') {
        const fx = scroll + P.x + 32; // the flame reaches about 34 px past her mouth
        if (o.x < fx + 34 && o.x + o.art.w > fx - 12) {
          o.state = 'gone';
          for (let i = 0; i < 4; i++) puff(o.x + o.art.w / 2, o.y - 6 - i * 3, 4, i % 2 ? '#8a8790' : '#6a6770', 26, 0.9, 2, -40);
          continue;
        }
      }
      if (P.inv > 0 || o.art.ground && !P.ground) continue;
      if (overlap(hb, obBox(o))) hurt(o);
    }
    // toys
    const gb = grabbox();
    for (const t of toys) {
      if (bot) break; // the dev bot plays without toys, to prove every obstacle can be cleared
      if (t.taken) continue;
      if (t.x - scroll < -30) continue;
      if (gb.l < t.x + 14 && gb.r > t.x && gb.t < t.y + 7 && gb.b > t.y - 7) grab(t);
    }
    // effects
    if (power?.kind === 'cheese' && Math.random() < 0.6) parts.push({ x: scroll + P.x + 6, y: P.y - 8 - Math.random() * 14, vx: -20, vy: -10, life: 0.5, max: 0.5, c: Math.random() < 0.5 ? '#fff6c8' : '#f2b84b', r: 1, g: 0, screen: false });
    if (power?.kind === 'dragon' && Math.random() < 0.9) {
      // embers thrown off the end of the flame
      const m = mouth();
      parts.push({ x: scroll + m.x + 18 + Math.random() * 14, y: m.y + (Math.random() - 0.5) * 4, vx: 90 + Math.random() * 50, vy: -10 - Math.random() * 25, life: 0.25, max: 0.25, c: Math.random() < 0.5 ? '#f2b84b' : '#e2582a', r: 1, g: -30, screen: false });
    }
    // reached the end of the house: stop scrolling and head for the exit
    if (scroll >= end && P.ground) { setPhase('exit'); power = null; }
  }

  function stepParts(dt: number) {
    const slow = power?.kind === 'mug' && phase === 'run' ? 0.35 : 1;
    for (const p of parts) { p.life -= dt * slow; p.vy += p.g * dt * slow; p.x += p.vx * dt * slow; p.y += p.vy * dt * slow; }
    parts = parts.filter((p) => p.life > 0);
  }

  function stepExit(dt: number) {
    // she trots to the exit and leaps: through the dog door, or under the blanket
    worldT += dt; P.run += dt;
    if (level.exit === 'zoe') {
      // she trots up to Zoë, who's holding the resume
      if (P.x < level.exitX) P.x = Math.min(level.exitX, P.x + 60 * dt);
      else { setPhase('finale'); opt.onAnnounce?.(level.escaped); }
      return;
    }
    const door = level.exit === 'door';
    const at = level.exitX - (door ? 6 : 16);
    if (P.x < at && P.ground) { P.x += 70 * dt; }
    else if (P.ground && P.vy === 0 && P.y === GROUND) { P.vy = door ? -230 : -170; P.ground = false; }
    if (!P.ground) { P.vy += GRAV * dt; P.y += P.vy * dt; P.x += 40 * dt; }
    const landed = door ? P.y > GROUND - 22 : P.y > GROUND - 6;
    if (!P.ground && landed && P.vy > 0) { setPhase('escape'); parts = []; }
  }

  function stepEscape(dt: number) {
    worldT += dt;
    const done = level.exit === 'door' ? 2.4 : 3.2;
    if (level.exit === 'door' && phaseT > 0.4 && phaseT < 1.8 && Math.random() < 0.8) {
      // water spray as she shakes dry
      for (let i = 0; i < 3; i++) {
        const a = Math.random() * Math.PI * 2, v = 60 + Math.random() * 60;
        parts.push({ x: 140 + 20, y: GROUND - 16, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 40, life: 0.6, max: 0.6, c: Math.random() < 0.5 ? '#bfe3f2' : '#ffffff', r: 1, g: 300, screen: true });
      }
    }
    if (phaseT > done) {
      opt.onAnnounce?.(level.escaped);
      opt.onReached?.(level.n + 1);
      if (LEVELS[level.n]) { phase = 'loading'; void api.start(level.n + 1, true); }
      else setPhase('cleared');
    }
  }

  function runBot(dt: number) {
    // dev only: jump at whatever's next, hold longer for the big ones
    if (botHold > 0) { botHold -= dt; if (botHold <= 0) release(); return; }
    if (!P.ground) return;
    const hb = hitbox();
    // a full jump, timed so the arc is centred over the obstacle
    const base = SPEED * (power?.kind === 'cheese' ? 1.6 : 1);
    for (const o of obs) {
      if (o.state !== 'still' || o.spin || o.kind === 'brush') continue; // never jump for a brush: stay under it
      const roll = o.kind === 'file' ? 40 : o.kind === 'comb' ? 30 : 0;
      const speed = base + roll * (power?.kind === 'mug' ? 0.35 : 1);
      const b = { ...obBox(o) }, gap = b.l - hb.r;
      if (b.r < hb.l) continue;
      // treat a close cluster (the shampoo rows) as one wide obstacle
      for (const n of obs) {
        if (n === o || n.state !== 'still' || n.spin || n.kind === 'brush') continue;
        const nb = obBox(n);
        if (nb.l > b.l && nb.l - b.r < 30) { b.r = Math.max(b.r, nb.r); b.t = Math.min(b.t, nb.t); }
      }
      const h = Math.max(1, GROUND - b.t), d = Math.sqrt(JUMP_V * JUMP_V - 2 * GRAV * h);
      const t1 = (JUMP_V - d) / GRAV, t2 = (JUMP_V + d) / GRAV, span = b.r - b.l + (hb.r - hb.l);
      const want = speed * t1 + (speed * (t2 - t1) - span) / 2;
      if (gap <= want) { press(); botHold = 0.5; }
      break;
    }
  }

  function update(dt: number) {
    phaseT += dt; clock += dt;
    snarl = Math.max(0, snarl - dt);
    if (phase === 'title' || phase === 'card') { worldT += dt; P.run = 0; }
    else if (phase === 'run') stepRun(dt);
    else if (phase === 'exit') stepExit(dt);
    else if (phase === 'escape') stepEscape(dt);
    else if (phase === 'finale' || phase === 'done') stepFinale(dt);
    else worldT += dt;
    if (phase === 'card' && phaseT > 2) beginRun();
    stepParts(dt);
  }

  // ---------------- drawing ----------------
  function digit(x: number, y: number, n: number, c: string) {
    const s = String(n);
    for (let k = 0; k < s.length; k++) {
      const d = DIGITS[+s[k]];
      for (let i = 0; i < 15; i++) if (d[i] === '1') rect(g, x + k * 4 + (i % 3), y + Math.floor(i / 3), 1, 1, c);
    }
  }

  /** Where Polly's mouth is on screen this frame (the run cycle bobs her head by a pixel). */
  function mouth() {
    const f = Math.floor(P.run * 10) % 4;
    const bob = !P.ground ? -1 : f % 2 ? -1 : 0;
    return { x: Math.round(P.x) + 32, y: Math.round(P.y) - 15 + bob };
  }

  function drawFlame() {
    // fire breath: a flickering jet from her open mouth, wide and red at the tip, white-hot at the lips
    const m = mouth();
    rect(g, m.x - 4, m.y - 1, 3, 3, '#3b1d22'); // her jaw open
    const len = 30 + Math.round(Math.sin(clock * 37) * 3 + Math.sin(clock * 23) * 2);
    for (let i = 0; i < len; i++) {
      const k = i / len, half = Math.round(0.5 + k * 5 + Math.sin(clock * 40 + i * 0.9) * k * 1.5);
      const wob = Math.round(Math.sin(clock * 25 + i * 0.5) * k * 1.5);
      const c = k < 0.15 ? '#fff6c8' : k < 0.45 ? '#f2b84b' : k < 0.75 ? '#e2582a' : '#b8392a';
      g.globalAlpha = k > 0.85 ? 0.6 : 1;
      rect(g, m.x + i, m.y - half + wob, 1, half * 2 + 1, c);
      if (half > 1 && k < 0.8) rect(g, m.x + i, m.y + wob, 1, 1, '#fff6c8'); // the hot core
    }
    g.globalAlpha = 1;
  }

  // Eagle wings, rooted at her shoulders: flapping (up/down) while the button is held, spread to
  // glide when it isn't. Rows are [dy, x0, x1] from the shoulder; the far wing sits a step behind.
  const WING = {
    up: [[-8, -5, -3], [-7, -6, -2], [-6, -7, -1], [-5, -8, 0], [-4, -8, 0], [-3, -7, 1], [-2, -5, 1], [-1, -3, 1], [0, -1, 1]],
    down: [[0, -2, 1], [1, -4, 1], [2, -6, 0], [3, -7, -1], [4, -8, -3], [5, -7, -5]],
    glide: [[-2, -11, -7], [-1, -13, -1], [0, -12, 1], [1, -9, -3]],
  };
  function drawWing(x: number, y: number, far: boolean) {
    const f = Math.floor(P.run * 10) % 4;
    const bob = !P.ground ? -1 : f % 2 ? -1 : 0;
    const sx = x + 17 + (far ? 2 : 0), sy = y + 14 + bob - (far ? 1 : 0); // shoulder: on her back, behind the neck
    const shape = !P.held ? WING.glide : Math.floor(clock * 12) % 2 ? WING.up : WING.down;
    const ink = '#2a1d14', fill = far ? '#4f3019' : '#6b4226', edge = far ? '#6b4226' : '#a8743f';
    for (const [dy, a, b] of shape) rect(g, sx + a - 1, sy + dy - 1, b - a + 3, 3, ink);
    for (const [dy, a, b] of shape) rect(g, sx + a, sy + dy, b - a + 1, 1, fill);
    const top = shape[0];
    rect(g, sx + top[1], sy + top[0], top[2] - top[1] + 1, 1, edge);                // the leading edge catches the light
    for (const [dy, a] of shape) if ((dy & 1) === 0) rect(g, sx + a, sy + dy, 1, 1, '#f3ead8'); // pale feather tips
  }

  function drawPolly() {
    const air = !P.ground;
    let img: HTMLCanvasElement;
    if (phase === 'title') img = snarl > 0 ? F.hit : (clock % 5) > 3.6 ? F.yawn : F.idle;
    else if (phase === 'card') img = F.idle;
    else if (P.face > 0) img = F.hit;
    else if (air) img = level.jacket ? F.jjump : F.jump;
    else img = (level.jacket ? F.jrun : F.run)[Math.floor(P.run * 10) % 4];
    if (P.inv > 0 && Math.floor(P.inv * 12) % 2) return; // blink while invulnerable
    const x = Math.round(P.x), y = Math.round(P.y) - 30;
    if (power?.kind === 'eagle') {
      // the far wing, behind her body (the near one is drawn over the sprite below)
      drawWing(x, y, true);
    }
    if (power?.kind === 'bone') {
      g.globalAlpha = 0.35 + Math.sin(clock * 10) * 0.1;
      g.drawImage(white, x - 1, y); g.drawImage(white, x + 1, y); g.drawImage(white, x, y - 1);
      g.globalAlpha = 1;
    }
    g.drawImage(img, x, y);
    if (power?.kind === 'eagle') drawWing(x, y, false);
    if (power?.kind === 'dragon' && phase === 'run' && P.face <= 0) drawFlame();
    if (power?.kind === 'bone') {
      // a bubble shield
      g.globalAlpha = 0.5;
      for (let a = 0; a < 40; a++) { const t = a / 40 * Math.PI * 2; rect(g, x + 21 + Math.cos(t) * 19, y + 17 + Math.sin(t) * 15, 1, 1, '#eef7ff'); }
      g.globalAlpha = 1;
    }
  }

  function drawHud() {
    // the toy row: each toy with its count; the running power gets a timer ring
    rect(g, 3, 3, 5 * 22 + 4, 22, 'rgba(20,24,28,0.55)');
    TOY_ORDER.forEach((k, i) => {
      const im = F.toys[k], x = 6 + i * 22, s = Math.min(1, 16 / Math.max(im.width, im.height));
      g.globalAlpha = count[k] || power?.kind === k ? 1 : 0.35;
      g.drawImage(im, x + Math.round((16 - im.width * s) / 2), 5 + Math.round((16 - im.height * s) / 2), Math.round(im.width * s), Math.round(im.height * s));
      g.globalAlpha = 1;
      if (count[k]) digit(x + 15, 18, count[k], '#ffffff');
      if (power?.kind === k) {
        const n = 36, left = Math.ceil((power.t / POWER_T) * n);
        for (let a = 0; a < left; a++) { const t = -Math.PI / 2 + (a / n) * Math.PI * 2; rect(g, x + 8 + Math.cos(t) * 10, 13 + Math.sin(t) * 10, 1, 1, '#ffe27a'); }
      }
    });
    // progress through the level: a dot on a line
    const px = 238, pw = 76, k = Math.min(1, scroll / (level.length - W));
    rect(g, px, 12, pw, 1, 'rgba(255,255,255,0.5)');
    rect(g, px + pw - 1, 9, 1, 7, 'rgba(255,255,255,0.8)');
    rect(g, px + Math.round(k * (pw - 3)), 10, 3, 5, '#ffffff');
  }

  function drawWorld() {
    // outside (through the windows), the room strip, hand touches
    level.sky?.(g, Math.round(scroll), worldT, Math.min(1, scroll / (level.length - W)));
    const ow = art.outside.width, oo = ((scroll * level.farSpeed) % ow + ow) % ow;
    for (let x = -oo; x < W; x += ow) g.drawImage(art.outside, Math.round(x), 0);
    g.drawImage(art.room, -Math.round(scroll), 0);
    level.touches(g, Math.round(scroll), worldT);
    if (power?.kind === 'mug' && phase === 'run') { g.globalAlpha = 0.18; rect(g, 0, 0, W, H, '#6a7fb0'); g.globalAlpha = 1; }
    // obstacles and toys
    for (const o of obs) {
      if (o.state === 'gone' || o.state === 'wait') continue;
      const sx = Math.round(o.x - scroll);
      if (sx > W || sx < -40) continue;
      if (o.kind === 'wave') { drawWave(o, sx); continue; }
      const fi = o.kind === 'bottle' ? o.i % 2 : o.kind === 'umbrella' ? (o.t ? 1 : 0) : o.kind === 'brush' ? Math.floor(worldT * 6 + o.i)
        : Math.floor(worldT * (o.kind === 'towel' ? 8 : o.kind === 'clippers' ? 4 : o.kind === 'file' ? 6 : 3));
      const fr = o.art.frames[fi % o.art.frames.length];
      g.drawImage(fr, sx, Math.round(o.y) - fr.height + 1);
    }
    for (const t of toys) {
      if (t.taken) continue;
      const sx = Math.round(t.x - scroll), im = F.toys[t.kind];
      if (sx > W || sx < -20) continue;
      const bob = Math.round(Math.sin(clock * 3 + t.x) * 2);
      g.drawImage(im, sx, Math.round(t.y - im.height / 2) + bob);
    }
  }

  function drawWave(o: Ob, sx: number) {
    // a sheet of foam sliding up over the sand, then draining away
    const v = Math.sin(worldT * 1.6 + o.i * 1.3);
    const k = Math.max(0, (v + 0.3) / 1.3);
    if (k <= 0) { rect(g, sx + 4, GROUND - 1, 38, 1, '#8a7a5e'); return; } // the wet line it leaves
    const w = Math.round(46 * Math.min(1, k * 1.4));
    g.globalAlpha = 0.9;
    rect(g, sx + 46 - w, GROUND - 2, w, 3, '#bcd6dc'); rect(g, sx + 46 - w, GROUND - 3, w, 1, '#f4f8f8');
    for (let x = sx + 46 - w; x < sx + 46; x += 3) rect(g, x, GROUND - 4 + ((x + Math.floor(worldT * 8)) % 2), 2, 1, '#ffffff');
    g.globalAlpha = 1;
  }

  // ---------------- the finale: a tug-of-war, then they drop the resume and run off ----------------
  // Zoë is 80×64 (twice Polly's size); her mouth, facing left, is at (ZX + 9, GROUND - 36).
  const ZX = 150, ZY = GROUND - 61;
  let bubbleAt = -1, finaleSent = false;
  const DROP = 4.0, DONE = 6.4;
  function stepFinale(dt: number) {
    worldT += dt; P.run += dt;
    if (phase === 'finale' && phaseT > DONE) {
      setPhase('done'); bubbleAt = 0;
      opt.onReached?.(LEVELS.length + 1); // finished: the title screen unlocks the level picker
      opt.onAnnounce?.('Polly and Zoë dropped the resume and ran off. It’s sparkling on the sand: Dad’s resume.');
    }
    if (phase === 'done') {
      bubbleAt += dt;
      if (bubbleAt > 2.6 && !finaleSent) { finaleSent = true; opt.onFinale?.(); }
    }
  }
  /** Where the dropped resume lies on the sand. */
  const paperRest = () => Math.round((P.x + 32 + ZX + 9) / 2) - 6;
  function finaleFrame(t: number) {
    // where everyone is at finale time t
    const tug = t < DROP ? Math.round(Math.sin(t * 6) * 2) : 0;
    let px = P.x + tug, py = GROUND, pimg = F.brace;
    let zx = ZX + tug, zimg = F.zoeBrace;
    const mid = paperRest();
    let paper: [number, number] = [mid + tug, GROUND - 28];
    if (t >= DROP) {
      // both let go at once: the page flutters down and they spring apart
      const k = Math.min(1, (t - DROP) / 0.5);
      paper = [mid + Math.round(Math.sin(k * 9) * 2), Math.round(GROUND - 28 + k * 20)];
      const back = Math.min(1, (t - DROP) / 0.25);
      px = P.x - back * 6; zx = ZX + back * 6; zimg = F.zoeLeft; 
      py = GROUND - Math.sin(Math.min(1, (t - DROP) / 0.3) * Math.PI) * 6;
    }
    if (t >= DROP + 0.6) {
      // then they're off along the beach, Polly first, Zoë after her
      const pk = t - DROP - 0.6, zk = Math.max(0, t - DROP - 0.8);
      px = P.x - 6 + pk * 130; py = GROUND; pimg = F.jrun[Math.floor(t * 10) % 4];
      zx = ZX + 6 + zk * 120; zimg = zk > 0 ? F.zrun[Math.floor(t * 9) % 4] : F.zoe;
    }
    return { px, py, pimg, zx, zimg, paper, sparkle: t >= DROP + 0.5 };
  }
  function drawZoeWaiting(sx: number) {
    // before the finale: Zoë on the sand with the resume in her mouth
    g.drawImage(F.zoeLeft, sx, ZY);
    resumeSheet(g, sx - 3, GROUND - 40);
  }
  function drawSparkle(x: number, y: number) {
    // the dropped resume glows and twinkles, mysteriously
    g.globalAlpha = 0.25 + 0.1 * Math.sin(clock * 4);
    disc(g, x + 6, y + 4, 11, '#fff2b0');
    g.globalAlpha = 1;
    for (let i = 0; i < 6; i++) {
      const a = i * 1.05 + clock * 0.6, r = 9 + (i % 3) * 4;
      const sx = Math.round(x + 6 + Math.cos(a) * r), sy = Math.round(y + 3 + Math.sin(a) * r * 0.6);
      const k = (Math.sin(clock * 5 + i * 1.7) + 1) / 2;
      if (k < 0.3) continue;
      const c = i % 2 ? '#fff6c8' : '#ffffff';
      rect(g, sx, sy, 1, 1, c);
      if (k > 0.65) { rect(g, sx - 1, sy, 3, 1, c); rect(g, sx, sy - 1, 1, 3, c); }
      if (k > 0.9) { rect(g, sx - 2, sy, 5, 1, c); rect(g, sx, sy - 2, 1, 5, c); }
    }
  }
  function drawFinale() {
    const t = phase === 'done' ? DONE + 1 : phaseT, f = finaleFrame(t);
    if (f.zx < W) g.drawImage(f.zimg, Math.round(f.zx), ZY);
    if (f.px < W) g.drawImage(f.pimg, Math.round(f.px), Math.round(f.py) - 30);
    resumeSheet(g, f.paper[0], f.paper[1]);
    if (f.sparkle) drawSparkle(f.paper[0], f.paper[1]);
    if (phase === 'done' && opt.onBubble) {
      const r = view.getBoundingClientRect();
      opt.onBubble(((f.paper[0] + 6) / W) * r.width, ((f.paper[1] - 14) / H) * r.height, true);
    }
  }

  function draw() {
    if (level.exit === 'zoe' && (phase === 'finale' || phase === 'done')) {
      drawWorld(); drawFinale();
      level.weather?.(g, Math.round(scroll), worldT);
      g.drawImage(art.fore, -Math.round(scroll * 1.25), 0, art.fore.width, H);
      return;
    }
    const door = level.exit === 'door';
    if (door && (phase === 'escape' || phase === 'cleared')) return drawYard();
    drawWorld();
    const hidden = !door && (phase === 'escape' || phase === 'cleared');
    if (level.exit === 'zoe') {
      const zx = level.length - W + ZX - scroll;
      if (zx < W + 40) drawZoeWaiting(Math.round(zx));
    }
    if (!hidden) drawPolly();
    if (phase === 'exit' && door) level.exitDraw(g, Math.round(scroll), P.ground ? 0 : Math.min(1, phaseT), worldT);
    if (hidden) {
      const k = Math.min(1, phaseT * 3);
      level.exitDraw(g, Math.round(scroll), k, phase === 'escape' && phaseT < 2.6 ? worldT : 0);
      drawGivingUp();
    }
    for (const p of parts) {
      g.globalAlpha = Math.min(1, (p.life / p.max) * 1.5);
      rect(g, (p.screen ? p.x : p.x - scroll) - (p.r >> 1), p.y - (p.r >> 1), p.r, p.r, p.c);
    }
    g.globalAlpha = 1;
    level.weather?.(g, Math.round(scroll), worldT);
    const fw = art.fore.width;
    g.drawImage(art.fore, -Math.round(scroll * 1.25), 0, fw, H);
    if (phase === 'run' || phase === 'exit') drawHud();
  }

  function drawGivingUp() {
    // the clippers come looking, snap at the blanket twice, and give up
    if (phase !== 'escape') return;
    const t = phaseT, art = OB.clippers, bx = level.exitX + 56;
    let x: number, flip = false;
    if (t < 1.0) x = W + 10 - (W + 10 - bx) * t;
    else if (t < 2.0) x = bx;
    else { x = bx + (t - 2) * 120; flip = true; }
    const snap = t >= 1 && t < 2 ? Math.floor(t * 6) % 2 : Math.floor(t * 8) % 2;
    const hop = t >= 2 ? Math.abs(Math.sin(t * 12)) * 4 : 0;
    const fr = art.frames[snap];
    g.save();
    if (!flip) { g.translate(Math.round(x) + fr.width, 0); g.scale(-1, 1); g.drawImage(fr, 0, GROUND - fr.height + 1); }
    else g.drawImage(fr, Math.round(x), Math.round(GROUND - fr.height + 1 - hop));
    g.restore();
  }

  function drawYard() {
    // out the dog door: the back yard, and Polly shaking herself dry
    const ow = art.outside.width;
    for (let x = 0; x < W; x += ow) g.drawImage(art.outside, x, 0);
    rect(g, 0, 126, W, 54, '#5f8a45');
    for (let i = 0; i < 110; i++) rect(g, (i * 41) % W, 127 + ((i * 17) % 52), 1, 2, i % 2 ? '#4f7a3a' : '#79a35a');
    rect(g, 0, 126, W, 1, '#79a35a');
    const shaking = phaseT > 0.4 && phaseT < 1.8;
    const j = shaking ? (Math.floor(clock * 30) % 2 ? 1 : -1) : 0;
    g.drawImage(phaseT > 2 ? F.yawn : F.idle, 140 + j, GROUND - 30);
    for (const p of parts) {
      g.globalAlpha = Math.min(1, (p.life / p.max) * 1.5);
      rect(g, p.x, p.y, p.r, p.r, p.c);
    }
    g.globalAlpha = 1;
  }

  // ---------------- loop + sizing ----------------
  let raf = 0, last = performance.now(), acc = 0;
  function present() {
    vg.imageSmoothingEnabled = false;
    vg.drawImage(buf, 0, 0, view.width, view.height);
  }
  function frame(now: number) {
    raf = requestAnimationFrame(frame);
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    if (paused || phase === 'loading') return;
    acc += dt;
    while (acc >= DT) { update(DT); acc -= DT; }
    draw(); present();
  }
  function resize() {
    const r = view.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 3);
    view.width = Math.max(W, Math.round(r.width * dpr)); view.height = Math.max(H, Math.round(r.height * dpr));
    draw(); present();
  }
  const ro = new ResizeObserver(resize);
  const onVis = () => { if (document.hidden && phase === 'run') api.pause(true); };
  if (!opt.still) {
    ro.observe(view);
    document.addEventListener('visibilitychange', onVis);
    resize();
    raf = requestAnimationFrame(frame);
    setPhase('title');
  }

  const api: PollyGame = {
    press, release,
    hitPolly(cx, cy) {
      const r = view.getBoundingClientRect();
      const x = ((cx - r.left) / r.width) * W, y = ((cy - r.top) / r.height) * H;
      const hit = x > P.x + 4 && x < P.x + 36 && y > P.y - 30 && y < P.y;
      if (hit && phase === 'title') snarl = 0.8;
      return hit;
    },
    async start(n = 1, keep = false) {
      const lv = LEVELS[Math.max(0, Math.min(LEVELS.length - 1, n - 1))];
      phase = 'loading';
      art = await loadArt(lv);
      reset(lv);
      if (!keep) { for (const k of TOY_ORDER) count[k] = 0; hits = 0; }
      bubbleAt = -1; finaleSent = false;
      setPhase('card');
      opt.onAnnounce?.(`Level ${lv.n}: ${lv.title}.`);
    },
    advance() { if (phase === 'card') beginRun(); },
    pause(on) {
      if (on === paused) return;
      paused = on; last = performance.now(); acc = 0;
      if (on) release();
      opt.onAnnounce?.(on ? 'Paused.' : 'Resumed.');
    },
    get paused() { return paused; },
    get phase() { return phase; },
    debug: () => ({ phase, scroll: Math.round(scroll), polly: { x: P.x, y: Math.round(P.y), ground: P.ground }, power: power && { ...power }, count: { ...count }, hits, hitLog, obstacles: obs.filter((o) => o.state !== 'gone').length }),
    step(sec) { const n = Math.round(sec / DT); for (let i = 0; i < n; i++) update(DT); draw(); present(); },
    seek(x) { scroll = Math.max(0, Math.min(level.length - W, x)); },
    autoplay(on) { bot = on; },
    async snapshot(which, x = 0) {
      const lv = LEVELS[which === 'finale' ? LEVELS.length - 1 : which - 1];
      art = await loadArt(lv);
      reset(lv);
      if (which === 'finale') { scroll = lv.length - W; P.x = lv.exitX; phase = 'finale'; phaseT = 2.1; }
      else { scroll = x; phase = 'run'; P.y = GROUND - 34; P.ground = false; P.run = 0.25; }
      worldT = 3; clock = 1;
      draw();
      const c = document.createElement('canvas');
      c.width = W; c.height = H;
      c.getContext('2d')!.drawImage(buf, 0, 0);
      return c;
    },
    give(kind) { grab({ kind, x: scroll + P.x, y: P.y - 20, taken: false }); },
    dispose() {
      cancelAnimationFrame(raf); ro.disconnect();
      document.removeEventListener('visibilitychange', onVis);
    },
  };
  return api;
}
