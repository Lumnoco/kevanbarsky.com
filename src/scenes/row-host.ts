// The page's side of a Projects row (KEV-558). The 3D itself (lineup.ts) runs in a background worker, so getting it
// ready can't freeze scrolling and taps. Browsers that can't draw 3D in a worker run the same file in the page.
import { handOver } from './hand-over';
import type { Row, RowOptions, View } from './lineup';
import workerUrl from './row-worker.ts?worker&url'; // written the same way in ahead.ts, so both mean the same file
import type { FromWorker, ToWorker } from './row-worker';

const PAD = 16; // same as in lineup.ts, which would pull all of the 3D into the page if it were imported here
const PHONE = '(max-width: 760px)'; // same as the page's breakpoint

let shared: Promise<Worker | null> | undefined;
/** One worker for every row on the page, or null where it can't draw 3D. */
const getWorker = () => (shared ??= new Promise<Worker | null>((done) => {
  if (!('transferControlToOffscreen' in HTMLCanvasElement.prototype)) { done(null); return; }
  try {
    const worker = new Worker(workerUrl, { type: 'module' });
    const answer = (ok: boolean) => { if (!ok) worker.terminate(); done(ok ? worker : null); };
    // Its first message says whether it can. Asked before any canvas is handed over, because that can't be undone.
    worker.addEventListener('message', (e: MessageEvent<FromWorker>) => answer(e.data.type === 'hello' && e.data.can), { once: true });
    worker.addEventListener('error', () => answer(false), { once: true });
  } catch { done(null); }
}));

let count = 0;
/** Starts a row in the worker and returns the same controls it would have in the page. */
function startInWorker(worker: Worker, drawn: OffscreenCanvas, name: string, opts: RowOptions, view: View) {
  const id = ++count;
  const send = (m: ToWorker, move: Transferable[] = []) => worker.postMessage(m, move);
  return new Promise<Row>((done, fail) => {
    const hear = (e: MessageEvent<FromWorker>) => {
      const m = e.data;
      if (m.type === 'hello' || m.id !== id) return;
      worker.removeEventListener('message', hear);
      if (m.type === 'failed') { fail(new Error(m.why)); return; }
      done({
        view: (...with_) => send({ id, call: 'view', with: with_ }),
        seen: (...with_) => send({ id, call: 'seen', with: with_ }),
        hidden: (...with_) => send({ id, call: 'hidden', with: with_ }),
        point: (...with_) => send({ id, call: 'point', with: with_ }),
      });
    };
    worker.addEventListener('message', hear);
    send({ id, start: { canvas: drawn, name, opts, view } }, [drawn]);
  });
}

/** Starts the row a canvas asks for (data-row, data-few, data-only) and keeps it informed. Resolves once it shows. */
export async function hostRow(asked: HTMLCanvasElement, { reducedMotion = false, inPage = false } = {}) {
  let canvas = asked; // Safari may need a new copy, see hand-over.ts
  const phone = matchMedia(PHONE);
  const view = (): View => ({ width: canvas.clientWidth, height: canvas.clientHeight, dpr: devicePixelRatio, phone: phone.matches });
  const opts: RowOptions = {
    only: canvas.dataset.only,
    few: 'few' in canvas.dataset,
    still: reducedMotion || matchMedia('(prefers-reduced-motion: reduce)').matches,
    touch: matchMedia('(hover: none)').matches,
    mobile: matchMedia('(max-width: 760px), (pointer: coarse)').matches,
  };
  const name = canvas.dataset.row!;
  const worker = inPage ? null : await getWorker();
  let row: Row;
  if (worker) {
    const given = handOver(canvas);
    canvas = given.canvas;
    try {
      row = await startInWorker(worker, given.drawn, name, opts, view());
    } catch (err) {
      if (canvas !== asked) canvas.replaceWith(asked); // the caller clears away the one it asked for
      throw err;
    }
  } else row = await (await import('./lineup')).startLineup(canvas, name, opts, view());
  canvas.classList.add('ready');

  new IntersectionObserver((all) => { const e = all.at(-1)!; row.seen(e.isIntersecting, e.intersectionRatio); }, { threshold: [0, 0.4] }).observe(canvas);
  document.addEventListener('visibilitychange', () => row.hidden(document.hidden));
  row.hidden(document.hidden);
  new ResizeObserver(() => row.view(view())).observe(canvas);
  phone.addEventListener('change', () => row.view(view()));

  // Hovering: a mouse only; a tap opens the link.
  const link: HTMLElement = canvas.closest('a') ?? canvas;
  link.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    const b = canvas.getBoundingClientRect();
    row.point(e.clientX - b.left - PAD, b.bottom - e.clientY);
  });
  link.addEventListener('pointerleave', () => row.point());
}
