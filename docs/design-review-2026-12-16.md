# Design review: MIN / MAX harmony, 2026-12-16

Looked at home, Projects, Résumé and Blog at desktop (1280×800) and phone (375), in MAX,
MIN-light and MIN-dark. Not looked at: /polly, /zoe, /dev, 404. The MAX ball pit never filled
during the check because the browser pane was hidden (animation paused), so the MAX hero is
UNVERIFIED.

## What already works

The two modes share good bones: same layout, same Inter type scale, one accent (sage in dark,
fir in light), same button shapes and radii, same chapter structure, same diorama cards. MIN
reads as a calmer MAX, not a different site. Most notes below are small mismatches.

## Notes, ranked

1. **Mode toggle competes with the Résumé button.** The active segment is a solid fill (black in
   MIN, white in MAX) right next to the filled Résumé button: two loud chips side by side, and the
   toggle wins on contrast. The toggle labels are also the smallest type on the page.
   Fix: active segment gets a quiet treatment (surface fill + 1px ink border, or a 15% accent
   tint); keep the only solid fill for Résumé. Bump labels a size.

2. **MIN-light hero looks empty.** The wireframe rows (MIN's signature) are close to invisible on
   paper; in MIN-dark they read well. Fix: draw the lines in fir green at ~20–25% opacity in light,
   so the hero has the same presence as MAX without the noise.

3. **Active chapter colour differs.** The big Build / Film / Tinker labels: active is green in MIN,
   white in MAX. Fix: use the name colour (`--name`) for the active label in both, so the green
   name, active chapter and primary button form one thread in each mode.

4. **Hero-to-chapters seam differs.** MIN shows the chapters as a raised rounded sheet with a soft
   shadow; MAX changes colour at a hard edge (a visible purple band on phone). Pick one: the
   rounded sheet in both is the nicer of the two.

5. **Chapter colours on Projects aren't one system.** MAX tints the Build / Film / Tinker chips
   (navy, green, cork); MIN chips are plain grey, but the Build heading gets a navy dot. Fix: use the
   diorama colours as small dots on chips and headings in both modes; MAX can keep its gradient
   cards on top.

6. **Hero name shadow in MIN-light.** The soft shadow under the name lifts it off the dusk in MAX
   but looks smudgy on paper (clearest on phone). Drop it in MIN-light only.

7. **Diorama objects poke out of their cards.** In both modes some objects sit above the card's top
   edge (the hammer in Tinker, papers in Build), so the card frame looks cropped. Either clip to the
   card or add top headroom in the camera framing.

8. **Footer floats mid-page on short pages** (Blog, both modes): a large empty band under it. Fix:
   pin the footer to the bottom of the window when the page is short.

## My pick

Do 1–4 together as one small CSS pass ("harmony pass"): they're mostly colour tokens and one
toggle style, and they make the modes feel like one brand. 5–8 are separate small fixes.

## Decisions (2026-12-16)

- 1–4: done in KEV-534.
- 5: chapter colours dropped from the small chips (Projects jump links, résumé tags) and the MIN
  heading dot, in KEV-534. The chapter colours stay in the dioramas, the MAX home fades and the
  MAX Projects banners.
- 6: done in KEV-535 (paper halo kept, dark drop shadow removed).
- 7: done in KEV-535: the invisible walls now sit at the edge of what the camera shows, plus a
  soft ceiling, so knocked pieces stay inside the card.
- 8: no change. The live site already hides Blog (nav, footer, sitemap) until a post is published
  (KEV-426); the review saw it only because the dev server shows drafts. /blog/ is noindex.
