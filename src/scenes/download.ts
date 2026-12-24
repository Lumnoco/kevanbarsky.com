// Getting files before they are asked for (KEV-570, KEV-574).
import { modelFile } from './files';

interface Connection { saveData?: boolean; effectiveType?: string }

/** Someone saving data or on a slow line only gets what they ask for. Safari and Firefox don't say. */
export function sparing() {
  const line = (navigator as Navigator & { connection?: Connection }).connection;
  return !!line?.saveData || /2g|3g/.test(line?.effectiveType ?? '');
}

/** Into the browser's own store, at the lowest priority. Chrome and Firefox finish a prefetch even if the visitor moves on. */
export function download(url: string) {
  const link = document.createElement('link');
  if (!link.relList.supports('prefetch')) return fetch(url, { priority: 'low' }).then((r) => r.arrayBuffer()).then(() => {});
  return new Promise<void>((done) => {
    Object.assign(link, { rel: 'prefetch', href: url, onload: () => done(), onerror: () => done() });
    document.head.append(link);
  });
}

/** Zoë's own files, from the moment someone reaches for a link to her page. */
export function headStartForZoe() {
  const reach = (e: Event) => {
    if (!(e.target as Element).closest?.('a[href="/zoe/"]')) return;
    for (const kind of KINDS) document.removeEventListener(kind, reach);
    if (!sparing()) for (const f of ['zoe-rigged.glb', 'zoe-coat.bin']) download(modelFile(`/models/${f}`)).catch(() => {});
  };
  for (const kind of KINDS) document.addEventListener(kind, reach, { passive: true });
}
const KINDS = ['pointerover', 'touchstart', 'focusin'];
