// Copies the Seam Allowance app (formerly Bag Designer) into public/apps/bag-designer so the site can embed it.
// Copied: the page, its styles, scripts and icons, and docs/AGENTS.md, which "Design with AI" reads.
// examples/ holds personal measurements and must never be published, so only the items listed here are copied.
// Left out: the app's install and offline part (js/pwa.js, sw.js, the manifest). Looking at a
// project page shouldn't store an app in the visitor's browser (KEV-569).
// Source defaults to ~/Developer/bag designer; override with BAG_DESIGNER_SRC.
import { cpSync, rmSync, mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';

const src = process.env.BAG_DESIGNER_SRC || join(homedir(), 'Developer', 'bag designer');
const dest = new URL('../public/apps/bag-designer/', import.meta.url).pathname;
const items = ['index.html', 'css', 'js', 'icons', 'docs/AGENTS.md'];

const missing = items.filter((item) => !existsSync(join(src, item)));
if (missing.length) {
  console.error(`Not found in ${src}: ${missing.join(', ')}. Set BAG_DESIGNER_SRC, or update the list in this script.`);
  process.exit(1);
}

// Take the install part out of the page before touching the old copy, so a change in the app can't leave a half-synced one.
const page = readFileSync(join(src, 'index.html'), 'utf8')
  .replace(/^.*<script src="js\/pwa\.js".*\n/m, '')
  .replace(/^.*<meta name="(?:apple-)?mobile-web-app-.*\n/gm, '')
  .replace(/^\s*<!-- Installable app[\s\S]*?-->\n/m, '');
if (/pwa\.js|manifest|web-app/.test(page)) {
  console.error('The app’s install part has changed: update this script so the site’s copy still leaves it out.');
  process.exit(1);
}

rmSync(dest, { recursive: true, force: true });
for (const item of items) {
  mkdirSync(dirname(join(dest, item)), { recursive: true });
  cpSync(join(src, item), join(dest, item), { recursive: true });
}
rmSync(join(dest, 'js/pwa.js'), { force: true });
writeFileSync(join(dest, 'index.html'), page);

let sha = 'unknown';
try { sha = execFileSync('git', ['-C', src, 'rev-parse', '--short', 'HEAD']).toString().trim(); } catch {}
writeFileSync(join(dest, 'SOURCE.txt'), `Copied from Lumnoco/bag-designer at ${sha} by scripts/sync-bag-designer.mjs.\nIncluded: ${items.join(', ')}, without the app's install and offline part.\n`);
console.log(`Synced Seam Allowance ${sha} -> public/apps/bag-designer/`);
