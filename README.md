# kevanbarsky.com

Kevan Barsky's personal site: a one-screen home page with moving line drawings, a resume, projects with live 3D gear, and a blog.
Built with [Astro](https://astro.build) as a static site hosted on Cloudflare, with three.js for 3D.

Linear: KEV-361. Planning notes: `research/personal-site.md` in the New_Job_Learning repo.

## Run it

```bash
npm install
npm run dev
```

Then open http://localhost:4321. Astro 7 runs the dev server in the background:
`npx astro dev stop` stops it, `npx astro dev logs` shows its output.

`npm run build` checks the CSS against `docs/style-guide.md`, then writes the static site to `dist/`; `npm run preview` serves that build.

## What's where

| Path | What |
| --- | --- |
| `src/pages/` | Home (`index.astro`, the hero only), resume, projects (hub plus `[group].astro` for Build, Film and Tinker), blog, 404 |
| `src/scenes/` | 3D: `hero-grid.ts` (the home page's moving line drawings; `wire.ts` is the older version, used only by /dev/wire), the Projects rows (`lineup.ts`, with each object's animation in `moves.ts`; sliders for angle, position, speed, and turn at /dev/rows on the dev server), the /zoe and /polly games |
| `src/data/site.ts` | Site name, nav, contact links |
| `src/content/blog/` | Blog posts in Markdown (see below) |
| `public/apps/bag-designer/` | Static copy of the Seam Allowance app (formerly Bag Designer), embedded on its project page |
| `public/apps/exact-extract/` | The Exact Extract web demo (its home is this repo), embedded on its project page |
| `scripts/check-style.mjs` | The style guide check that runs before every build (tests in `tests/style/`) |
| `tests/exact-extract/` | Node tests for that demo |
| `docs/hero-concepts.md` | Old hero scene ideas (history; the ball pit and bike scenes were removed in KEV-546) |
| `docs/style-guide.md` | How the site looks and why: colors, type, buttons, layout, motion |
| `THIRD_PARTY.md` | Licenses for libraries, fonts and assets |

## Content rules

- Resume and site text come only from `profile/resume-general.md` and
  `profile/master-resume.md` (New_Job_Learning). Past-work entries come only from
  `profile/stories.md`. Nothing is invented.
- No phone number or street address anywhere. Contact links live in `src/data/site.ts`.
  The site shows `contact@kevanbarsky.com` (forwarded by Squarespace); `kevan@` is for the
  resume document. Never show the personal address they forward to.
- No employer images or assets until Kevan confirms he has the rights.

## Blog

Add a Markdown file to `src/content/blog/` with `title`, `description` and `date` at the top.
Posts marked `draft: true` show in `npm run dev` only. `how-to-write-a-post.md` is a
draft template, so the live blog shows "No posts yet" until a real post exists.

## 3D and accessibility

- The page text is plain HTML and renders first; three.js loads after the page has loaded.
- No WebGL 2, or Data Saver on: the 3D is skipped. The home page shows its text alone, and the Projects pages
  keep their names, titles, and text.
- `prefers-reduced-motion`: the home page's drawings and the Projects gear stay still.
- The Projects gear is prepared and drawn in a background worker (`row-worker.ts`), so loading it never freezes scrolling. A browser that
  can't draw 3D in a worker runs the same code in the page (`row-host.ts` picks). `scripts/measure-loading.mjs` measures the freezing.
- Once the home page is done, it quietly downloads the first Projects row, and the other rows when someone points at a Projects link
  (`ahead.ts`; not with Data Saver on). If you change the pieces in `lineup.ts`, change its list too; a test compares them.
- Browsers keep the files in `public/models/` for a year, so always ask for them through `modelFile()` (`files.ts`), which adds a version.
- Phones and tablets have no pointer, so the gear plays its moves by itself while it is on screen.
- Test switches, on the home page and the Projects pages: `?3d=off` shows the fallback without 3D;
  `?motion=reduce` shows reduced motion. On the Projects pages, `?3d=page` loads the 3D without the background worker.

## Seam Allowance

Seam Allowance used to be called Bag Designer. Its address, folder, script, and repo keep the old name.

`npm run sync:bag-designer` copies the page, `css/`, `js/`, `icons/` and `docs/AGENTS.md` (which "Design with AI"
reads) from `~/Developer/bag designer` (or `BAG_DESIGNER_SRC`). It leaves out the app's install and offline part, so
looking at the project page stores no app in the visitor's browser. It never copies `examples/`, which holds
personal measurements. `SOURCE.txt` in the copy says which version it is.

## Exact Extract demo

The browser demo of the Exact Extract iPad and iPhone app lives in `public/apps/exact-extract/` and is
edited here (it used to be copied from the app repo). Plain HTML, CSS and classic scripts
sharing a `window.EE` namespace: no build, no libraries, no network. Its shot model is made
up, not measured. Run its tests with `npm run test:exact-extract` (Node 20+).
`tests/exact-extract/limits.json` copies the profile limits from the app repo's
`tests/vectors/curve-encoding.json`; update it by hand if those change.

## Deploying

Hosted on Cloudflare as a Worker with static assets (project `kevanbarsky-com`, free plan).

- **Every push to `main` deploys.** Cloudflare runs `npm run build` (build variable
  `NODE_VERSION=24`, since Astro needs Node 22.23+), then `npx wrangler deploy` serves `dist/`.
  [`wrangler.jsonc`](wrangler.jsonc) holds the config; `not_found_handling: "404-page"` makes
  unknown URLs return `dist/404.html` with a real 404 status.
- **Other branches** get their own preview URL (`*-kevanbarsky-com.feeddogs.workers.dev`).
- **Domain:** the `kevanbarsky.com` zone is on Cloudflare, attached to the Worker as a custom
  domain (Production only). `www` redirects to the apex through a Redirect Rule ("Redirect from
  WWW to root", 301, keeps path and query) plus a proxied placeholder `A www 192.0.2.1`.
  The zone's "Always Use HTTPS" is on; without it `http://www` returns a 522.
- **Public (KEV-530, 2026-12):** Cloudflare Access is off. `/dev/` pages are built only by the
  dev server, so nothing private is deployed. To make a preview private again: Worker → Access.
- **Analytics (KEV-530), both cookieless:** Cloudflare Web Analytics (dashboard → Analytics &
  Logs → Web Analytics; page views, referrers, countries, page speed) and GoatCounter
  (`src/components/Analytics.astro`, site code in `site.ts`; page views plus click events:
  `resume-pdf`, `email-copy`, `email-link`, `out/<host><path>`, each titled
  with the page it was clicked on). The footer names both; keep it true if this changes. To stop
  counting your own visits, open `https://kevanbarsky.com/#toggle-goatcounter` once per browser.
- **Response headers (KEV-531):** [`public/_headers`](public/_headers) sets HSTS (1 day for now;
  raise to 1 year once proven), nosniff, same-site-only framing, referrer and permissions
  policies, and year-long caching for the hashed `_astro/` files. No full CSP yet.
- Deliberately off: Bot Fight Mode (blocks link-preview bots).

## License

Code: MIT (`LICENSE`). Content (resume text, project write-ups, blog posts, media, the 3D model of Zoë): © Kevan
Barsky, all rights reserved (`CONTENT-LICENSE.md`). Third-party code and fonts: `THIRD_PARTY.md`.
