// Runs the Projects rows' 3D (lineup.ts) away from the page, so it can't freeze scrolling (KEV-558). See row-host.ts.
import { startLineup, type Row, type RowOptions, type View } from './lineup';

type Call = { [K in keyof Row]: { id: number; call: K; with: Parameters<Row[K]> } }[keyof Row];
export type ToWorker = { id: number; start: { canvas: OffscreenCanvas; name: string; opts: RowOptions; view: View } } | Call;
export type FromWorker = { type: 'hello'; can: boolean } | { type: 'ready'; id: number } | { type: 'failed'; id: number; why: string };

const say = (m: FromWorker) => postMessage(m);
const rows = new Map<number, Row>();

addEventListener('message', async ({ data: m }: MessageEvent<ToWorker>) => {
  if ('call' in m) { (rows.get(m.id)?.[m.call] as ((...a: unknown[]) => void) | undefined)?.(...m.with); return; }
  try {
    const { canvas, name, opts, view } = m.start;
    rows.set(m.id, await startLineup(canvas, name, opts, view));
    say({ type: 'ready', id: m.id });
  } catch (err) {
    say({ type: 'failed', id: m.id, why: String(err) });
  }
});

function can() {
  try {
    if (typeof requestAnimationFrame !== 'function') return false;
    const gl = new OffscreenCanvas(1, 1).getContext('webgl2');
    gl?.getExtension('WEBGL_lose_context')?.loseContext(); // phones allow only a few at once
    return !!gl && !!new OffscreenCanvas(1, 1).getContext('2d');
  } catch { return false; }
}
say({ type: 'hello', can: can() });
