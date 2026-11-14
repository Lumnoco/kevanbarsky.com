// KEV-422: the /projects chapter banners. MAX fills each banner with its chapter's objects, like
// the home page's ball pit (pile.ts with a chapter's set); MIN draws the same objects as drifting
// outlines, like the landing hero (wire.ts). Loaded on demand by ChapterBand.astro.
import * as THREE from 'three';
import type { ChapterKey } from '../data/chapters';
import type { Kind } from './pile-parts';
import {
  clipboard, docsBooklet, drone, cinemaCamera, dslr, indexCard, phone, piBoard, portafilter,
  splitMonitor, stickyNote, telephoto, terminal, vrHeadset,
} from './pile-parts';
import { plasmaLight, slate } from './film-parts';
import { bag, bikeComputerFlat, scissors, speaker } from './projects-parts';
import { WIRE_DEFAULTS, type WireConfig } from './wire-config';

type Make = (t: number) => Kind;

/** Each chapter's home-page diorama set. */
const KINDS: Record<ChapterKey, Make[]> = {
  tech: [terminal, indexCard, vrHeadset, splitMonitor, stickyNote, clipboard, docsBooklet, phone],
  film: [drone, plasmaLight, cinemaCamera, slate, dslr, telephoto],
  personal: [bikeComputerFlat, portafilter, piBoard, bag, scissors, speaker],
};

// How each chapter's pile is tuned. Tech and Personal are mostly flat (cards, notes, phone,
// shears, pouch), so their objects are drawn bigger and there are more of them; Film's bulky
// gear piles up fast and would bury the title, so it stops lower.
const PILE: Record<ChapterKey, { scale: number; cap: [number, number]; fillTo: number }> = {
  tech: { scale: 1.5, cap: [260, 120], fillTo: 0.6 },
  film: { scale: 1, cap: [160, 70], fillTo: 0.4 },
  personal: { scale: 1.3, cap: [260, 120], fillTo: 0.6 },
};

// Smaller cells than the full-screen hero: a banner is only a few hundred px tall.
const BANNER_WIRE: WireConfig = { ...WIRE_DEFAULTS, cell: 118, cellMobile: 92, order: [], hidden: [] };

/** MAX: the banner fills up from empty the first time it scrolls into view. Returns a stop. */
export async function startBannerPile(chapter: ChapterKey, canvas: HTMLCanvasElement, band: HTMLElement, reducedMotion: boolean) {
  const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches;
  const { default: createPile } = await import('./pile');
  const pile = await createPile({ mobile, reducedMotion, kinds: KINDS[chapter], ...PILE[chapter],
    // Phones: a narrow box overshoots and buries the copy, so fewer in the air and stop lower.
    rate: mobile ? 1.5 : 3,
    fillTo: mobile ? Math.min(0.3, PILE[chapter].fillTo) : PILE[chapter].fillTo, // Kevan: fills 3x as fast as the hero
    // Phones: pieces sized for desktop loom over a narrow banner and reach the copy.
    scale: mobile ? PILE[chapter].scale * 0.65 : PILE[chapter].scale });

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 200);

  let raf = 0;
  let last = 0;
  let onScreen = false;
  let time = 0;
  const live = () => onScreen && !document.hidden;
  const state = { time: 0, delta: 0, progress: 0, chapter: 0, blend: 0, pointer: { x: 0, y: 0 }, spin: { angle: 0, velocity: 0 } };
  function frame(now: number) {
    raf = 0;
    const delta = last ? Math.min(0.05, (now - last) / 1000) : 1 / 60;
    last = now;
    time += delta;
    pile.update({ ...state, time, delta });
    renderer.render(pile.scene, camera);
    if (live() && pile.awake?.()) raf = requestAnimationFrame(frame);
    else last = 0;
  }
  const wake = () => { if (!raf && live()) raf = requestAnimationFrame(frame); };

  const resize = () => {
    const w = canvas.clientWidth || 1, h = canvas.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    pile.resize?.(camera, w, h);
    camera.updateProjectionMatrix();
    renderer.render(pile.scene, camera);
    wake();
  };
  const ro = new ResizeObserver(resize);
  ro.observe(canvas);
  // Start filling only once the banner is properly in view, so you see it happen.
  const io = new IntersectionObserver(([e]) => { onScreen = e.isIntersecting; wake(); }, { threshold: 0.35 });
  io.observe(canvas);
  const onVis = () => wake();
  document.addEventListener('visibilitychange', onVis);
  const detach = pile.attach?.({ camera, canvas, story: band, wake });
  resize();
  canvas.classList.add('ready');

  return () => {
    cancelAnimationFrame(raf);
    ro.disconnect();
    io.disconnect();
    document.removeEventListener('visibilitychange', onVis);
    detach?.();
    pile.dispose();
    renderer.dispose();
  };
}

/** MIN: the chapter's objects as outlines, drifting in rows. Returns a stop. */
export async function startBannerWire(chapter: ChapterKey, canvas: HTMLCanvasElement, reducedMotion: boolean) {
  const { startWire } = await import('./wire');
  return startWire(canvas, { reducedMotion, config: BANNER_WIRE, kinds: KINDS[chapter] });
}
