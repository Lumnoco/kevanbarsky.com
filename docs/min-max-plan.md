# MIN / MAX mode plan

**Superseded 2026-12-17 (KEV-546):** MIN/MAX was removed. MIN is now the only look; this plan is history.

Status: design agreed 2026-11-13, not built.

## What the visitor sees

A `[ MIN | MAX ]` pill in the header, right of the nav, on every page.

| | MAX (today's site) | MIN |
|---|---|---|
| First visit | Default | Opt-in; choice remembered |
| Hero | Physics ball pit of the pile objects | Wireframe outlines of the same objects, in rows tilted 45°, rows slowly drifting in alternating directions |
| Colours | Dusk (near-black) | Follows the device's light/dark setting |
| Chapters | Pinned scroll, colour fades, blurred photos | Plain stacked sections: title, diorama, caption, button |
| Dioramas | Tap knocks things loose (physics) | Same diorama; tap gives a small shake, things settle back |
| Other pages | Current look | Same layout, MIN colours, no decorative motion |

Reduced-motion visitors: rows don't drift, dioramas don't shake (both modes).

## How it works

1. **Mode switch.** A tiny script in `src/layouts/Base.astro` sets `data-mode="min|max"` on `<html>` before the page paints, from a saved choice (default `max`). No flash of the wrong mode. Saving is wrapped so private browsing still works.
2. **Toggle.** New two-segment control in `src/components/Header.astro`. Clicking it updates `data-mode`, saves it, and swaps the hero scene in place (no reload).
3. **Wireframe hero.** New `src/scenes/wire.ts`. Reuses each object's builder from `pile.ts`, turns its parts into outline-only lines (three.js `EdgesGeometry`), and lays copies out on a 45° grid seen through a flat (orthographic) camera. Each row slides along its diagonal and wraps around. No physics engine loaded. Pauses when off-screen.
4. **Loading.** Each mode loads only its own scene code, so MIN never downloads the physics engine and MAX never downloads the wireframe code.
5. **Chapters.** `src/pages/index.astro` keeps one set of markup; CSS under `[data-mode=min]` turns off pinning, blurred photos and colour fades.
6. **Diorama shake.** In MIN the diorama tap plays a short wobble animation instead of a physics impulse.
7. **Colours.** MIN colour tokens in `src/styles/global.css` with light and dark variants; MAX keeps its dusk tokens.

## Small calls I'll make unless you say otherwise

- Line colour: one ink colour (no per-object colours), thin lines, lowish density so the name card stays readable.
- Hero name card stays the same text and buttons in both modes.

## Switching

- **MIN → MAX: instant.** The wireframes vanish at once and the ball pit appears empty, then fills as objects drop in (the pile's normal spawn-in, started from zero every time).
- **MAX → MIN: soft fade.** The pit fades out and the wireframe rows fade in over it (about 0.6 s), so it feels like things calming down. The physics scene is stopped once the fade finishes.

## Build order

1. Mode attribute, saved choice and header toggle (no visual change yet besides the pill).
2. MIN colours and stacked chapters (CSS only).
3. Wireframe hero scene.
4. Diorama shake.
5. Phone check in both modes, light and dark.
