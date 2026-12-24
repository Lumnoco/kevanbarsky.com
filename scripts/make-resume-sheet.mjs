// The sheet Zoë carries (KEV-562): the first page of the resume PDF as a small picture. Run after `npm run pdf`. macOS only (sips).
import { execFileSync } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import sharp from 'sharp';
// Its text is printed heavier than on the real page, so it still reads as text at the size of a dog's mouthful.
const png = `${mkdtempSync(`${tmpdir()}/sheet-`)}/page.png`;
execFileSync('sips', ['-s', 'format', 'png', '-Z', '1320', 'public/Kevan-Barsky-Resume.pdf', '--out', png], { stdio: 'ignore' });
const { size, width, height } = await sharp(png).flatten({ background: '#fff' }).blur(0.8).linear(2.6, -408).webp({ quality: 72 }).toFile('public/models/resume-sheet.webp');
console.log(`public/models/resume-sheet.webp ${width}x${height}, ${size} bytes`);
