// @ts-check
import { defineConfig } from 'astro/config';
import wasm from 'vite-plugin-wasm';

// Static output for GitHub Pages on the custom domain (served from the root, so no `base`).
export default defineConfig({
  integrations: [
    {
      // KEV-424: the Zoë model review page exists on the dev server only, never in the build.
      name: 'dev-review-pages',
      hooks: {
        'astro:config:setup': ({ command, injectRoute }) => {
          if (command === 'dev') {
            injectRoute({ pattern: '/dev/zoe', entrypoint: './src/dev/zoe.astro' });
            // KEV-433: renders the Min couch still (sleeping Zoë on Polly's pixel couch).
            injectRoute({ pattern: '/dev/couch', entrypoint: './src/dev/couch.astro' });
          }
        },
      },
    },
  ],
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
