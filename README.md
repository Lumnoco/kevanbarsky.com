# kevanbarsky.com

Kevan Barsky's personal site: a scroll-driven 3D home page, resume, projects and blog.
Built with [Astro](https://astro.build) as a static site for GitHub Pages, with three.js
for 3D and GSAP ScrollTrigger + Lenis for the scroll-driven camera.

Linear: KEV-361. Planning notes: `research/personal-site.md` in the New_Job_Learning repo.

## Run it

```bash
npm install
npm run dev
```

Then open http://localhost:4321. Astro 7 runs the dev server in the background:
`npx astro dev stop` stops it, `npx astro dev logs` shows its output.

`npm run build` writes the static site to `dist/`; `npm run preview` serves that build.

## What's where

| Path | What |
| --- | --- |
| `src/pages/` | Home (`index.astro`), resume, projects, blog, 404 |
| `src/scenes/` | 3D hero: `runtime.ts` (renderer, scroll, fallbacks) and one file per scene (`bike.ts` is live, `kit.ts` is the v1 hero) |
| `src/data/site.ts` | Site name, nav, contact links, which hero scene to load |
| `src/content/blog/` | Blog posts in Markdown (see below) |
| `public/apps/bag-designer/` | Static copy of the Bag Designer app, embedded on its project page |
| `docs/hero-concepts.md` | The hero scene ideas and how to swap scenes |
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
- No WebGL 2, or Data Saver on: the 3D is skipped and the home page becomes a normal text page.
- `prefers-reduced-motion`: no smooth scrolling and no camera moves; the view cuts to each
  chapter's still frame instead.
- Phones: lower pixel ratio, no shadows, fewer points, and the text sits in a card under the object.
- Test switches: `/?3d=off` shows the text-only fallback; `/?motion=reduce` shows reduced motion.
  In `npm run dev` only, `/?view=x,y,z,tx,ty,tz` pins the camera (position, then the point it looks at)
  for close-up checks of the bike model.

## Bag Designer

`npm run sync:bag-designer` copies `index.html`, `css/` and `js/` from `~/Developer/bag designer`
(or `BAG_DESIGNER_SRC`). It never copies `examples/`, which holds personal measurements.

## Deploying (not set up yet)

Needs Kevan's go-ahead: create the public repo, enable GitHub Pages
(GitHub Actions source), add `public/CNAME`, then the DNS records at Squarespace.

## License

Code: MIT (`LICENSE`). Content (resume text, project write-ups, blog posts, media): © Kevan
Barsky, all rights reserved (`CONTENT-LICENSE.md`). Third-party code and fonts: `THIRD_PARTY.md`.
