// Copies the Bag Designer app into public/apps/bag-designer so the site can embed it.
// Only index.html, css/ and js/ are copied (same set as the app's .vercelignore):
// examples/ holds personal measurements and must never be published.
// Source defaults to ~/Developer/bag designer; override with BAG_DESIGNER_SRC.
import { cpSync, rmSync, mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { homedir } from 'node:os';
import { join } from 'node:path';

const src = process.env.BAG_DESIGNER_SRC || join(homedir(), 'Developer', 'bag designer');
const dest = new URL('../public/apps/bag-designer/', import.meta.url).pathname;

if (!existsSync(join(src, 'index.html'))) {
  console.error(`Bag Designer not found at ${src}. Set BAG_DESIGNER_SRC.`);
  process.exit(1);
}

rmSync(dest, { recursive: true, force: true });
mkdirSync(dest, { recursive: true });
for (const item of ['index.html', 'css', 'js']) cpSync(join(src, item), join(dest, item), { recursive: true });

let sha = 'unknown';
try { sha = execFileSync('git', ['-C', src, 'rev-parse', '--short', 'HEAD']).toString().trim(); } catch {}
writeFileSync(join(dest, 'SOURCE.txt'), `Copied from Lumnoco/bag-designer at ${sha} by scripts/sync-bag-designer.mjs.\nOnly index.html, css/ and js/ are included.\n`);
console.log(`Synced Bag Designer ${sha} -> public/apps/bag-designer/`);
