# Site review, 2026-11-13

Senior UI/web review of kevanbarsky.com at `main` 3c91be9, run on the local dev server
(desktop 1280×800 and phone 375×812, MAX and MIN modes), plus a production build and `astro check`.

**What I checked:** every page in the browser, console errors, built bundle sizes, page metadata
and accessibility markup, and the home page, header, global CSS and pile scene source.
**What I didn't check:** a real phone, Safari, Android/Chrome, a 320 px screen, Lighthouse scores,
or screen reader output.

Baseline: `astro build` passes. `astro check` reports `0 errors, 0 warnings, 2 hints` (unused
`bar` in bike-parts.ts, unused `ColliderDef` in pile.ts).

Priority: **P1** fix before launch · **P2** should fix · **P3** polish.

---

## Correctness

1. **FIXED (KEV-425) · The hero ball pit crashed when the page started before its window had a
   size.** A new or background tab, prerendering, or an embedded browser reports a 0×0 window at
   first. The runtime passed 0/0 to the pile, its walls were built at NaN width, and `fillStep`
   threw `RangeError: Invalid array length`. The page then switched to text-only for good while
   the pile kept running hidden. A 0-wide window also matched the phone media query, so desktops
   got phone scale.
   - Fix: the runtime waits for a real size (plus a ResizeObserver on the canvas), only trusts
     the width for phone detection once it's non-zero, and the pile doesn't drop objects before
     its walls exist.
   - Verified: in a fresh tab (the exact repro) it went from crashing to 92 objects and no errors.
     Earlier "crashes" after normal reloads were the browser pane's console keeping old errors
     across page loads; a fresh tab gives a clean console.
   - Not verified: a real phone. The pane's phone emulation stalls the pile at 1 object with or
     without the fix (it doesn't deliver animation frames), so it can't test this.
2. **FIXED (KEV-426) · `theme-color` is light (`#eceef1`) on a dark site.** iOS Safari and Android Chrome
   tint their toolbar with it, so you get a pale grey bar over a near-black page.
   [Base.astro:27](../src/layouts/Base.astro). Use `#0e0e11`, or two tags with
   `media="(prefers-color-scheme…)"` to cover MIN-light.
   **Done (KEV-426):** static `#0e0e11`; the pre-paint script switches it to MIN's background
   (`#f6f5f1` light, `#141417` dark) and follows mode and OS changes. A `media` tag alone
   couldn't, since MAX is dark on every OS.
3. **P3 · README says GitHub Pages; the plan is now Cloudflare.** Fix the deploy section when
   hosting is decided.

## Performance

4. **FIXED (KEV-427) · The home page loads about 1.9 MB of gzipped JavaScript for 3D.** The `pile` chunk is
   4.3 MB raw / **1.66 MB gzipped**, mostly because `@dimforge/rapier3d-compat` inlines its
   physics WASM as base64. three.js adds 144 KB and runtime 62 KB (gzipped). Text renders first,
   so the page is readable early. Still, on cellular it's a lot of data and CPU for a hero.
   - Options: the non-compat `@dimforge/rapier3d` loads the `.wasm` as a separate file (about
     30% smaller, compressed better, cached separately). Or pre-bake the settled pile so the
     hero doesn't need physics until someone taps it. Or skip physics on phones.
   **Done (KEV-427):** switched to non-compat `@dimforge/rapier3d` 0.21.0 via `vite-plugin-wasm`;
   the engine is now a separate `.wasm` file (3.0 MB raw, 1.14 MB gz, 0.83 MB brotli), fetched
   once and cached across deploys. JS the home page fetches: **1,837 → 1,368 KB gzipped**
   (1,357 → 1,020 KB brotli), production build. The WASM is now most of what's left; going
   further needs a product call (pre-baked pile, or no physics on phones).
5. **P2 · Four WebGL contexts on one page** (the hero plus three diorama canvases), each with its
   own physics. iOS Safari limits contexts and memory, and older iPhones are where this usually
   breaks first. The dioramas already pause when inactive, which helps. Consider one shared
   renderer, or creating each diorama only when its chapter first becomes active.
6. **FIXED (KEV-427) · GSAP and Lenis still ship in the runtime chunk** but are only used by the old
   scroll-camera scenes (bike/kit). The pile is a `fixed` scene. Lazy-load them, or remove
   the old scenes (see #22).
   **Done (KEV-427):** `runtime.ts` imports them only on the scroll-camera path; the home page no
   longer fetches them (49 KB gz saved, counted above). That path is type-checked but wasn't run,
   since no live page uses bike/kit.

## Usability and UX

7. **FIXED (KEV-426) · Hide "Blog" until there's a post.** In production it leads to "No posts yet". An empty
   blog in the main nav makes the site look abandoned. The draft template stays in dev.
   **Done (KEV-426):** `getNav()` in `src/data/posts.ts` drops Blog from header, phone menu and
   footer until a non-draft post exists; `/blog/` still builds. Dev counts drafts.
8. **P2 · MIN / MAX isn't self-explanatory.** Visitors won't know it's a "3D on/off" or
   "calm/playful" switch. On a phone it also takes the header's best spot. Ideas: rename it
   ("Simple / 3D"), use an icon with a tooltip, or move it to the footer. Also, MIN follows the
   OS light/dark setting while MAX is always dark, so on a dark-mode Mac MIN still looks dark and
   the change seems small.
9. **P2 · The pinned chapter section is long.** About 3.5 screens of scrolling for 3 chapters
   (`--steps × 85svh + 100svh`). On a phone it can feel like scrolling isn't doing anything.
   Shorten it to about 60svh per step, and add a small progress cue (1/3 · 2/3 · 3/3, or dots).
10. **P2 · Recruiter path: no resume PDF and no LinkedIn.** Hiring managers usually want a PDF to
    forward, and a LinkedIn link to check. Print styles already exist, so a "Download PDF"
    (generated at build time, or print-to-PDF) is cheap. Adding LinkedIn to `contactLinks` is
    your call.
    **Done (KEV-429), PDF:** `/resume/` has a "Download PDF" button for
    `public/Kevan-Barsky-Resume.pdf`, made from the page's print styles by headless Chrome
    (`npm run build && npm run pdf`, then commit the PDF). Committed rather than built in CI, so
    Cloudflare needs no browser; regenerate it whenever the resume changes. **LinkedIn: added** (footer, phone menu, resume and PDF).
11. **P2 · Contact is only a `mailto:` link.** On a desktop with no mail app set up, clicking
    does nothing visible. Add a "copy address" fallback (click copies it and shows "Copied"), or
    show the address in the menu as the footer does.
    **Done (KEV-429):** `CopyEmail.astro` adds a Copy button beside every mailto link (header icon,
    phone menu, resume, footer): copies, shows "Copied", announced via `aria-live`.
12. **P2 · The Projects page is a wall of text.** 11 long paragraphs with no images (on purpose,
    until image rights are confirmed). Ways to make it skimmable without images: one bold
    outcome line per card ("Used by BD in most first calls", "~40 Playwright tests"), small tag
    chips (Prototype · 3D · Automation), and reuse each chapter's diorama or a still of it as the
    band art.
13. **P3 · The hero eyebrow wraps to two lines at 1280 px**, leaving "SHENANIGANS" on its own
    line. Add `text-wrap: balance`, or shorten it.
    **Done (951a7ff, confirmed KEV-432):** `white-space: nowrap` above 760 px; one line at 1280.
14. **P3 · The intro gives no hint you can tap the pit.** It's the most fun thing on the page and
    nothing invites it. A small "tap the pile" hint that fades after the first interaction would
    help.

## Accessibility

15. **FIXED (KEV-428) · P2 · Hidden chapter panels are unreachable without scrolling.** Inactive panels are
    `visibility: hidden`, so screen readers and keyboard users only get the active chapter's
    text and CTA. Clicking a chapter word scrolls the page there, which works but is awkward.
    Leave all three captions in the accessibility tree (hide them visually only), or make the
    words a proper tab list (`role="tablist"`, arrow keys).
16. **FIXED (KEV-428) · P2 · `aria-current="false"` on the chapter buttons.** Remove the attribute instead of
    setting it to "false". For tab-like buttons, `aria-pressed` or `aria-selected` fits better.
17. **FIXED (KEV-428) · P2 · The diorama canvases have `aria-label` but no role.** A label on a plain `<canvas>` is
    often ignored. Add `role="img"`. The hero canvases are correctly `aria-hidden`.
18. **FIXED (KEV-428) · P3 · Visual order and reading order differ in the hero.** The eyebrow comes first in the
    HTML but CSS `order: -1` shows the name first. Screen readers read the eyebrow before the
    `h1`. Put the HTML in the visual order and remove the `order` rule.
19. **FIXED (KEV-428) · P3 · The home page has only an `h1`; the chapters have no headings.** The three chapter
    names are buttons. Add a visually hidden `h2` for each chapter's caption so headings
    navigation works.

## SEO and sharing

20. **FIXED (KEV-426) · No `og:image` or Twitter card.** Links shared in iMessage, Slack or LinkedIn will show
    a bare text preview. Add a 1200×630 still of the pile with your name. It's a one-time render
    from the scene. Add `twitter:card=summary_large_image` too.
    **Done (KEV-426):** `public/og.jpg` (1200×630, under 200 KB, headless-Chrome capture of the MAX
    hero, header and buttons hidden, eyebrow and tagline enlarged to read when shrunk) plus og:image, og:url, twitter card tags with absolute URLs.
21. **P2 · No sitemap or robots.txt.** `@astrojs/sitemap` is one line of config. Optionally add
    JSON-LD `Person` markup (name, job title, `sameAs` links).
    **Done (KEV-432):** `@astrojs/sitemap` 3.7.5 + `public/robots.txt`. The sitemap leaves out /zoe,
    /polly, /dev and 404, and leaves out /blog until a post isn't a draft (same rule as the nav).
    JSON-LD not added.

## Code health

22. **P3 · Old hero code is still around.** `index.astro` keeps CSS for the bike scene
    (`.scroll-hint`, `.spinning`, phone chapter cards), and `bike.ts`, `kit.ts` and
    `bike-parts.ts` (1,000+ lines) still build. `?scene=bike` keeps them reachable. If the bike
    hero is retired, delete them; git history keeps them.
23. **P3 · Colors are hard-coded outside the tokens** in index.astro (`#0e0e11`, `#1c1a2b`,
    `rgb(14 14 17 / …)`, `#eee`, `#d4d3de`). Move them into `--dusk-*` variables in
    global.css so MIN and MAX stay in sync.
24. **P3 · Print uses a blue accent** (`#2a4bff`) when the brand is sage/spruce. Use
    `--accent: #3f7c5c`.
    **Done (KEV-432):** print accent is `#3f7c5c`. The résumé PDF renders the same, so it wasn't regenerated.
25. **FIXED (KEV-427) · `chunkSizeWarningLimit: 900` no longer stops the warning** (the chunk is 4.3 MB).
    Fix #4, or set the limit to match reality so real regressions still show.
    **Done (KEV-427):** largest chunk is now three.js at 344 KB; limit set to 700 so the build is
    quiet but a real regression still warns.
26. **P3 · Fix the two `astro check` hints** (unused `bar` and `ColliderDef`).
    **Done (KEV-432):** both removed, and Zoë's deprecated `THREE.Clock` swapped for `THREE.Timer`.
    One hint stays on purpose: CopyEmail's `execCommand` fallback is needed on plain-http pages (LAN phone test).

## What's working well

- The plain HTML text renders first, with a real no-WebGL fallback (`?3d=off`) and Data Saver
  detection.
- Reduced motion is handled with care: settled pile, no smooth scroll, transitions off.
- A skip link, visible focus rings, `aria-current` on nav links, and Escape and outside-click
  close the phone menu.
- MIN/MAX is applied before first paint, so the page never flashes the wrong mode.
- No horizontal scroll at 375 px. The phone header fits at 375.
- Content rules (no phone number, no employer assets, dev-only tools excluded from the build)
  are written down and followed.
- The visual identity is distinctive: toon-shaded 3D objects, the pinned chapters with blurred
  backdrops, and the outline mode. It feels like you, not a template.

## Suggested order

1. #20 og:image, #7 hide Blog, #2 theme-color: all small, all visible
2. #4 bundle size (biggest real-world cost)
3. #10/#11 recruiter path (PDF, LinkedIn, copy email)
4. #15–#17 accessibility of the pinned chapters
5. The rest as polish
