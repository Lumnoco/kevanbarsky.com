// The demo's js/ files are classic browser scripts that also set module.exports for Node.
// This repo's package.json says "type": "module", so plain require() would treat them as
// ES modules and drop those exports. load() runs each file as CommonJS instead.
import fs from 'node:fs';
import vm from 'node:vm';

const dir = new URL('../../public/apps/exact-extract/js/', import.meta.url);

export function load(name) {
  const src = fs.readFileSync(new URL(name, dir), 'utf8');
  const module = { exports: {} };
  vm.runInThisContext(`(function (module, exports) {${src}\n})`, { filename: name })(module, module.exports);
  return module.exports;
}
