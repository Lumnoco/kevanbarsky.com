// usage: node shot.mjs <url> <outdir> <prefix>
// Screenshots url in MAX/MIN x light/dark x 375/1280 via headless Chrome + CDP.
import { spawn } from 'node:child_process';
import { writeFileSync, mkdtempSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [url, out, prefix] = process.argv.slice(2);
const chrome = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const dir = mkdtempSync(join(tmpdir(), 'shot-'));
const proc = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${dir}`, '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws;
for (let i = 0; i < 40; i++) {
  try {
    const port = readFileSync(join(dir, 'DevToolsActivePort'), 'utf8').split('\n')[0];
    const list = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
    const page = list.find((t) => t.type === 'page');
    ws = new WebSocket(page.webSocketDebuggerUrl);
    await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
    break;
  } catch { await sleep(250); }
}
let id = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });

await send('Page.enable');
await send('Page.navigate', { url });
await sleep(1500);
for (const mode of ['max', 'min']) for (const scheme of ['light', 'dark']) for (const w of [375, 1280]) {
  if (mode === 'max' && scheme === 'light' && false) continue;
  await send('Emulation.setDeviceMetricsOverride', { width: w, height: w === 375 ? 812 : 800, deviceScaleFactor: 1, mobile: w === 375 });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: scheme }] });
  await send('Runtime.evaluate', { expression: `localStorage.setItem('mode','${mode}')` });
  await send('Page.reload', { ignoreCache: true });
  await sleep(2500);
  const info = await send('Runtime.evaluate', { expression: 'location.href+" "+document.documentElement.dataset.mode+" "+innerWidth' }); console.log(info.result?.result?.value);
  const { result } = await send('Page.captureScreenshot', { format: 'png' });
  const f = join(out, `${prefix}-${mode}-${scheme}-${w}.png`);
  writeFileSync(f, Buffer.from(result.data, 'base64'));
  console.log(f);
}
ws.close(); proc.kill();
