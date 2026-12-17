// Copies the Exact Extract web demo into public/apps/exact-extract so the site can embed it.
// It copies from a git ref (default origin/main), not the working tree, so a checkout that is
// mid-branch or mid-cleanup can't leak unmerged or private files. Only web/index.html, web/css
// and web/js are taken: the demo's tests and README stay in its repo.
// Repo defaults to ~/Developer/Wendougee; override with EXACT_EXTRACT_REPO and EXACT_EXTRACT_REF.
import { rmSync, mkdirSync, writeFileSync, existsSync, mkdtempSync, cpSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { homedir, tmpdir } from 'node:os';
import { join } from 'node:path';

const repo = process.env.EXACT_EXTRACT_REPO || join(homedir(), 'Developer', 'Wendougee');
const ref = process.env.EXACT_EXTRACT_REF || 'origin/main';
const dest = new URL('../public/apps/exact-extract/', import.meta.url).pathname;
const git = (...args) => execFileSync('git', ['-C', repo, ...args]);

if (!existsSync(join(repo, '.git'))) {
  console.error(`Exact Extract repo not found at ${repo}. Set EXACT_EXTRACT_REPO.`);
  process.exit(1);
}
if (ref.startsWith('origin/')) git('fetch', '-q', 'origin', ref.slice('origin/'.length));
const sha = git('rev-parse', '--short', ref).toString().trim();

const tmp = mkdtempSync(join(tmpdir(), 'exact-extract-'));
const tar = git('archive', '--format=tar', ref, 'web/index.html', 'web/css', 'web/js');
execFileSync('tar', ['-x', '-C', tmp], { input: tar });

rmSync(dest, { recursive: true, force: true });
mkdirSync(dest, { recursive: true });
for (const item of ['index.html', 'css', 'js']) cpSync(join(tmp, 'web', item), join(dest, item), { recursive: true });
rmSync(tmp, { recursive: true, force: true });
writeFileSync(join(dest, 'SOURCE.txt'), `Copied from the Exact Extract repo web/ at ${sha} (${ref}) by scripts/sync-exact-extract.mjs.\nOnly index.html, css/ and js/ are included.\n`);
console.log(`Synced Exact Extract demo ${sha} -> public/apps/exact-extract/`);
