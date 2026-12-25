# Style guide

How kevanbarsky.com looks, and why. Chosen by Kevan in December 2026 (KEV-554). The values live in
`src/styles/global.css`; change them there and here together.

## The idea

A gray card, one heavy typeface, and real gear. Photographers use a gray card to judge everything
else against, so the page stays neutral and the objects and words do the talking.

## Color

| Name | Light | Dark | Use |
| --- | --- | --- | --- |
| Page | `#c4c5c3` | `#3a3b3a` | The background, everywhere |
| Bar | `#ffffff` | `#0c0c0c` | The bar at the top, nothing else |
| Panel | `#dedfdd` | `#4a4b4a` | Menus and thumbnails only |
| Ink | `#121212` | `#f4f4f2` | Titles, text, rules, outlines |
| Ink, softer | `#2f302f` | `#dcdddb` | Long paragraphs |
| Ink, small print | `#434443` | `#c6c7c5` | The privacy line |
| Red | `#b3211a` | `#b3211a` | The main button, and every hover |
| Red, pressed | `#8c150f` | `#8c150f` | Hovering the main button |

- Red is the only accent. It means "press this" or "you're pointing at this", nothing else.
- Never set small text in red. It is too weak on either gray.
- Color inside the 3D scenes and the dogs' games is theirs. It doesn't spread to the page.

## Type

- **Titles:** Special Gothic Expanded. One weight, tight spacing, sentence case.
- **Everything else:** Atkinson Hyperlegible Next, including buttons, menus, and dates. Its zeros
  have a slash; we like that.
- Two families, no third.
- Body text is 18px. Nothing goes below 16px except the footer's one line of small print.
- Lines of text stop at about 40em wide.
- One loud title per page. The home page's is huge; the rest are normal size.
- Projects is the exception: Build, Film, and Tinker are giant outlined letters. See below.

## The bar at the top

- Solid white on the light gray, solid black on the dark gray, so it never blends into the page (KEV-575).
- It stays in view as you scroll, except in very short windows, like a phone held sideways.
- Just taller than the Resume button, with 6px above and below it: 60px, 56px on phones (Kevan). The name is 28px (up to 20px on phones) and the links are 20px.
- Resume is always the solid red button at the right. On phones it sits beside the menu, so it isn't in the menu.

## The home page

- Exactly one screen: header, hero, footer. Only very short windows scroll.
- The name is the title, on two lines, at 15% of the window's width (18% on phones). On short
  windows it shrinks so the buttons stay in view.
- Behind it, live 3D objects drawn as lines, in 45° rows that slide in alternating directions.
- The objects have no motion of their own. The cursor bends the grid like a planet bends space:
  objects near it lean in and ease back. They never change color.
- The objects are scenery, not links (Kevan, 2026-12-24). The page has two paths: Resume first, in red, then Projects. Resume is red in the bar too, on purpose (Kevan, KEV-575).
- No labels on the objects. Every object is gear Kevan has really used or built,
  except the mini rack, which is imaginary (his OK, 2026-12-24), so no text may say he owns it.
- The objects are the Projects models, trimmed to what lines need (KEV-566). The list and angles
  are in `src/scenes/line-objects.ts`; after changing it, run `node scripts/make-line-objects.mjs`.
- Settings are at the top of `src/scenes/hero-grid.ts`.

## The Projects rows

- Three rows: Build, Film, and Tinker. The names are giant outlined letters: a 2px ink line (1.5px
  on phones), filled with the page gray.
- All three names are the same height, and so are the rows. Tinker, the longest, fills its row.
- The tallest piece in Build and Film stands at the right, where the word has ended. Low pieces stand
  in front of the letters. Tinker has no free end, so its gear is smaller and each piece is placed by
  letter: the espresso machine under the T's crossbar, the rack at the k, the low pieces at the rest.
- The name stands alone, with no subtitle.
- Real gear stands side by side in front of it (only Tinker's mini rack is imaginary, so no text may say Kevan owns it), on the row's bottom line. No mat, desk, or board.
- The gap between the letters and the bottom line is the same in all three rows. The gear covers the
  lower part of the letters, up to about half, so the word stays readable.
- Six pieces to a row (five in Tinker), three on phones. Every piece in a row is at its true size next to
  the others.
- A piece at the end of a row points into the row, never off the page.
- Pieces drop in once, left to right. No hover bounce, and no dragging.
- Point at a piece and it does one small thing it really does (the slate counts, the drone hovers) and
  turns a little on the spot. It never tips. When you leave, it goes back exactly to rest;
  the slate claps shut and keeps the time it froze on. The laser scanner's base stays still, as on a
  tripod, and only its housing turns.
- Phones and tablets have no pointer, so the pieces take turns. The next one starts while the
  last is still easing back, so the row never sits idle for long.
- The whole row is the link. An outlined arrow at its top right, pointing up and to the right, says so.
  It is the title font's own arrow. On hover only the outlines, letters and arrow, turn red (`#b3211a`, light and dark).
- Build's and Film's own pages repeat their row's three phone pieces, small, beside the intro. They fade
  in instead of dropping, and move the same way.
- On Tinker's own page each project has its piece of gear standing on a line right over the title: the
  sewing machine, the espresso machine, the handlebars, the speaker, and a cardboard box, all at one scale. Wide space, not
  a line, separates one project from the next.
- The cardboard box is tossbox's (KEV-573). Zoë hides under it, a nod to the boxes in stealth games. She is the real model from her game (Kevan), never a stand-in. It
  looks like a plain box until you point at it. It isn't gear, so it stands only on Tinker's own page, never in the
  row. Its printing is ours: no names, logos, or artwork from any game.
- The pieces and their angles are at the top of `src/scenes/lineup.ts`.

## Buttons and links

- Main button: solid red, white text. One per group.
- Second button: ink outline. It fills red on hover.
- 48px tall, 5px corners, 2px border.
- Links: a 2px underline on hover, in red. The words stay in ink, because red words nearly
  disappear on the dark gray. In the bar, an ink underline marks the page you're on;
  the Resume button gets a white line inside its edge instead (Kevan).
- Buttons say what happens ("Download PDF"), with no arrows. Links that open a new tab get a small
  drawn arrow automatically.

## Layout

- Rules, not boxes. A 1.5px ink line separates things; space does the rest.
- One exception: "Let's talk" at the end of a page is a band across the whole window with ink and page
  gray swapped, so it doesn't read as one more section.
- No small label above a heading. Case studies carry their number in front of the title, as an outlined digit.
- Label on the left, content on the right (resume, case studies, film). One column on phones.
- Corners are 5px everywhere.
- Everything lines up on the same left edge.

## Motion

- Things move only on the home grid, in the 3D scenes, and in the dogs' games.
- Whatever moves eases in and out. Nothing snaps, except the slate's sticks clapping shut,
  the terminal's letters and cursor, the numbers on the bike computer and the espresso machine's tablet,
  the mini rack's flickering lights, and the steps of its pixel dogs.
- People who ask their device for less motion get still pictures.

## Leave these out

They are what makes a site look generated:

- Small all-caps labels with wide spacing
- Cards with a colored stripe on one edge
- Pill shapes, chips, and numbers in circles
- Floating, blurred header bars
- Soft drop shadows, and cards that lift on hover
- Gradients as decoration
- Big-number stat callouts
- Tape, paper, or other fake materials

## How this is enforced

`scripts/check-style.mjs` runs before every `npm run build` and stops the build if a page breaks
the guide. It checks colors, contrast, fonts, text size, corners, shadows, gradients, all-caps,
edge stripes, and red text. It also checks that the color table above matches `global.css`.

If a rule has to be broken, say why on the same line: `/* style-ok: reason */`.

It can't judge layout, motion, or taste. Those still need a look:

- Light and dark, at 1280×800 and 390×844. Nothing scrolls sideways.
- If it touches the resume, the printed version is still two pages with the same words
  (`npm run build && npm run pdf`).
- If it touches the home page, remake the link preview (`npm run build && npm run card`).
