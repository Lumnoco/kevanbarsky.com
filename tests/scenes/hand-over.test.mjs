// Safari can refuse a canvas nothing has touched; the page then swaps in a copy (KEV-556).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { handOver } from '../../src/scenes/hand-over.ts';

const canvas = (refuses, copy) => ({
  replacedBy: undefined,
  transferControlToOffscreen() { if (refuses) throw new Error('InvalidStateError'); return { from: this }; },
  cloneNode: () => copy,
  replaceWith(c) { this.replacedBy = c; },
});

test('a canvas the browser accepts stays on the page', () => {
  const c = canvas(false), got = handOver(c);
  assert.equal(got.canvas, c);
  assert.equal(got.drawn.from, c);
  assert.equal(c.replacedBy, undefined);
});

test('a refused canvas is replaced by a copy, which the worker draws on', () => {
  const copy = canvas(false), c = canvas(true, copy), got = handOver(c);
  assert.equal(got.canvas, copy);
  assert.equal(got.drawn.from, copy);
  assert.equal(c.replacedBy, copy);
});

test('if the copy is refused as well, the page is left as it was and the caller hears about it', () => {
  const c = canvas(true, canvas(true));
  assert.throws(() => handOver(c), /InvalidStateError/);
  assert.equal(c.replacedBy, undefined);
});
