# Zoë fetch: decisions for Kevan (KEV-430)

## Kevan's picks (2026-11-14)
1. Way in: Zoë peeks over the footer; click her to open `/zoe`.
2. Throw: a tray of 5 site objects: medium format camera, GPU, VR headset, Pi board, bunny.
3. Payoff: on the 3rd fetch she brings the résumé and leaves it with the visitor; play continues if they want. "Hire my dad" → `/resume`.
4. Beats: play bow, zoomies. (No drop-short, no shake-off.)
5. Reduced motion: still Zoë; each throw cuts to the object in her mouth.

The options as first written follow.

A hidden page at `/zoe` (not in the nav or sitemap). You throw things, Zoë fetches them, and on fetch N she trots back with your résumé and a "Hire my dad" button. Pick one per question; **my pick is first**.

## 1. The way in
- **A. Zoë peeks over the top edge of the footer** (ears and eyes, a tail wag now and then); clicking her opens `/zoe`. Works on phones, and people who scroll to the bottom are the curious ones. *(recommended)*
- B. Click the dot by your name in the header. Hard to find, and that dot is part of the home link, so it needs a separate tap target.
- C. Type "zoe" anywhere. Fun on a laptop, impossible on a phone.
- Any choice also keeps `/zoe` as a direct link you can share.

## 2. The throw
- **A. A small tray of the site's own objects** (5 or 6 small ones: sticky note, marker, index card, phone, portafilter, bunny). Drag and flick; on a phone, flick with your thumb. Ties the egg to the site; she carries each one by its middle. *(recommended)*
- B. One toy (ball or frisbee). Simplest and most dog-like, but loses the site tie-in.
- Big objects (monitor, VR headset, drone) stay out: she'd look silly carrying them, and not in a good way.

## 3. The payoff
- **On the 3rd fetch.** Most people stop playing around 3; at 5 many never see it. *(recommended)* Options: 3, 4 or 5.
- **"Hire my dad" goes to `/resume`** (your existing page, which has the PDF). *(recommended)* Options: résumé page, contact (email), both buttons.
- After the payoff you can keep playing; she doesn't bring the résumé twice.

## 4. Personality beats (pick 2 or 3)
- **Play bow** while waiting for a throw. *(recommended)*
- **Drops it short** now and then, looking at you so you go get it. *(recommended)*
- **Zoomies** when she brings the résumé, a lap around before she sits. *(recommended)*
- Shake-off: reads best with fur, and her coat is smooth, so I'd skip it.

## 5. Reduced motion (people who turned on "reduce motion")
- **A. A still Zoë.** Each throw is a short cut: the object appears in her mouth, no running. The 3rd brings the résumé and button. *(recommended: "reduce motion" means no big movement, and a walk across the screen is big movement)*
- B. A calm walk: same game, slow, no zoomies.
- In MIN mode the page shows a flat picture of Zoë with the button, no 3D.

## What changes scope
- **Physics:** thrown objects use the Rapier physics the pile already uses. Zoë herself is animated, not physical, which keeps her stable.
- **Phone flick:** the page takes over touch (no scrolling while you play), so it needs a clear "back to site" link.
- **Performance:** her 47 parts get merged into a few meshes per joint so phones keep up.
- **Size:** the page loads its 3D code only when opened, so the rest of the site stays as fast as it is.
- Your look decisions for Zoë stay as they are.

## Round 2 (KEV-441, 2026-11-16)
- **Run:** paws are planted (each stance sweeps back exactly as far as she travels; two-joint IK bends the leg). Three gaits by speed: trot (walking home, going out), canter (bringing things back), rotary gallop (chasing, zoomies) with the spine coiling. Measured paw slip on the ground: about 1.0× her speed before, 0.01–0.06× after.
- **Grass:** 70 muted green tufts, fixed scatter, none on the tray strip.
- **Nap:** after 60 s with no input she lies down where she is, facing you (Kevan's call), in the couch-still loaf pose with closed eyes, floating z's. Picking something up, a pat or a throw wakes her: front stretch, back legs, then play (a throw waits for the stretch). Reduced motion: no nap, she stays standing (Kevan's call). Dev: `?nap=5`.
- **VR headset:** after the résumé is down, fetch the headset she shoved aside and she flicks it onto her face, does a zoomies lap and keeps playing in it for the rest of the visit. Fit chosen by Kevan in `/dev/zoe?view=rig&hs` (`HEADSET` in `zoe-rig.ts`).

## Round 3 (KEV-562, 2026-12-23)
- **The realistic Zoë is in the game**, in the light and shadows she was approved in; half the coat on phones. The toy dog stays only on dev pages.
- **Loading:** Zoë first, then the objects, then the physics (Rapier, `fetch-physics.ts`), which a throw waits for if it has to. Kevan looked at replacing Rapier and kept it: once it loads in the background, a smaller engine saves little.
- **Any screen:** throws take the same time at 30, 60, or 120 Hz (they ran at double speed at 120). If drawing can't keep up, the picture gets less sharp, and only while that helps (`pace.ts`).
- **Between actions** she eases in and out: head turns, taking hold, reaching down, pats, stretches, and turns on the ground. `zoe-nap.test.mjs` fails if a joint jumps.
- **Nap:** her left haunch, ribs, and tail lie on the ground.
- **Objects:** still camera, graphics card, headset, drone, cinema camera. Still to do: a realistic graphics card (the old toy one stands in), and she should drag the cinema camera back, not carry it.

## Round 4 (KEV-562, 2026-12-23, from Kevan's notes)
- **The place** is a sunny subalpine meadow under Mount Rainier (dusk on the dark theme), put together from two real photographs by `scripts/compose-clearing.mjs`: Rainier from lower Van Trump Park (National Park Service, public domain, Wikimedia Commons) and the grass of `meadow_2` (Poly Haven, CC0). Scenery drawn by code looked like a toy next to her, and a Blender render of scanned plants looked muddy; Kevan turned both down. The camera never moves, so the photographs hang on the inside of a ball around it. If the camera in `fetch.ts` moves, check the picture's edges and compose it again.
- **Putting down:** she stands so her mouth is over the spot, squares up, and lowers it only until it touches. Nothing goes under the ground.
- **Headset push:** head low beside it, a long push with her muzzle, and it slides off to one side.
- **Cinema camera:** true size, so she drags it back by the handle on top, walking backwards, and swings it round into place. If her hands are full when the résumé is due, it comes with the next fetch.
- **Petting:** she leans and rubs into the side the hand is on, ears back, eyes half shut, tail slow.
- **Résumé:** the real first page (`scripts/make-resume-sheet.mjs`, run again when the PDF changes). It droops from her mouth and is readable when she holds it up.
- **Bubble:** goes below her paws when there's no room above her head.
- **Headset on her:** fit chosen by Kevan with the sliders at `/dev/zoe-headset` (`WORN`). Its front screen shows her own eyes like the real one: a soft band with black round it, with depth, so they sit where her eyes really are, blinking when she does, in a blue, pink, and red glow (`eyesight.ts`).
- **Light:** everything (her, the toys, the résumé) is lit from the same meadow photograph, with one cheat: the sun is 26 degrees further round to the side than in the photograph, where it stood almost behind you and hid every toy's shadow behind the toy. The shadow area always covers her and all the toys (`fitShadows` in `fetch.ts`). Dusk uses its own light picture (made brighter on 2026-12-24: Kevan found it too dark; `DUSK` in `compose-clearing.mjs`). No other lamps.
- **Tall grass:** rows of blades stand in front of her when she runs into it, coloured from the backdrop itself, so she goes into the grass and not over it. They are drawn only near her and the toys.
- **Graphics card:** NVIDIA's H200 NVL, the PCIe card (267 × 111 mm, two slots, no fans), lying on its back with the ribbed edge to the front. No logos. It replaces the RTX PRO 6000 plan.
- **Smoothness:** elbows, knees, and wrists look a little ahead and are held to a top speed, so they don't snap open mid-stride (`keepUp` in `zoe-rig.ts`, guarded by `zoe-nap.test.mjs`). An overstretched paw takes a small step. She brakes into a stop. Toys turn gently to their resting angle.
- **Speed:** the picture is drawn at 4.8 million pixels at most, which holds 60 frames a second in a 1900 × 1000 window on Kevan's Mac.
- **Toys on phones:** lighter copies (`scripts/slim-toys.sh`, run again after rebuilding one of the five models), and on every screen a toy's plain parts are drawn together (`joined` in `models.ts`).
- **Her coat on phones:** the light on her hair is worked out at each point of a hair, not at every pixel (`lightAtPoints` in `zoe-model.ts`), and a third of her tufts cast her shadow. Before, a frame took Kevan's iPhone about 19 ms, so its graphics chip never rested and after 15 seconds the phone slowed itself to 20 frames a second. Now it holds about 54 for the 45 seconds measured. Short tests miss this: run at least 40 seconds on a real phone.
- **Bubble and title:** the title sits at the left on wide screens, and the bubble moves sideways to clear it.
- **Loading, mostly for Safari:** Safari stops the whole page while it builds a shader that is needed right away. So shaders are always built in the background first (`shadersBuilt`), nothing is drawn before its own are ready, and the meadow shows by itself until Zoë is. The toys are loaded `small`: no surface grain (too fine to see there) and parts joined by material. Sharpness isn't judged until everything is loaded. Measure in Safari's engine, not only Chrome.

## Round 4 (KEV-571, 2026-12-24)
- **Physics:** Kevan changed his mind about Rapier: the throws now run on our own small engine, [tossbox](https://github.com/Lumnoco/tossbox). It is about 4 KB instead of about 1.17 MB, so it comes with the game and a throw never waits for it. Things still don't hit each other. The old home page pile, the only other user of Rapier, is gone.
- **Throws, the second pass (KEV-572):** things wobble and flip in the air like real ones, and land on their own outline instead of a box. A throw goes the same way on any screen.
- **She reads the throw:** she runs for the first moment she can be there to take it, out of the air or once it has nearly stopped, bounces included.
