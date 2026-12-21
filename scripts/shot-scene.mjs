// Screenshots a running 3D scene in real time (KEV-553). Chrome's own --screenshot fast-forwards the
// clock and fires before the scenes load, so this drives Chrome directly and waits for the canvases.
//   node scripts/shot-scene.mjs PORT OUT.png URL WIDTH HEIGHT SCALE ['css selector to crop to']
// PORT: any free port, a different one per parallel run. EV='js' runs in the page first and prints the
// result, e.g. EV='__film.drop(), __film.advance(6)'. Start the site with `npx astro dev --port 4399`;
// add ?motion=reduce for a settled scene, &nograin to compare without surface grain.
import { spawn } from 'node:child_process'; import { mkdtempSync, writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os';
const [port, out, url, W, H, sc, sel] = process.argv.slice(2);
const profile = mkdtempSync(`${tmpdir()}/shot-scene-`);
const ch = spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', ['--headless=new', '--use-angle=metal', '--hide-scrollbars', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`, 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let t; for (let i = 0; i < 60 && !t; i++) { await sleep(250); try { t = (await (await fetch(`http://localhost:${port}/json`)).json()).find((x) => x.type === 'page'); } catch {} }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const wait = new Map();
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) wait.get(d.id)?.(d.result);
  if (d.method === 'Runtime.exceptionThrown') console.log('EXC', d.params.exceptionDetails.exception?.description?.slice(0, 300));
  if (d.method === 'Runtime.consoleAPICalled' && /error|warning/.test(d.params.type)) console.log(d.params.type, d.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 300)); };
const send = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (e) => (await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true })).result?.value;
await send('Runtime.enable'); await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: +W, height: +H, deviceScaleFactor: +sc, mobile: +W < 700 });
await send('Page.navigate', { url }); const t0 = Date.now(); let n;
for (let i = 0; i < 60; i++) { await sleep(300); n = await ev(`[...document.querySelectorAll('canvas')].map(c=>c.classList.contains('ready')).join()`); if (n && !n.includes('false')) break; }
console.log('ready:', n, 'after', Date.now() - t0, 'ms'); await sleep(1500); if (process.env.EV) console.log(JSON.stringify(await ev(process.env.EV)));
let clip; if (sel) { clip = await ev(`(()=>{const e=document.querySelector('${sel}');e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height,scale:1}})()`); await sleep(1200); }
const r = await send('Page.captureScreenshot', { format: 'png', ...(clip ? { clip, captureBeyondViewport: false } : {}) });
writeFileSync(out, Buffer.from(r.data, 'base64')); ws.close(); ch.kill();
