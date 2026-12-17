// Regenerates public/og.jpg, the 1200×630 link-preview card (KEV-546), from the built home page:
// the hero alone (?card hides the header, footer and peeking dogs). Run after changing the hero:
// `npm run build && npm run card`, then commit og.jpg. Same headless-Chrome approach as
// make-resume-pdf.mjs; SwiftShader draws the WebGL outline drawings without a GPU.
// Set CHROME_PATH to use a different Chromium-based browser.
import { createServer } from 'node:http';
import { readFile, stat, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { extname, join, normalize } from 'node:path';
import { tmpdir } from 'node:os';

const dist = new URL('../dist/', import.meta.url).pathname;
const out = new URL('../public/og.jpg', import.meta.url).pathname;
const png = join(tmpdir(), `og-${process.pid}.png`);
const chrome = [process.env.CHROME_PATH, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium']
  .find((p) => p && existsSync(p));
if (!chrome) throw new Error('No Chrome found. Set CHROME_PATH.');
if (!existsSync(join(dist, 'index.html'))) throw new Error('Run `npm run build` first.');

const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.json': 'application/json' };
const server = createServer(async (req, res) => {
  let p = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname));
  let file = join(dist, p);
  try { if ((await stat(file)).isDirectory()) file = join(file, 'index.html'); } catch {}
  try {
    res.writeHead(200, { 'content-type': types[extname(file)] ?? 'application/octet-stream' });
    res.end(await readFile(file));
  } catch { res.writeHead(404).end(); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const url = `http://127.0.0.1:${server.address().port}/?card`;
const run = promisify(execFile);
try {
  await run(chrome, ['--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--hide-scrollbars',
    '--force-prefers-reduced-motion', '--blink-settings=preferredColorScheme=1', '--window-size=1200,630',
    '--virtual-time-budget=15000', `--screenshot=${png}`, url], { timeout: 120000 });
  // JPEG keeps the card small for link unfurlers (macOS sips).
  await run('sips', ['-s', 'format', 'jpeg', '-s', 'formatOptions', '85', png, '--out', out]);
  console.log('wrote', out);
} finally { server.close(); await rm(png, { force: true }); }
