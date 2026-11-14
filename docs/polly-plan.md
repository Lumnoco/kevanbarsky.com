# Polly easter egg — plan (draft, 2026-11-14)

Polly: our white terrier mix. Zoë's egg is a 3D fetch game at `/zoe`. Polly's is the opposite on purpose: a small **pixel-art side scroller** at `/polly`, about a minute long, ending at the résumé.

## The game in one line
Polly runs right, dodging the three things she hates, collecting her favorite toys, and ends by dragging the visitor to the résumé.

## Controls
One button: tap the screen, Space or click = **jump** (hold = higher jump). Works the same on phone and desktop. No swipes or flicks, since Zoë's flick feel on a real phone is still unverified.

## The three stages (~20 s each)
Each stage is a short auto-running stretch with one "villain" theme. Toys float along the route; collecting them is the score, and they're shown in a row at the top.

| Stage | Scene | What she dodges | Stage ends when… |
|---|---|---|---|
| 1. Bath time | Bathroom → backyard | Rolling shampoo bottles, a sudsy bath the visitor must jump over, a dripping showerhead | She leaps over the tub and shakes dry (water-spray pixel burst) |
| 2. Nail trim | Hallway / vet-ish room | Clippers that snap open and closed (time the jump), a nail file sliding along the floor | She hides under a blanket; the clippers give up |
| 3. Brushing | Living room | Brushes swooping in from above (duck = don't jump), a bouncing comb | She grabs her favorite toy and does zoomies |

**Getting hit never ends the game.** Polly does an indignant "boing", loses one toy that bounces away, and keeps going. Nobody can get stuck short of the résumé.

## Finale: Polly takes you to the résumé
After stage 3, Polly trots back holding her favorite toy, drops it, then grabs the résumé, runs off the right edge of the screen, and the camera follows her to a pixel "door" labelled **Résumé**. A speech bubble ("Dad's résumé →", wording TBD) is the CTA. Clicking it opens `/resume/`. Same rule as Zoë: only that deliberate click opens the page (plus an automatic open after the last beat, if you want parity with Zoë's finale).

## How visitors find her (open question)
Zoë peeks from the footer on every page. Options for Polly:
- **A (my pick):** Polly peeks from the *other* side of the footer, only on `/zoe` and the 404 page, so she's a second-level find.
- B: Both dogs peek from the footer on every page.
- C: Alternate dogs randomly per page load.

## Tech: right-sized
- A plain `<canvas>` with `imageSmoothingEnabled = false`, a small hand-written game loop in `src/scenes/polly.ts`, and a page at `src/pages/polly.astro`. **No game engine, no new dependency**, and none of the Three.js/Rapier stack.
- Sprites are tiny pixel grids (e.g. Polly at 24×20 px, scaled 4×) drawn from a palette in code, or one PNG sprite sheet in `public/polly/`. All original art; I'll draw Polly from your photos. No outside sprites or fonts, so nothing new in `THIRD_PARTY.md`.
- Sound: none by default (optional tiny "boing" later).
- Copies Zoë's conventions: `?still` = reduced motion (static comic strip of the 3 stages + the CTA), dev-only `?stay` skips the résumé redirect, a `window.pollyGame.debug()` hook in dev, a 375×812 phone layout, and Min mode shows a flat Polly face + the CTA.

## Build order (each one a small commit)
1. Polly sprite: idle, run (4 frames), jump, hit, shake. **Your review gate:** does it look like Polly?
2. Engine: loop, jump, scrolling ground, collisions, toy pickups.
3. Stage 1 → 2 → 3 obstacles and scenery.
4. Finale + CTA + résumé hand-off.
5. Reduced motion, Min mode, phone layout, entry point.

## How it'll be verified
`npm run check` 0 errors, `npm run build` includes `/polly` and no `/dev` routes, play-through on desktop + 375×812 emulation, `?still`, Min mode. A real phone stays UNVERIFIED until you try it.

## What I need from you
1. **Photos** of Polly (2–3: side view, face). "White terrier mix" isn't enough to draw a recognizable sprite: ears (up/flop?), tail, coat (wiry/fluffy), any markings or eye/nose color.
2. **Her favorite toys, by name** (4–6). One of them should be *the* favorite for the finale.
3. **Tone:** does Polly dodge the grooming (escape artist), or endure it grudgingly?
4. **Entry point:** A, B or C above.
5. Quick check: "path time" = **bath time**, right?
