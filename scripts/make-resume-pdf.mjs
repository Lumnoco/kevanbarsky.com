// Regenerates public/Kevan-Barsky-Resume.pdf from the built /resume/ page (its print styles).
// Run after editing the resume: `npm run build && npm run pdf`, then commit the PDF.
// Uses the Chrome already on the machine in headless mode, so it adds no dependencies and the
// Cloudflare build does not need a browser (it just serves the committed PDF).
// Set CHROME_PATH to use a different Chromium-based browser.
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { extname, join, normalize } from 'node:path';

const dist = new URL('../dist/', import.meta.url).pathname;
const out = new URL('../public/Kevan-Barsky-Resume.pdf', import.meta.url).pathname;
const chrome = [process.env.CHROME_PATH, '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium']
  .find((p) => p && existsSync(p));
if (!chrome) throw new Error('No Chrome found. Set CHROME_PATH.');
if (!existsSync(join(dist, 'resume/index.html'))) throw new Error('Run `npm run build` first.');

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
const url = `http://127.0.0.1:${server.address().port}/resume/`;
try {
  await promisify(execFile)(chrome, ['--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--virtual-time-budget=5000',
    `--print-to-pdf=${out}`, url], { timeout: 60000 });
  console.log('wrote', out);
} finally { server.close(); }
