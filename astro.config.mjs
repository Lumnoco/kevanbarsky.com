// @ts-check
import { defineConfig } from 'astro/config';

// Static output for GitHub Pages on the custom domain (served from the root, so no `base`).
export default defineConfig({
  site: 'https://kevanbarsky.com',
  output: 'static',
  trailingSlash: 'ignore',
  devToolbar: { enabled: false },
  // three.js is one ~700 KB chunk, loaded only after the home page text is up.
  vite: { build: { chunkSizeWarningLimit: 900 } },
});
