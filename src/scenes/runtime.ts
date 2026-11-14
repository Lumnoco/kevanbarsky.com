import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
// GSAP and Lenis only drive the scroll-camera scenes (bike/kit), so they load on demand below.
import type { ScrollTrigger } from 'gsap/ScrollTrigger';
import type Lenis from 'lenis';
import type { VirtualScrollData } from 'lenis';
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
  // KEV-425: a 0-wide window (not laid out yet) matches max-width, so only trust width once it's real.
  const mobile = matchMedia(innerWidth > 0 ? '(max-width: 760px), (pointer: coarse)' : '(pointer: coarse)').matches;

  const load = scenes[sceneName] ?? scenes.kit;
  const { default: factory } = await load();
  const hero: HeroScene = await factory({ mobile, reducedMotion });
  const fixed = !!hero.fixed;

  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, mobile ? 1.5 : 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1;
  renderer.shadowMap.enabled = !!hero.shadows && !mobile;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.localClippingEnabled = true;

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envRT = pmrem.fromScene(new RoomEnvironment(), 0.04);
  hero.scene.environment = envRT.texture;
  pmrem.dispose();

  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 200);

  // Desktop: ambient occlusion (soft shadow in corners and crevices) when the scene asks for it.
  let composer: EffectComposer | null = null;
  let gtao: GTAOPass | null = null;
  if (hero.ao && !mobile) {
    composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }));
    composer.addPass(new RenderPass(hero.scene, camera));
    gtao = new GTAOPass(hero.scene, camera, 1, 1);
    gtao.updateGtaoMaterial({ radius: 0.08, distanceExponent: 1, thickness: 1, scale: 1.2, samples: 16 });
    composer.addPass(gtao);
    composer.addPass(new OutputPass());
  }
  const poses = hero.poses;

  // Fit factor pulls the camera back on narrow screens so objects stay in frame.
  let fit = 1;
  function resize() {
    const w = canvas.clientWidth || innerWidth;
    const h = canvas.clientHeight || innerHeight;
    // KEV-425: a page opened before its window has a size (new or background tab, prerender)
    // reports 0×0. Wait for a real size; the ResizeObserver below calls this again.
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    composer?.setPixelRatio(renderer.getPixelRatio());
    composer?.setSize(w, h);
    camera.aspect = w / h;
    if (fixed) {
      camera.clearViewOffset();
      hero.resize?.(camera, w, h);
      camera.updateProjectionMatrix();
      return;
    }
    fit = Math.min(2.4, Math.max(1, 1.5 / camera.aspect));
    // Desktop: push the subject right of the text column. Phone: lift it above the text card.
    if (w > 760) camera.setViewOffset(w, h, -w * 0.2, 0, w, h);
    else camera.setViewOffset(w, h, 0, h * 0.14, w, h);
    camera.updateProjectionMatrix();
  }
  resize();
  addEventListener('resize', resize);
  const sizeWatch = new ResizeObserver(() => resize());
  sizeWatch.observe(canvas);

  // Scroll progress through the story section (GSAP ScrollTrigger, smoothed by Lenis).
  const scroll = { target: 0, current: 0 };
  let lenis: Lenis | null = null;
  let step: ((d: VirtualScrollData) => boolean) | null = null;
  let trigger: ScrollTrigger | null = null;
  let tick: ((t: number) => void) | null = null;
  let untick: (() => void) | null = null;
  let chapterObserver: IntersectionObserver | null = null;
  const chapters = [...story.querySelectorAll<HTMLElement>('[data-chapter]')];

  if (fixed) {
    // Fixed scenes have no scroll story: native scrolling, nothing to scrub.
  } else if (reducedMotion) {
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
    const [{ gsap }, { ScrollTrigger }, { default: Lenis }] = await Promise.all([
      import('gsap'), import('gsap/ScrollTrigger'), import('lenis'),
    ]);
    gsap.registerPlugin(ScrollTrigger);
    lenis = new Lenis({ autoRaf: false, virtualScroll: (d) => (step ? step(d) : true) });
    lenis.on('scroll', ScrollTrigger.update);
    tick = (t: number) => lenis!.raf(t * 1000);
    gsap.ticker.add(tick);
    untick = () => gsap.ticker.remove(tick!);
    gsap.ticker.lagSmoothing(0);
    trigger = ScrollTrigger.create({
      trigger: story,
      start: 'top top',
      end: 'bottom bottom',
      onUpdate: (self) => { scroll.target = self.progress; },
    });
    scroll.target = scroll.current = trigger.progress;

    // Desktop: one scroll gesture moves exactly one chapter (each is one screen). A trackpad
    // flick keeps sending momentum events for a second or more, so each gesture counts once
    // and a new one starts only after the wheel goes quiet. Phones keep free scrolling.
    if (!mobile) {
      const stops = [...chapters, story.nextElementSibling].filter((el): el is HTMLElement => !!el);
      let moving = false;
      let used = false;
      let lastWheel = 0;
      step = ({ deltaY, event }) => {
        if (event.type !== 'wheel') return true;
        if (event.timeStamp - lastWheel > 200) used = false;
        lastWheel = event.timeStamp;
        const y = lenis!.scroll;
        const tops = stops.map((el) => Math.min(lenis!.limit, el.getBoundingClientRect().top + scrollY));
        const last = tops[tops.length - 1];
        // Past the story (project tiles, footer): scroll freely, and step back in from the top.
        if (y > last + 2 || (y >= last - 2 && deltaY > 0)) return true;
        if (moving || used || Math.abs(deltaY) < 2) return false;
        const to = deltaY > 0 ? tops.find((t) => t > y + 2) : tops.findLast((t) => t < y - 2);
        if (to === undefined) return false;
        used = moving = true;
        lenis!.scrollTo(to, { duration: 0.9, easing: smoother, lock: true, onComplete: () => { moving = false; } });
        return false;
      };
    }
  }

  // Pointer parallax (desktop only).
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  const onPointer = (e: PointerEvent) => {
    pointer.tx = (e.clientX / innerWidth) * 2 - 1;
    pointer.ty = (e.clientY / innerHeight) * 2 - 1;
  };
  if (!fixed && !mobile && !reducedMotion) addEventListener('pointermove', onPointer, { passive: true });

  // Fidget: drag the object (or swipe sideways on a phone) to spin it. It coasts, then
  // settles back to its resting angle so each chapter's framing still works.
  const spin = { angle: 0, velocity: 0, dragging: false, x: 0, t: 0, id: -1 };
  const perPx = (Math.PI * 2) / 700;
  const onDown = (e: PointerEvent) => {
    if (e.button !== 0 || (e.target instanceof Element && e.target.closest('a, button, .copy'))) return;
    if (e.pointerType === 'mouse') e.preventDefault();
    Object.assign(spin, { dragging: true, x: e.clientX, t: e.timeStamp, velocity: 0, id: e.pointerId });
    story.classList.add('spinning');
    requestRender();
  };
  const onMove = (e: PointerEvent) => {
    if (!spin.dragging || e.pointerId !== spin.id) return;
    const d = (e.clientX - spin.x) * perPx;
    spin.angle += d;
    spin.velocity = spin.velocity * 0.6 + (d / (Math.max(8, e.timeStamp - spin.t) / 1000)) * 0.4;
    spin.x = e.clientX;
    spin.t = e.timeStamp;
    requestRender();
  };
  const onUp = (e: PointerEvent) => {
    if (!spin.dragging || e.pointerId !== spin.id) return;
    spin.dragging = false;
    // Held still before letting go, or reduced motion: no coasting.
    if (reducedMotion || e.timeStamp - spin.t > 80) spin.velocity = 0;
    story.classList.remove('spinning');
    requestRender();
  };
  if (!fixed) {
    story.addEventListener('pointerdown', onDown);
    addEventListener('pointermove', onMove);
    addEventListener('pointerup', onUp);
    addEventListener('pointercancel', onUp);
  }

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

  // Dev only: ?view=x,y,z,tx,ty,tz pins the camera, for close-up checks of the model.
  const pinned = import.meta.env.DEV ? new URLSearchParams(location.search).get('view')?.split(',').map(Number) : undefined;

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
    if (!spin.dragging) {
      spin.angle += spin.velocity * delta;
      spin.velocity *= Math.exp(-delta * 1.6);
      if (Math.abs(spin.velocity) < 1.2) {
        const rest = Math.round(spin.angle / (Math.PI * 2)) * Math.PI * 2;
        spin.angle += (rest - spin.angle) * (1 - Math.exp(-delta * 2.5));
      }
    }

    if (fixed) {
      hero.update({ time, delta, progress: 0, chapter: 0, blend: 0, pointer: { x: 0, y: 0 }, spin: { angle: 0, velocity: 0 } });
      renderer.render(hero.scene, camera);
      if (running && (hero.awake?.() ?? true)) raf = requestAnimationFrame(frame);
      return;
    }
    const { chapter, blend } = poseAt(scroll.current);
    camera.position.copy(pos);
    camera.position.x += pointer.x * 0.25;
    camera.position.y -= pointer.y * 0.15;
    camera.lookAt(target);
    if (pinned?.length === 6) {
      camera.position.set(pinned[0], pinned[1], pinned[2]);
      camera.lookAt(pinned[3], pinned[4], pinned[5]);
    }

    hero.update({ time, delta, progress: scroll.current, chapter, blend, pointer: { x: pointer.x, y: pointer.y }, spin: { angle: spin.angle, velocity: spin.velocity } });
    if (composer && gtao && hero.ao && hero.ao.strength > 0.01) {
      gtao.blendIntensity = hero.ao.strength;
      composer.render(delta);
    } else {
      renderer.render(hero.scene, camera);
    }
    if (running) raf = requestAnimationFrame(frame);
  }

  function requestRender() {
    if (!raf) raf = requestAnimationFrame(frame);
  }
  function setRunning(on: boolean) {
    // Fixed scenes still animate in reduced motion when poked; they start out settled.
    running = on && (fixed || !reducedMotion);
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

  const detach = hero.attach?.({ camera, canvas, story, wake: requestRender });

  // Draw the first frame, then fade the canvas in.
  frame();
  setRunning(true);
  canvas.classList.add('ready');

  return () => {
    cancelAnimationFrame(raf);
    detach?.();
    io.disconnect();
    chapterObserver?.disconnect();
    trigger?.kill();
    untick?.();
    lenis?.destroy();
    removeEventListener('resize', resize);
    sizeWatch.disconnect();
    removeEventListener('resize', requestRender);
    removeEventListener('pointermove', onPointer);
    story.removeEventListener('pointerdown', onDown);
    removeEventListener('pointermove', onMove);
    removeEventListener('pointerup', onUp);
    removeEventListener('pointercancel', onUp);
    document.removeEventListener('visibilitychange', onVis);
    hero.dispose();
    envRT.dispose();
    timer.dispose();
    composer?.dispose();
    gtao?.dispose();
    renderer.dispose();
  };
}
