# Site review, 2026-11-14 (KEV-434)

The second pass after [site-review-2026-11-13.md](site-review-2026-11-13.md), run at `main` fb62176.
It covers three things: copy cohesion, the 404 page, and gaps the first review missed. The open items
from the first review (3, 5, 8, 9, 12, 14, 22, 23) still stand, and are only referenced here.

**What I checked:** every visitor-facing string in the source (pages, components, data files, meta
tags, canvas labels, button labels); a production build (`astro check` 0 errors, build completes); every
internal `href`/`src` in `dist` (all resolve); colour contrast of the theme tokens; and the 404 page
in headless Chrome, via `astro preview` on port 4415 (which serves `404.html` with a real 404 status), in MAX
and MIN, light and dark, at 375 px and 1280 px.
**What I didn't check:** a real phone, Safari, keyboard order with a real keyboard, screen
readers, or how Cloudflare actually serves the site (nothing is deployed yet).

Who decides: **Kevan** = a wording or product call; **mech** = a mechanical fix with no taste
involved (merged once verified); **held** = in a file another session owns tonight (`Header.astro`,
`CopyEmail.astro`, `global.css`, the nav labels in `site.ts`) or in the Polly game's files.

---

## 1. Copy

The voice is consistent almost everywhere: first person, plain, specific, sentence case, `·` as the
separator, curly quotes, and en dashes in date ranges. Most of what's below is small. The real
issues are rows 1–4 (positioning and person) and 7–9 (claims that differ between pages).

| # | Page / file | Current | Proposed | Why | Call |
|---|---|---|---|---|---|
| 1 | Home `<title>` (`site.ts` `title`) | Kevan Barsky · Product manager: imaging, 3D, and content delivery | Kevan Barsky · Product manager for 3D, imaging, and developer tools | "Content delivery" is vague, and it's not what the résumé says. The résumé lede is the strongest line on the site, so the tab title and search result should match it. | Kevan |
| 2 | Default meta description (`site.ts`) | Product manager with a background in imaging, 3D, and content delivery. Named inventor on 17 US patents in 3D capture, imaging, and 3D interfaces. | Product manager for 3D, imaging, and developer tools. Named inventor on 17 granted US patents in 3D capture, imaging, and 3D interfaces. | Same positioning as row 1; "granted" matches the home caption and résumé. | Kevan |
| 3 | Home, chapter 1 caption | Nearly 4 years as a PM on a 3D streaming platform for developers at Miris, after starting as the first member of its imaging team. Named inventor on 17 granted US patents… | I spent nearly 4 years as a PM on a 3D streaming platform for developers at Miris, after starting as the first member of its imaging team. I’m a named inventor on 17 granted US patents in 3D capture, imaging, and 3D interfaces. | The other two captions are in first person ("I started my career…", "I use technology…"). This one reads like a résumé fragment. | Kevan |
| 4 | /projects meta description | Projects by Kevan Barsky: product work at Miris, film production, and tools built on his own time. | Things I’ve built: product work at Miris, film production, and tools I build on my own time. | It's the only third-person line on the site; the page itself says "I". | Kevan |
| 5 | /projects, Miris band | Nearly 4 years as a PM on a 3D streaming platform for developers, after starting… | I spent nearly 4 years as a PM on a 3D streaming platform for developers, after starting… | Same as row 3. | Kevan |
| 6 | Home, chapter CTAs | Work at Miris · Film work · All projects | Miris work · Film work · Personal projects | "Work at Miris" reads like a job ad ("come work at Miris"). "All projects" jumps to the *personal* section, not all of them. | Kevan |
| 7 | /projects miris.com/vs card vs /resume | Card: "BD used it often to start conversations." Résumé: "used on most early BD calls." | Pick one claim and use it in both. If "most early BD calls" is right, the card becomes "BD used it on most early calls." | A hiring manager reading both sees two different strengths of the same claim. | Kevan |
| 8 | Home, film caption vs /resume | Home: "building plasma lights for cinema at Hive". Résumé: "Project Manager… supervised the development and launch of a 1000W plasma light". | Home: "bringing a plasma light for cinema to launch at Hive". | "Building" suggests engineering; the résumé says you ran the project. | Kevan |
| 9 | /resume, Earlier experience | KPBS isn't listed | Add "Production and Engineering, KPBS (2008–2013)…" if it belongs on the résumé. | Home and /projects both lead the film chapter with KPBS, but the résumé leaves it out. The résumé text has to come from the profile files, so this is a question, not an edit. | Kevan |
| 10 | Nav, buttons, page titles vs the dogs | "Resume" (nav, hero button, /resume title, eyebrow, PDF button, 404) and "résumé" (Zoë, Polly, CouchCard) | Pick one spelling. My pick: **Résumé** everywhere visible, while URLs and the PDF filename stay `resume`. | Both spellings sit on the same page in /zoe and /polly. | Kevan, **held** (the nav label is the nav session's) |
| 11 | /zoe hidden bubble, /zoe and /polly meta | It's my dad's résumé · Kevan's Australian Shepherd · Polly's Escape… Kevan's terrier | It’s my dad’s résumé · Kevan’s · Polly’s | The rest of the site uses curly apostrophes. | mech (/zoe done; /polly **held** for the Polly session) |
| 12 | /resume | company's · Harper's Bazaar (straight) · Justia link opens in the same tab | company’s · Harper’s Bazaar · Justia opens in a new tab with ↗ like the miris.com/vs link | Same consistency fix. Any résumé change means regenerating the PDF, so it's batched with rows 9 and 13. | Kevan, batched |
| 13 | Hiring signal (new). **Done (KEV-434):** "Open to product, solutions architect and prototyping roles, remote or in Seattle." under the home lede and the résumé contact line, and in the PDF. | Nothing says you're looking | One line under the home lede and the résumé contact line, for example "Open to product manager roles." Add location or remote only if you want to say it. | A hiring manager's first question is "is he available?", and the site never answers it. The résumé's "Oct 2026" end date only hints at it. | Kevan |
| 14 | 404 | Nothing here / That page doesn’t exist. Try the home page or the resume. | See section 2 | | Kevan |

**Checked and fine:** "17 US patents" and "17 granted US patents" are both accurate (I'd only make
the meta match, row 2). "~40" (engineers) and "about 40" (Playwright tests) are different numbers and
both consistent. Dates match between /projects and /resume. Min/Max: the toggle shows MIN/MAX (CSS
uppercase) and the cards say "Max mode", which is fine in a sentence. Sentence case, `·` and spaced
en dashes in month ranges (`Jan 2023 – Oct 2026`) versus closed ones in year ranges (`2018–2019`)
follow normal style. The canvas labels are descriptive and in the same voice.

## 2. 404

**Now:** the page works in every mode and theme (8 screenshots), but it's bare. There's one sentence,
links to Home and Resume (no Projects), and on a phone the footer sits mid-screen with half the
screen empty below it. It also has a `canonical` and `og:url` of `https://kevanbarsky.com/404/`, and
search engines aren't told to ignore it.

**Proposal** (built on the branch for you to accept or reject):
- The dogs looked for the page and didn't find it. Big `ZoeFace` and `PollyFace` (the SVGs the
  footer already uses, so no 3D or WebGL; see open item 5), with Zoë's head tilting now and then,
  turned off under reduced motion.
- Copy: eyebrow **404**, heading **Zoë couldn’t find that page**, line **She checked the yard
  twice and Polly checked under the couch. Try one of these instead:**
- Three buttons, taken from the nav so Blog stays hidden until there's a post: **Home**,
  **Projects**, **Resume** (primary).
- The footer's peeking dogs are hidden on this page, since they're already in the middle of it.
- The page fills the screen height, so the footer sits at the bottom on a phone.
- `noindex`, with no canonical and no `og:url` (merged separately as a mechanical fix).

**How Cloudflare Pages serves it:** Astro builds `dist/404.html`. Cloudflare's docs say Pages
serves the nearest `404.html` for any path that doesn't match a file. Without one, it treats the
site as a single-page app and serves the home page for every bad URL, so keeping `404.html` at the
root matters. Directory pages are canonical with a trailing slash (`/resume/`), which matches the
sitemap. **UNVERIFIED:** the status code Cloudflare returns, and the `/resume` → `/resume/`
redirect. Check both with `curl -I` after the first deploy. Note that with Cloudflare Access in front
of the whole site, a visitor who isn't signed in sees the Access login page, not the 404 (finding P1-A).

## 3. New findings

| ID | Pri | Finding | Fix | Call |
|---|---|---|---|---|
| A | **P1** | **Decided (2026-11-15): Kevan removes Access before launch.** **Cloudflare Access will hide the site from everyone you send it to.** Link previews (iMessage, Slack, LinkedIn) can't fetch `og.jpg` or the title, search engines can't crawl, and a hiring manager clicking your link gets a Cloudflare login. | Keep Access only while it's a preview; remove it (or make it a bypass policy for everyone) at launch. If you want it partly private, use Access only on `/dev/` and the dog pages, not the whole site. | Kevan |
| B | **P1** | **Done (KEV-434):** line one, see copy row 13. No sign that you're open to roles (copy row 13). | One line on home and /resume. | Kevan |
| C | P2 | The 404 page and the empty /blog page point search engines at themselves (`canonical`, `og:url`) and aren't `noindex`. /blog is out of the sitemap but still crawlable, so it could show up as "No posts yet." | A `noindex` option on `Base`: adds `robots: noindex` and drops `canonical`/`og:url`. Used on 404, and on /blog while it's empty. | mech |
| D | P2 | **The favicon is the old blue** (`#2a4bff`, the colour #24 retired from print), not the green mark in the header. There's no `apple-touch-icon`, so an iPhone bookmark or home-screen icon is a screenshot or a letter. | Favicon uses the header mark's exact gradient (`--accent-hi` → `--accent` → `--accent-lo`, MAX values). 180 px `apple-touch-icon.png`: the same dot on the MAX background. I left out a web manifest on purpose: nobody installs a portfolio as an app, and Android falls back to the icon. | mech |
| D2 | P3 | **Favicon options (Kevan's pick, 2026-11-15):** a more fun favicon. Three options in `docs/img/favicon-options/` (SVG + 180 px touch icon each), compared at real sizes in [favicon-options.png](img/favicon-options.png): **Zoë** (busy at 16 px), **Polly** (pixel art, crisp, but white on a white tab nearly disappears), **espresso cup** (reads best at 16 px). **Kevan picked Zoë, in pixel art like Polly's sprite:** three pixel versions compared with the flat face in [favicon-zoe-pixel.png](img/favicon-zoe-pixel.png): A (front, 16 grid), B (front, 24 grid, eye highlights, brow stripe), C (her in-game side head). B reads best. Then two more drawn from Kevan's photos, in [favicon-zoe-photo.png](img/favicon-zoe-photo.png): D (front, 16 grid, her real lopsided merle: grey-blue on her right, black on her left) and E (front with her white ruff, 24 grid). Kevan liked D and asked for more blue merle on both sides: D2 and D3 (two strengths) in [favicon-zoe-merle.png](img/favicon-zoe-merle.png). The pixel faces didn't read as a dog, so take two in [favicon-zoe-take2.png](img/favicon-zoe-take2.png): an original bold-outline ¾ head with tongue out (after Kevan's reference style; the references were watermarked stock, so nothing was traced), a bold leap for the green-dot ball, and a pixel face redrawn from photo proportions. The bold head reads best. | Pick one; then it's a 2-file swap in `public/`. | Kevan |
| E | P2 | **Done (KEV-434):** `--ink-3` is now `#6b6a75`. **MIN light failed contrast for small grey text.** `--ink-3` `#75747f` on `#f6f5f1` is **4.22:1** (AA needs 4.5:1). It's used for "Seattle, WA", eyebrows and notes. Every other pair passes (MAX `--ink-3` 5.61, MIN dark 4.99, white on the MIN accent 4.94). | `--ink-3: #6b6a75` (4.88:1 on the page, 5.33:1 on white cards). It's one token in `global.css`. | **held** (nav session owns `global.css`) |
| F | P2 | **Done (KEV-434):** `Person` JSON-LD on home, job title from the résumé. No structured data saying who the site is about (the JSON-LD half of #21 was never done). | A `Person` JSON-LD block on the home page: name, job title (row 1's wording), `sameAs` LinkedIn, `url`, `address` Seattle. | Kevan (uses row 1's job title) |
| G | P2 | **Done (KEV-434):** new 404 merged. The 404 was bare, and the footer sits mid-screen on a phone (section 2). | The new 404. | Kevan |
| H | P3 | Two unused images ship: `public/chapters/ai.webp` and `solutions.webp` (from retired chapters, referenced nowhere). | Delete them. | mech |
| I | P3 | The desktop header has no LinkedIn (only the phone menu and the footer do). Recruiters look for it top-right. | An icon beside Contact. | **held** (nav session) |
| J | P3 | Every page shares one `og.jpg`. Fine for now; a résumé link could get its own card ("Kevan Barsky · Résumé · 17 US patents"). | Optional, later. | Kevan |
| K | P3 | **Done (KEV-434):** footer says "No tracking, no cookies." No privacy line. There's no analytics and no cookies (good, and how you want it), but nothing says so. The only storage is `localStorage` for MIN/MAX and Bag Designer's autosave. | Optional footer line: "No tracking, no cookies." Not needed legally for a site that collects nothing. | Kevan |
| L | P3 | /zoe and /polly are `noindex` and out of the sitemap, but the footer links to them on every page, so a crawler finds them anyway. That's fine because `noindex` keeps them out of results. Mentioned only so it isn't "fixed" later by mistake. | None. | — |

**Checked and fine:** reduced motion is handled in every scene that animates (pile, dioramas, chapter
bands, Zoë, Polly, footer peek); the print résumé and the PDF are in sync (both last changed in
f20970c); robots.txt and the sitemap are right; there are no broken internal links; external links are
https; no phone number appears anywhere; no dev pages are in `dist`.

**30-second hiring-manager test:** the name, "I turn technology into products people use," and the
Resume button all land. The gaps are A (they may not get in at all), B (are you available?), and
row 1 (the tab says "content delivery").

## 4. Suggested order

1. **Tonight, merged:** C (noindex), D (favicon and touch icon), H (unused images), the /zoe apostrophes.
2. **Your calls, already built on branch `claude/priceless-vaughan-200512`:** copy rows 1–6, 8, the new 404 (G). Each is
   its own commit, so you can keep or drop them one at a time.
3. **Your answers needed:** A (Access at launch), B and row 13 (open-to-work line), row 7 (BD claim),
   row 9 (KPBS on the résumé), row 10 (Résumé spelling), then the résumé batch (rows 9, 12, 13 plus the
   PDF), and F (JSON-LD, once row 1 is settled).
4. **After the nav work lands:** E (one token), I (LinkedIn icon), row 10's nav label.
5. Open items from the first review, as before.
