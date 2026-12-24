// Takes Zoë's portrait for the Build monitor's screen (KEV-559) from her real model, full coat, and writes blender/maps/monitor-zoe.webp.
//   npm run dev -- --port 4480     then     node scripts/shoot-monitor.mjs     then     scripts/build-models.sh monitor
// She is photographed on black and on white, which gives a clean cut-out of every hair, then set on the screen's navy backdrop.
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const W = 1200, H = 675; // the screen is 596.7 x 335.7 mm
const OUT = fileURLToPath(new URL('../blender/maps/monitor-zoe.webp', import.meta.url));
const CHROME = process.env.CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const port = 9400 + Math.floor(Math.random() * 400), sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const chrome = spawn(CHROME, ['--headless=new', '--use-angle=metal', '--hide-scrollbars', `--remote-debugging-port=${port}`, `--user-data-dir=${mkdtempSync(join(tmpdir(), 'zoe-'))}`, 'about:blank'], { stdio: 'ignore' });
setTimeout(() => { console.error('timed out'); chrome.kill(); process.exit(1); }, 55000).unref();

let tab;
for (let i = 0; i < 60 && !tab; i++) { await sleep(200); try { tab = (await (await fetch(`http://localhost:${port}/json`)).json()).find((t) => t.type === 'page'); } catch { /* still starting */ } }
const ws = new WebSocket(tab.webSocketDebuggerUrl), waiting = new Map();
await new Promise((r) => (ws.onopen = r));
let id = 0;
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) waiting.get(d.id)?.(d.result); };
const send = (method, params = {}) => new Promise((r) => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const run = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description);
  return r.result.value;
};
await send('Page.enable');
await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 2, mobile: false });
// The same moment every time: her clock stands still and chance always falls the same way.
await send('Page.addScriptToEvaluateOnNewDocument', { source: '{let s=7;Math.random=()=>(s=(s*16807)%2147483647)/2147483647;const r=requestAnimationFrame.bind(window);window.requestAnimationFrame=(f)=>r(()=>f(0))}' });
await send('Page.navigate', { url: 'http://localhost:4480/dev/zoe-moves?plain' });
for (let i = 0; i < 140 && !(await run('!!window.__zoe && !!document.querySelector("canvas.ready")')); i++) await sleep(200);

// Straight on, a little above her eyes. Only she is drawn: no floor, no tail behind her head.
await run(`(() => {
  const z = __zoe, V = z.THREE.Vector3;
  z.pose('stand', 0.1);
  z.scene.children.forEach((o) => { if (o !== z.dog.root && !o.isLight) o.visible = false; });
  z.dog.root.traverse((o) => { if (/^tail/.test(o.name)) o.scale.setScalar(0.001); });
  z.dog.root.updateMatrixWorld(true);
  const at = (n) => z.dog.root.getObjectByName(n).getWorldPosition(new V()), eyes = at('eyeR').add(at('eyeL')).multiplyScalar(0.5);
  const aim = eyes.clone().add(new V(0, ${process.env.DROP ?? -0.035}, 0));
  z.camera.fov = 14; z.camera.near = 0.05; z.camera.updateProjectionMatrix();
  z.camera.position.copy(aim).add(new V(${process.env.FAR ?? 1.25}, 0.05, 0));
  z.camera.lookAt(aim);
})()`);
const shoot = async (hex) => {
  await run(`__zoe.scene.background = new __zoe.THREE.Color(${hex}); __zoe.draw()`);
  await sleep(300);
  const { data } = await send('Page.captureScreenshot', { format: 'png' });
  return sharp(Buffer.from(data, 'base64')).removeAlpha().raw().toBuffer({ resolveWithObject: true });
};
const black = await shoot('0x000000'), white = await shoot('0xffffff');
ws.close();
chrome.kill();

const { width, height } = black.info, out = Buffer.alloc(width * height * 3);
const EDGE = [0x14, 0x26, 0x46], GLOW = [0x4a, 0x74, 0xb4]; // lit behind her, so her black ears stand out
for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
  const o = (y * width + x) * 3, d = Math.hypot((x / width - 0.5) / 0.52, (y / height - 0.42) / 0.8), t = Math.max(0, 1 - d) ** 1.2;
  let clear = 0;
  for (let c = 0; c < 3; c++) clear += (white.data[o + c] - black.data[o + c]) / 765;
  const shine = Math.max(black.data[o], black.data[o + 1], black.data[o + 2]) / 255, tame = 1 - 0.24 * shine * shine; // the room's light and the glass brighten the screen, so her whites need headroom
  for (let c = 0; c < 3; c++) out[o + c] = Math.max(0, Math.min(255, black.data[o + c] * tame + Math.max(0, clear) * (EDGE[c] + (GLOW[c] - EDGE[c]) * t)));
}
const { size } = await sharp(out, { raw: { width, height, channels: 3 } }).resize(W, H).webp({ quality: 86 }).toFile(OUT);
console.log(OUT, size, 'bytes');
process.exit(0);
