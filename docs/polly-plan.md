# Polly easter egg — plan (draft, 2026-11-14)

Polly: our white terrier mix. Zoë's egg is a 3D fetch game at `/zoe`. Polly's is the opposite on purpose: a small **pixel-art side scroller** at `/polly`, three levels of 45–90 s each (aim ~60 s), ending at the résumé. Length is not constrained by recruiters (Kevan, 2026-11-14), so no skip link or level picker.

## The game in one line
Polly runs right, dodging the three things she hates, collecting her favorite toys, and ends by dragging the visitor to the résumé.

## Polly's look (from Kevan's 6 photos, 2026-11-14)
White terrier × chihuahua × mutt. What the sprite must get right, most recognizable first:
- **Comically long, thin legs** — the main gag. Exaggerate them in pixel form; the body is a small scruffy loaf on stilts.
- **Wiry, scruffy white coat** with flyaway wisps on the head, beard and legs (a 1-px ragged outline and a few stray pixels, not a smooth silhouette).
- **Faint cream stripe** down the back.
- **Semi-folded ears**: they stand up at the base and tip forward, with pinkish-cream insides. In the side view one ear flops forward.
- **Bushy brows and beard**, dark brown eyes, a **brown-pink nose** (not black).
- **Long, plumed tail** carried up and over when she's happy.
- Expressions: the snaggle-toothed snarl-grin (photo 1) = her "hit" / "NO." face for the grooming stages; the giant yawn = idle; the sleepy curl = the `?still` cover.
- Optional costume: her **orange jacket** from the beach photo.

The photos stay in `~/Downloads`; they don't go in the repo.

## Her toys (pickups)
Eagle plush, coffee mug, nylabone, dehydrated cheese, the blue dragon, and **Zoë**. The first five are the pickups scattered through the stages. Zoë is the finale (below).

## Controls
One button: tap the screen, Space or click = **jump** (hold = higher jump). Works the same on phone and desktop. No swipes or flicks, since Zoë's flick feel on a real phone is still unverified.

## Interactions (decided 2026-11-14)
1. **Finding her:** Polly's pixel face peeks from the footer next to Zoë's, with an ear flick on hover or tap. Clicking it opens `/polly`.
2. **Start screen:** Polly idles with her yawn under "Tap or press Space to start." Tapping Polly herself gets her snarl-grin. If the browser remembers a level she reached, it offers "Continue."
3. **Running:** she runs on her own. Jump with tap, Space, ↑ or W. Holding gives a higher jump, and releasing early cuts it short. About 80 ms of grace after leaving a ledge, and an early tap is buffered for about 100 ms. No duck: the level 3 brushes fly high, so the move there is not to jump.
4. **Hit:** her "NO." face and a small knock-back. She **keeps every toy she has collected**, but the hit **ends the power that's running** (decided 2026-11-14 after the gate 1 phone test: dropping a toy let you re-grab it and restart its power). About 1 s of blinking invulnerability. **Never a game over.** `navigator.vibrate` on hit, which only works on Android; feature-detect it.
5. **Toys = power-ups.** Each activates on pickup, lasts about 4 s with a timer ring around its icon in the toy row, and only one runs at a time (a new one replaces the old). Place each toy just before the section where it shines.
   - **Eagle:** temporary flight. Holding the button makes her rise, releasing lets her glide, and she flies over everything.
   - **Blue dragon:** fire breath. A pixel flame burns the next obstacles ahead of her into puffs of smoke.
   - **Dehydrated cheese:** invincible zoomies. Faster, with a sparkle trail, and obstacles bounce off her.
   - **Nylabone:** a shield that absorbs one hit; she chomps the obstacle.
   - **Coffee mug:** slow motion for everything except Polly.
   - Zoë is the finale, not a pickup.
6. **Between levels:** the escape moment (shaking dry, the blanket, finding Zoë), then a title card such as "Level 2 · Nail trim" that continues on a tap or after 2 s.
7. **Pause:** automatic when the tab or app is hidden. P or Esc on a keyboard, and a small pause button on phones.
8. **Finale:** the tug-of-war **plays out on its own** (about 4 s, no input). They drop the résumé, it sparkles on the sand, and they run off. The résumé opens **on a bubble click or automatically after the last beat**, as in Zoë's finale. Dev-only `?stay` blocks the auto-open. Afterwards: "Play again", plus a level picker unlocked by finishing.
9. **Phones held upright:** the 320×180 game sits at the top, and **the whole lower half is one big tap area** with a faint "tap to jump" hint. Holding the phone sideways fills the screen with the game.
10. **Sound:** none for now.
11. **Accessibility:** `?still` and reduced motion show a still comic strip of the three levels, then the link. Fully keyboard playable. Level changes are announced in an `aria-live` region.

## The three stages: one escape, home → neighborhood → beach (45–90 s each, aim ~60 s)
Each stage is a place Polly flees to, so the levels read as one story. Toys float along the route; collecting them is the score, shown in a row at the top.

**Level structure:** each level is ~6 sections of ~10 s (e.g. "hallway", "living room") with a short calm beat between them; difficulty ramps within each level and across levels. Every scene has 3 parallax layers (far, mid, ground) for depth.

| Stage | Environment (sections) | What she dodges | Palette | Stage ends when… |
|---|---|---|---|---|
| 1. Bath time | **The house:** steamy bathroom → hallway → living room (gray couch, tan leather chair, window, from the photos) → kitchen → dog door | Shampoo bottles, puddles, a thrown towel, laundry basket to jump, a sudsy tub | Warm interior; steam fades as she leaves the bathroom | She bursts out the dog door and shakes dry (water-spray pixel burst) |
| 2. Nail trim | **Seattle sidewalk:** front steps → wet sidewalk with parked cars → bus stop → coffee shop (coffee-mug pickup) → café patio. Space Needle and hills in the far layer | Clippers snapping at curb height, umbrellas popping open, a rolling nail file, puddles | Gray-green drizzle, rain streaks | She dives under a blanket on the café patio; the clippers give up |
| 3. Brushing | **Puget Sound beach:** path down to the shore → driftwood logs → tide line with incoming waves → open sand. Islands and a ferry in the far layer. Polly wears her orange jacket | Brushes swooping like gulls (time the jump between them), a bouncing comb, driftwood, waves | Overcast to golden sunset by the end | She meets Zoë on the sand → finale |

**Getting hit never ends the game.** Polly does an indignant "boing", loses whatever power was running (never a toy), and keeps going. Nobody can get stuck short of the résumé.

## Background art direction (decided 2026-11-14: highly detailed, 16-bit action-platformer era)
Kevan liked the Mega Man X–era SNES backgrounds. We borrow the **era's techniques**, never that game's art, layouts or palettes.

What makes those backgrounds read as detailed:
- **4–5 parallax layers:** a sky gradient, a far silhouette (hills, skyline), a detailed mid layer, the playfield, and a **foreground layer** that passes in front of Polly (railings, plants, a doorframe).
- **The walkable ground is the most detailed thing on screen:** varied materials, cracks, grout, pebbles and rugs.
- **Few props, reused often:** a small set of decorations repeated, which reads as a theme instead of clutter.
- **Material ramps:** each material gets 4–6 shades, with cooler shadows and warmer highlights, plus one light direction per level and rim highlights on edges. Dithering is used only in sky and shadow gradients.
- **Built from 16×16 tiles:** detail comes from tile variety and hand placement, not from raising the resolution. The game stays at 320×180.
- **Animated tiles:** rain, water shimmer, steam, a flickering café sign, waves.
- **Contrast with the player:** backgrounds stay a step darker and less saturated, so white Polly with her dark outline always pops.

How to make it (Kevan to choose):
- **A (recommended): a Blender-to-pixel pipeline, then hand cleanup.** Model each level's places as simple 3D sets in Blender, render each parallax layer at 1× with flat or toon lighting, quantize to a fixed palette per level (about 32–48 colors, no blended edges), then hand-fix the pixels. This is the approach the game Dead Cells used to make dense pixel scenes. It suits real places (your living room, the Space Needle, the Sound), keeps lighting consistent, and uses Blender, which already works here. It's free, but it's the most build time.
- B: Hand-drawn tiles in code, like the concept page but with full material ramps and tile variety. Fully original and lightweight, but the detail ceiling is lower and it takes a lot of time per level.
- C: CC0 tilesets (e.g. OpenGameArt's City Pixel Tileset and Beach tileset), recolored to one palette. Fastest, but the styles won't match, they have no Seattle specifics, and the interior sets aren't clearly CC0.

**Decided 2026-11-14 after the pilot: hybrid (A + hand touches).** The pilot made the level 1 living room both ways.
- **Pipeline:** `blender/polly/living_room.py` models the room and renders 3 layers (outside, room + floor, foreground) at 640×180 with an orthographic camera tilted 10° and the playfield floor line on row 150. `blender/polly/pixelize.py` builds a shared 40-color k-means palette, makes the alpha hard, and adds silhouette outlines plus darkened pixels at strong edges.
- **Hand touches on top, drawn in code:** clean up the soft edges, add crisp highlights on edges, and animate the details (steam, lamp glow, rain, water shimmer).
- **From the pilot to fix in the build:** the sun patch on the floor blows out easily (keep the lights low), and the 640 px strips need seamless wrap or longer level strips.
- Each level's renders are generated at build time and committed as PNGs under `public/polly/`. The `.blend` files stay gitignored.

## Finale: the résumé, dropped on the sand
At the end of the beach, Polly finds her favorite "toy": **Zoë**, a pixel Aussie about twice Polly's size, waiting on the sand with the résumé she fetched in her own game. The two play tug-of-war with it for about 4 s (it plays out on its own). Then they both let go: the page flutters down, **sparkles mysteriously on the sand**, and the dogs run off along the beach. A speech bubble ("Dad’s résumé →") points at it and is the CTA. The résumé opens on a bubble click or automatically after the last beat (decided 2026-11-14 at the gate 3 review; this replaced Polly winning and both dogs running through a "Résumé" door).

## How visitors find her (decided)
**Both dogs peek from the footer on every page**, side by side: Zoë links to `/zoe`, Polly to `/polly`. On `/zoe` only Polly peeks; on `/polly` only Zoë. Polly's footer face is a flat pixel version of her sprite face, to match the game.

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
Decided 2026-11-14: photos, look, toys; **tone = escape artist** (every stage ends with Polly getting away, never groomed); entry = both dogs in the footer; stage 1 is **bath time**.
Assumed unless Kevan objects: Zoë as the final "toy" with the résumé tug-of-war.
