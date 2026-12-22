// Every rule in scripts/check-style.mjs catches what it should, and leaves good CSS alone.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { checkColors, checkCss, checkFonts } from '../../scripts/check-style.mjs';

const page = (css) => `---\nconst a = '#fff';\n---\n<p>#fff</p>\n<style>\n  .x { ${css} }\n</style>\n`;
const bad = ['color: #ff0000;', 'background: rgb(1 2 3);', 'color: var(--accent);', 'text-transform: uppercase;', 'letter-spacing: 0.08em;', 'letter-spacing: 1px;',
  'box-shadow: 0 2px 4px var(--ink);', 'backdrop-filter: blur(4px);', 'background: linear-gradient(var(--bg), var(--ink));', 'border-radius: 999px;', 'border-left: 4px solid var(--accent);',
  'font-family: Inter, sans-serif;', 'font: 400 1rem/1.2 Inter;', 'font-size: 0.8rem;', 'font-size: 13px;'];
for (const css of bad) test(`catches ${css}`, () => assert.equal(checkCss('src/pages/a.astro', page(css)).length, 1));

const good = ['color: var(--ink);', 'text-decoration-color: var(--accent);', 'background: var(--accent);', 'letter-spacing: -0.02em;', 'letter-spacing: 0;', 'border-radius: var(--radius);', 'border-radius: 0;',
  'border-top: var(--rule);', 'font: 400 19px/1.3 var(--font-title);', 'font: inherit;', 'font-size: 1rem;', 'font-size: 1.15rem;', 'font-size: 18px;', '/* no #fff here */', 'color: #fff; /* style-ok: test */'];
for (const css of good) test(`allows ${css}`, () => assert.deepEqual(checkCss('src/pages/a.astro', page(css)), []));

test('reports the right line', () => assert.match(checkCss('a.astro', page('color: #fff;'))[0], /^a\.astro:6 /));
test('an exception needs a reason', () => assert.equal(checkCss('a.astro', page('color: #fff; /* style-ok: */')).length, 1));
test('the games keep their own colors, not their own fonts', () => {
  assert.deepEqual(checkCss('src/pages/zoe.astro', page('color: #fff;')), []);
  assert.equal(checkCss('src/pages/zoe.astro', page('font-family: Inter;')).length, 1);
});
test('the guide and global.css agree, and a change to one alone is caught', () => {
  const guide = readFileSync('docs/style-guide.md', 'utf8'), css = readFileSync('src/styles/global.css', 'utf8');
  assert.deepEqual(checkColors(guide, css), []);
  assert.ok(checkColors(guide, css.replaceAll('#b3211a', '#b32100')).length > 0);
  assert.ok(checkColors(guide, css.replace('--ink-3: #434443', '--ink-3: #8a8a8a')).some((p) => p.includes('Too hard to read')));
});
test('a third font is caught', () => assert.equal(checkFonts({ dependencies: { '@fontsource-variable/inter': '5.3.0' } }).length, 1));
