// The 3D files' addresses and the early download (KEV-570). Read as text: these modules need the browser build to run.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';

const dir = new URL('../../src/scenes/', import.meta.url);
const read = (f) => fs.readFileSync(new URL(f, dir), 'utf8');

test('every 3D file is asked for with its version, since browsers keep it for a year', () => {
  for (const f of fs.readdirSync(dir)) {
    for (const [n, line] of read(f).split('\n').entries()) {
      if (/^\s*(\/\/|\*|\/\*)/.test(line) || f === 'files.ts') continue;
      const bare = line.replace(/modelFile\([`'][^)]*\)/g, '').replace(/\burl: '\/models\/[^']*'/, ''); // models.ts lists them; its loaders add the version
      assert.doesNotMatch(bare, /[`']\/models\//, `${f}:${n + 1} skips modelFile()`);
      assert.doesNotMatch(bare, /loadAsync\(\w+\.url\)/, `${f}:${n + 1} skips modelFile()`);
    }
  }
});

test('the early download matches the pieces on the Projects rows', () => {
  const file = Object.fromEntries([...read('models.ts').matchAll(/export const (\w+): ModelDef = \{[^]*?url: '\/models\/objects\/([\w-]+)\.glb'/g)].map((m) => [m[1], m[2]]));
  const rows = read('lineup.ts').match(/const ROWS[^]*?\n\};/)[0].split(/\n  (?=\w+: \[)/).slice(1)
    .map((r) => r.split('\n').flatMap((l) => { const m = l.match(/model: M\.(\w+)/); return m ? [{ file: file[m[1]], phone: /phone: true/.test(l) }] : []; }));
  assert.deepEqual(rows.map((r) => r.length), [6, 6, 5]);
  const want = (some) => [some.filter((p) => p.phone), some.filter((p) => !p.phone)].map((l) => l.map((p) => p.file).sort());
  const list = (name) => new Function(`return ${read('ahead.ts').match(new RegExp(`const ${name} = (\\[[^]*?\\]);`))[1]}`)().map((l) => l.sort());
  assert.deepEqual(list('FIRST'), want(rows[0]));
  assert.deepEqual(list('REST'), want(rows.slice(1).flat()));
});
