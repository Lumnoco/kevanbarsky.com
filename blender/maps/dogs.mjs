// Writes the mini rack's standing dogs for blender/models/mini_rack.py. Run from the repo root after changing rack-dogs.ts: node blender/maps/dogs.mjs
import fs from 'node:fs';
import { panel, COLS, ROWS } from '../../src/scenes/rack-dogs.ts';
fs.writeFileSync(new URL('./dogs.json', import.meta.url), JSON.stringify({ cols: COLS, rows: ROWS, colors: panel().map((c) => c.slice(1)) }));
