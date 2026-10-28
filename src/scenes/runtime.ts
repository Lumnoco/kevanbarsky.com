import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import Snap from 'lenis/snap';
import { scenes } from './index';
import type { HeroScene, Pose } from './types';

interface StartOptions {
  canvas: HTMLCanvasElement;
  story: HTMLElement;
  sceneName: string;
  /** Force reduced-motion mode (testing). */
  reduceMotion?: boolean;
}


const smoother = (t: number) => t * t * t * (t * (t * 6 - 15) + 10);
const v3 = (a: [number, number, number]) => new THREE.Vector3(...a);

export async function startHero({ canvas, story, sceneName, reduceMotion = false }: StartOptions) {
  const reducedMotion = reduceMotion || matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mobile = matchMedia('(max-width: 760px), (pointer: coarse)').matches;

  const load = scenes[sceneName] ?? scenes.kit;
  const { default: factory } = await load();
  const hero: HeroScene = factory({ mobile, reducedMotion });

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = !!hero.shadows && !mobile;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.localClippingEnabled = true;

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envRT = pmrem.fromScene(new RoomEnvironment(), 0.04);
  hero.scene.environment = envRT.texture;
  pmrem.dispose();

  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 200);
  const poses = hero.poses;

  // Fit factor pulls the camera back on narrow screens so objects stay in frame.
  let fit = 1;
  function resize() {
    const w = canvas.clientWidth || innerWidth;
    const h = canvas.clientHeight || innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    fit = Math.min(2.4, Math.max(1, 1.5 / camera.aspect));
    // Desktop: push the subject right of the text column. Phone: lift it above the text card.
    if (w > 760) camera.setViewOffset(w, h, -w * 0.2, 0, w, h);
    else camera.setViewOffset(w, h, 0, h * 0.14, w, h);
    camera.updateProjectionMatrix();
  }
  resize();
  addEventListener('resize', resize);

  // Scroll progress through the story section (GSAP ScrollTrigger, smoothed by Lenis).
  const scroll = { target: 0, current: 0 };
  let lenis: Lenis | null = null;
  let snap: Snap | null = null;
  let trigger: ScrollTrigger | null = null;
  let tick: ((t: number) => void) | null = null;
  let chapterObserver: IntersectionObserver | null = null;
  const chapters = [...story.querySelectorAll<HTMLElement>('[data-chapter]')];

  if (reducedMotion) {
    // No scroll-scrubbed camera: cut to each chapter's pose as it comes into view.
    chapterObserver = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (!e.isIntersecting) continue;
        const i = chapters.indexOf(e.target as HTMLElement);
        scroll.target = scroll.current = i / Math.max(1, poses.length - 1);
        requestRender();
      }
    }, { threshold: 0.55 });
    chapters.forEach((c) => chapterObserver!.observe(c));
  } else {
    gsap.registerPlugin(ScrollTrigger);
    lenis = new Lenis({ autoRaf: false });
    lenis.on('scroll', ScrollTrigger.update);
    tick = (t: number) => lenis!.raf(t * 1000);
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);
    trigger = ScrollTrigger.create({
      trigger: story,
      start: 'top top',
      end: 'bottom bottom',
      onUpdate: (self) => { scroll.target = self.progress; },
    });
    scroll.target = scroll.current = trigger.progress;

    // Desktop: each scroll gesture moves one whole chapter (each is one screen), in the
    // direction scrolled. Phones keep free scrolling: their text cards fill most of the screen.
    if (!mobile) {
      snap = new Snap(lenis, { type: 'lock', distanceThreshold: '100%', debounce: 120, duration: 0.9, easing: smoother });
      snap.addElements(chapters, { align: 'start' });
      const after = story.nextElementSibling as HTMLElement | null;
      if (after) snap.addElement(after, { align: 'start' });
    }
  }

  // Pointer parallax (desktop only).
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  const onPointer = (e: PointerEvent) => {
    pointer.tx = (e.clientX / innerWidth) * 2 - 1;
    pointer.ty = (e.clientY / innerHeight) * 2 - 1;
  };
  if (!mobile && !reducedMotion) addEventListener('pointermove', onPointer, { passive: true });

  const pos = new THREE.Vector3();
  const target = new THREE.Vector3();
  const a = new THREE.Vector3();
  const b = new THREE.Vector3();
  function poseAt(p: number) {
    const f = p * (poses.length - 1);
    const i = Math.min(poses.length - 2, Math.max(0, Math.floor(f)));
    const blend = smoother(Math.min(1, Math.max(0, f - i)));
    const from: Pose = poses[i];
    const to: Pose = poses[i + 1];
    target.copy(v3(from.target)).lerp(b.copy(v3(to.target)), blend);
    a.copy(v3(from.pos)).sub(v3(from.target));
    b.copy(v3(to.pos)).sub(v3(to.target));
    pos.copy(a.lerp(b, blend)).multiplyScalar(fit).add(target);
    return { chapter: i, blend };
  }

  const timer = new THREE.Timer();
  let visible = true;
  let running = false;
  let raf = 0;

  function frame(now = performance.now()) {
    raf = 0;
    timer.update(now);
    const delta = Math.min(timer.getDelta(), 0.05);
    const time = timer.getElapsed();
    const k = 1 - Math.exp(-delta * 5);
    scroll.current += (scroll.target - scroll.current) * (reducedMotion ? 1 : k);
    pointer.x += (pointer.tx - pointer.x) * k;
    pointer.y += (pointer.ty - pointer.y) * k;

    const { chapter, blend } = poseAt(scroll.current);
    camera.position.copy(pos);
    camera.position.x += pointer.x * 0.25;
    camera.position.y -= pointer.y * 0.15;
    camera.lookAt(target);

    hero.update({ time, delta, progress: scroll.current, chapter, blend, pointer: { x: pointer.x, y: pointer.y } });
    renderer.render(hero.scene, camera);
    if (running) raf = requestAnimationFrame(frame);
  }

  function requestRender() {
    if (!raf) raf = requestAnimationFrame(frame);
  }
  function setRunning(on: boolean) {
    running = on && !reducedMotion;
    if (running) { timer.update(performance.now()); requestRender(); }
  }

  const io = new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    setRunning(visible && !document.hidden);
  });
  io.observe(story);
  const onVis = () => setRunning(visible && !document.hidden);
  document.addEventListener('visibilitychange', onVis);
  addEventListener('resize', requestRender);

  // Draw the first frame, then fade the canvas in.
  frame();
  setRunning(true);
  canvas.classList.add('ready');

  return () => {
    cancelAnimationFrame(raf);
    io.disconnect();
    chapterObserver?.disconnect();
    snap?.destroy();
    trigger?.kill();
    if (tick) gsap.ticker.remove(tick);
    lenis?.destroy();
    removeEventListener('resize', resize);
    removeEventListener('resize', requestRender);
    removeEventListener('pointermove', onPointer);
    document.removeEventListener('visibilitychange', onVis);
    hero.dispose();
    envRT.dispose();
    timer.dispose();
    renderer.dispose();
  };
}
