// @ts-check
import { defineConfig } from 'astro/config';
import wasm from 'vite-plugin-wasm';

// Static output for GitHub Pages on the custom domain (served from the root, so no `base`).
export default defineConfig({
  site: 'https://kevanbarsky.com',
  output: 'static',
  trailingSlash: 'ignore',
  devToolbar: { enabled: false },
  vite: {
    // KEV-427: Rapier's physics engine ships as a separate .wasm file (fetched once, cached).
    plugins: [wasm()],
    // Largest JS chunk is three.js (~345 KB raw), loaded only after the home page text is up.
    // The limit sits just above it so a real regression still warns.
    build: { chunkSizeWarningLimit: 700 },
  },
});
