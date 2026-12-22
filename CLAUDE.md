# kevanbarsky.com

Read `README.md` for setup and the content rules. This repo is public.

## Style guide

`docs/style-guide.md` is how the site looks, chosen by Kevan. Read it before changing anything
visible: pages, components, CSS, the hero, the link preview, or new images.

- Follow it even when a request doesn't mention it. If a request conflicts with it, say so and ask
  before changing the look.
- A new decision about the look goes in the guide and in `src/styles/global.css` in the same commit.
- Use the values in `global.css` (`var(--ink)`, `var(--rule)`, `var(--radius)`). Don't add colors,
  fonts, or corner sizes.
- `npm run build` runs `scripts/check-style.mjs` first and fails on violations. Fix the CSS. Don't
  loosen the check or add `style-ok` just to get past it; an exception needs Kevan's OK.
- The check can't judge layout, motion, or taste. Look at the page in light and dark, on desktop
  and phone, before calling it done.
