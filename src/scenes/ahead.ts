// Downloads the Projects gear while someone is still on the home page, so it is there when they click (KEV-570).
// Only downloads: getting the 3D ready still happens on /projects, in the background worker.
import { modelFile } from './files';
import workerUrl from './row-worker.ts?worker&url';

/** Files in public/models/objects: for phones, then what wider windows show as well.
 *  Same pieces as ROWS in lineup.ts, which would pull all of the 3D in if it were imported here. A test compares them. */
export const FIRST = [['headset', 'terminal', 'monitor'], ['phone', 'clipboard', 'scanner']];
export const REST = [
  ['cinema-camera', 'still-camera', 'plasma-light', 'espresso-machine', 'sewing-machine', 'handlebars'],
  ['telephoto', 'slate', 'drone', 'mini-rack', 'speaker'],
];

interface Connection { saveData?: boolean; effectiveType?: string }

/** Call once the home page has nothing left to load. */
export function loadAhead() {
  const line = (navigator as Navigator & { connection?: Connection }).connection; // Safari and Firefox don't say
  if (line?.saveData || /2g|3g/.test(line?.effectiveType ?? '')) return;
  const pick = ([phone, more]: string[][]) => (matchMedia('(max-width: 760px)').matches ? phone : [...phone, ...more]).map((f) => modelFile(`/models/objects/${f}.glb`));

  // One at a time, so it never crowds out anything the visitor asks for.
  let queue = Promise.resolve();
  const add = (urls: string[]) => urls.forEach((url) => { queue = queue.then(() => download(url)).catch(() => {}); });
  add([workerUrl, ...pick(FIRST)]);

  let asked = false;
  const wants = (e: Event) => {
    if (asked || !(e.target as Element).closest?.('a[href^="/projects/"]')) return;
    asked = true;
    add(pick(REST));
  };
  for (const kind of ['pointerover', 'touchstart', 'focusin']) document.addEventListener(kind, wants, { passive: true });
}

/** Into the browser's own store, at the lowest priority. Chrome and Firefox finish a prefetch even if the visitor moves on. */
function download(url: string) {
  const link = document.createElement('link');
  if (!link.relList.supports('prefetch')) return fetch(url, { priority: 'low' }).then((r) => r.arrayBuffer()).then(() => {});
  return new Promise<void>((done) => {
    Object.assign(link, { rel: 'prefetch', href: url, onload: () => done(), onerror: () => done() });
    document.head.append(link);
  });
}
