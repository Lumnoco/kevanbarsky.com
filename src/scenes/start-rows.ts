import { hostRow } from './row-host';

// Starts the live 3D gear on a page: every <canvas data-row="build">, loaded after the page itself.
// With data-few it is the small three-piece row at the top of a group's own page, and with data-only one piece alone (KEV-567).
// ?3d=off: none. ?3d=page: without the background worker, as in browsers that can't use one.
function canRun3D(params: URLSearchParams) {
  if (params.get('3d') === 'off') return false;
  if ((navigator as Navigator & { connection?: { saveData?: boolean } }).connection?.saveData) return false;
  try {
    return !!(window.WebGL2RenderingContext && document.createElement('canvas').getContext('webgl2'));
  } catch {
    return false;
  }
}

export function startRows() {
  const rows = document.querySelectorAll<HTMLCanvasElement>('canvas[data-row]');
  const params = new URLSearchParams(location.search);
  // Without 3D these would leave a hole in the page. The rows on /projects/ still have their names.
  const drop = (cv: HTMLCanvasElement) => { if ('few' in cv.dataset || cv.dataset.only) cv.remove(); };
  if (!canRun3D(params)) { rows.forEach(drop); return; }
  const reducedMotion = params.get('motion') === 'reduce';
  function boot() {
    // A row starts when it is about to scroll into view, and they start one at a time: all three at once froze phones (KEV-553).
    let queue = Promise.resolve();
    const near = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      near.unobserve(e.target);
      const cv = e.target as HTMLCanvasElement;
      queue = queue.then(() => hostRow(cv, { reducedMotion, inPage: params.get('3d') === 'page' }))
        .catch((err) => { console.warn(`Row ${cv.dataset.row} unavailable.`, err); drop(cv); });
    }), { rootMargin: '300px 0px' });
    rows.forEach((cv) => near.observe(cv));
  }
  const idle = (cb: () => void) =>
    'requestIdleCallback' in window ? requestIdleCallback(cb, { timeout: 1500 }) : setTimeout(cb, 200);
  if (document.readyState === 'complete') idle(boot);
  else addEventListener('load', () => idle(boot), { once: true });
}
