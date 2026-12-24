// The home page's line drawings (KEV-566): the built file holds every object on the list, and stays small.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { LINE_OBJECTS } from '../../src/scenes/line-objects.ts';

const file = fs.readFileSync(new URL('../../public/models/home-lines.bin', import.meta.url));
const list = JSON.parse(file.subarray(4, 4 + file.readUInt32LE(0)).toString());

test('home-lines.bin matches line-objects.ts (else run scripts/make-line-objects.mjs)', () => {
  assert.deepEqual(list.map((o) => o.file), LINE_OBJECTS.map((o) => o.only ?? o.file));
  const data = list.reduce((sum, o) => sum + o.bytes[0] + o.bytes[1], 0);
  assert.equal(4 + file.readUInt32LE(0) + data, file.length);
});
test('home-lines.bin stays under 1.2 MB', () => assert.ok(file.length < 1_200_000, `${file.length} bytes`));
