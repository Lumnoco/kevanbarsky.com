# Favicon options (KEV-434 D), work in progress

**Live since 2026-11-16 (PR #11):** `zoe-tab-b.svg` is `public/favicon.svg` (browser tab) and
`zoe-v3-leap-180.png` is `public/apple-touch-icon.png` (iPhone home screen). Everything else here is history.
To ship a different one: copy its SVG to `public/favicon.svg` and its `-180.png` to `public/apple-touch-icon.png`,
then change the `?v=` tag on both icon links in `src/layouts/Base.astro` so browsers drop their cached icon.

## Where it stands (2026-11-15)
Kevan picked Zoë. Latest and best: **take three** (`../favicon-zoe-take3.png`), drawn with a Fable advisor.
- `zoe-v3-head.svg`: three-quarter head, mouth open, teeth, tongue out. Reads at 32/180 px, soft at 16 px.
- `zoe-v3-leap.svg`: leaping for the green-dot ball. Kevan liked it. Great at 180, a smudge at 16 px.
- Idea: head for the browser tab, leap for the iPhone icon.

## History (comparison sheets in `docs/img/`)
- `favicon-options.png`: first round (Zoë flat face, Polly, espresso cup, green dot).
- `favicon-zoe-pixel.png`: pixel Zoë A/B/C in Polly's sprite style.
- `favicon-zoe-photo.png`: pixel D/E drawn from Kevan's photos.
- `favicon-zoe-merle.png`: D with more merle (D2/D3) and both ears.
- `favicon-zoe-d4.png`: D3's left side mirrored. Kevan: "not really reading as a dog."
- `favicon-zoe-take2.png`: bold head/leap (rejected: one-eyed head; leap needed another go).
- `wip/`: Fable's frontal head (both eyes) and an earlier side-head round, plus its preview sheet.

## Tools
- `tools/gen*.py`: pixel-face generators (gen2 = D/E, gen3 = D2/D3/D4, gen4 = redrawn pixel front/side).
  gen.py's option C needs a dump of the in-game sprite; see the comments.
- `tools/shot.mjs`: headless-Chrome screenshots of a page in MAX/MIN × light/dark × 375/1280.
- Kevan's reference photos are kept out of the repo on purpose (in his Downloads: IMG_5290, IMG_5067, IMG_2921).
- Kevan's style references were Icons8 stock icons: style only, never trace them.
