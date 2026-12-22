// Checks the site's CSS against docs/style-guide.md (KEV-554). Runs before every build, so a page
// that breaks the guide can't ship. On its own: `npm run check:style`.
// Where a rule really has to be broken, say why on the same line: /* style-ok: reason */
import { readFileSync, readdirSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));

// The dogs and their games have their own colors, so only the color rule skips them.
const OWN_COLORS = /(zoe|polly|ZoeFace|PollyFace)\.astro$/;
const FONTS = ['@fontsource/special-gothic-expanded-one', '@fontsource-variable/atkinson-hyperlegible-next'];

const RULES = [
  { bad: /#[0-9a-f]{3,8}\b|\b(rgba?|hsla?|oklch|oklab)\(/i, say: 'Use a color from global.css, like var(--ink).', color: true },
  { bad: /(^|[\s;{])color:\s*var\(--accent\)/, say: 'No red text: it is too weak on gray. Use a red underline or a red button.' },
  { bad: /text-transform:\s*uppercase/, say: 'No all-caps labels. Use sentence case.' },
  { bad: /letter-spacing:\s*0?\.\d*[1-9]|letter-spacing:\s*[1-9]/, say: 'No widely spaced letters.' },
  { bad: /(box|text)-shadow:(?!\s*none)/, say: 'No shadows. Use a rule or space.', color: true },
  { bad: /backdrop-filter:(?!\s*none)/, say: 'No blurred bars or panels.' },
  { bad: /gradient\(/, say: 'No decorative gradients.' },
  { bad: /border-radius:(?!\s*(var\(--radius(-ctl)?\)|0\s*[;}]|0$|inherit))/, say: 'Corners are var(--radius), or 0.' },
  { bad: /border-(top|right|bottom|left):\s*([3-9]|\d\d)px/, say: 'No colored stripe on an edge. Rules are var(--rule).' },
  { bad: /font-family:(?!\s*(var\(--font(-title)?\)|inherit))/, say: 'Two fonts only: var(--font-title) for titles, var(--font) for the rest.' },
  { bad: /(^|[\s;{])font:(?!\s*inherit)(?![^;}]*var\(--font(-title)?\))/, say: 'Two fonts only: var(--font-title) for titles, var(--font) for the rest.' },
  { bad: /font-size:\s*(0?\.\d+rem|([0-9]|1[0-5])(\.\d+)?px)/, say: 'Text is 16px (1rem) or bigger.' },
];

/** The CSS in a file with everything else blanked out, so line numbers still match. */
function cssOnly(file, text) {
  if (file.endsWith('.css')) return text.replace(/:root\s*\{[^}]*\}/g, (m) => m.replace(/[^\n]/g, ' '));
  const keep = [...text.matchAll(/<style[^>]*>([\s\S]*?)<\/style>|style="([^"]*)"/g)]
    .map((m) => { const css = m[1] ?? m[2]; const at = m.index + m[0].indexOf(css); return [at, at + css.length]; });
  let out = '', i = 0;
  for (const [a, b] of keep) { out += text.slice(i, a).replace(/[^\n]/g, ' ') + text.slice(a, b); i = b; }
  return out + text.slice(i).replace(/[^\n]/g, ' ');
}

export function checkCss(file, text) {
  const raw = text.split('\n');
  // Comments can mention anything. Blank them, but keep the line breaks.
  const css = cssOnly(file, text).replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, ' '));
  const own = OWN_COLORS.test(file);
  return css.split('\n').flatMap((line, i) =>
    /style-ok:\s*[^\s*]/.test(raw[i]) ? [] : RULES.filter((r) => !(own && r.color) && r.bad.test(line)).map((r) => `${file}:${i + 1}  ${r.say}\n    ${raw[i].trim().slice(0, 120)}`));
}

const lum = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
export const contrast = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

/** The guide's color table and global.css have to say the same thing, and text has to be readable. */
export function checkColors(guide, css) {
  const rows = { Page: '--bg', Panel: '--surface', Ink: '--ink', 'Ink, softer': '--ink-2', 'Ink, small print': '--ink-3', Red: '--accent', 'Red, pressed': '--accent-hover', 'Red, thin lines': '--accent-line' };
  const blocks = [...css.matchAll(/:root\s*\{([^}]*)\}/g)].map((m) => Object.fromEntries([...m[1].matchAll(/(--[\w-]+):\s*(#[0-9a-f]{6})/gi)].map((v) => [v[1], v[2].toLowerCase()])));
  const light = blocks[0] ?? {}, dark = { ...light, ...blocks[1] }, problems = [];
  for (const [name, token] of Object.entries(rows)) {
    const m = guide.match(new RegExp(`^\\| ${name} \\| \`(#\\w{6})\` \\| \`(#\\w{6})\` \\|`, 'm'));
    if (!m) problems.push(`docs/style-guide.md  The color table has no row for "${name}".`);
    else if (m[1].toLowerCase() !== light[token] || m[2].toLowerCase() !== dark[token])
      problems.push(`${token}  The guide says ${m[1]} and ${m[2]}, global.css says ${light[token]} and ${dark[token]}. Change both together.`);
  }
  for (const [mode, c] of [['light', light], ['dark', dark]])
    for (const [text, back] of [['--ink', '--bg'], ['--ink-2', '--bg'], ['--ink-3', '--bg'], ['--ink', '--surface'], ['--accent-ink', '--accent'], ['--accent-ink', '--accent-hover']])
      if (!c[text] || !c[back] || contrast(c[text], c[back]) < 4.5) problems.push(`${text} on ${back} (${mode})  Too hard to read: contrast must be at least 4.5.`);
  return problems;
}

export const checkFonts = (pkg) => Object.keys(pkg.dependencies ?? {}).filter((d) => d.startsWith('@fontsource') && !FONTS.includes(d)).map((d) => `package.json  ${d} is a third font. The site uses two.`);

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const read = (p) => readFileSync(join(root, p), 'utf8');
  const files = readdirSync(join(root, 'src'), { recursive: true, withFileTypes: true })
    .filter((f) => f.isFile() && /\.(astro|css)$/.test(f.name))
    .map((f) => relative(root, join(f.parentPath, f.name)))
    .filter((f) => !/^src\/(dev|pages\/dev)\//.test(f)); // tools only Kevan sees
  const problems = [...files.flatMap((f) => checkCss(f, read(f))), ...checkColors(read('docs/style-guide.md'), read('src/styles/global.css')), ...checkFonts(JSON.parse(read('package.json')))];
  if (problems.length) {
    console.error(`\nStyle guide: ${problems.length} to fix (docs/style-guide.md)\n\n${problems.join('\n')}\n`);
    process.exit(1);
  }
  console.log(`Style guide: ${files.length} files checked, 0 problems`);
}
