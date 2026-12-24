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
