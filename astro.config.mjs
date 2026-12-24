// @ts-check
import { defineConfig } from 'astro/config';
import wasm from 'vite-plugin-wasm';
import sitemap from '@astrojs/sitemap';
import { readdirSync, readFileSync } from 'node:fs';

// Same rule as getNav() in src/data/posts.ts: Blog is hidden until a post isn't a draft.
const blogDir = new URL('./src/content/blog/', import.meta.url);
const hasPosts = readdirSync(blogDir)
  .filter((f) => /\.mdx?$/.test(f))
  .some((f) => !/^draft:\s*true\s*$/m.test(readFileSync(new URL(f, blogDir), 'utf8')));
const hidden = new RegExp(`^/(zoe|polly|dev|404${hasPosts ? '' : '|blog'})(/|$)`);

// Static output on the custom domain (served from the root, so no `base`).
export default defineConfig({
  integrations: [
    // Review #21: sitemap-index.xml for search engines. The dog pages stay out so they remain a surprise.
    sitemap({ filter: (page) => !hidden.test(new URL(page).pathname) }),
    {
      // KEV-424: the Zoë model review page exists on the dev server only, never in the build.
      name: 'dev-review-pages',
      hooks: {
        'astro:config:setup': ({ command, injectRoute }) => {
          if (command === 'dev') {
            injectRoute({ pattern: '/dev/zoe', entrypoint: './src/dev/zoe.astro' });
            // KEV-433: renders the Min couch still (sleeping Zoë on Polly's pixel couch).
            injectRoute({ pattern: '/dev/couch', entrypoint: './src/dev/couch.astro' });
            // KEV-553: turntable for the realistic 3D models.
            injectRoute({ pattern: '/dev/models', entrypoint: './src/dev/models.astro' });
            // KEV-562: the realistic Zoë on her own.
            injectRoute({ pattern: '/dev/zoe-model', entrypoint: './src/dev/zoe-model.astro' });
            // KEV-562: the approved Zoë walking and running.
            injectRoute({ pattern: '/dev/zoe-moves', entrypoint: './src/dev/zoe-moves.astro' });
            // KEV-562: sliders for how the VR headset sits on her.
            injectRoute({ pattern: '/dev/zoe-headset', entrypoint: './src/dev/zoe-headset.astro' });
            // KEV-560: sliders for the pieces on the Projects rows.
            injectRoute({ pattern: '/dev/rows', entrypoint: './src/dev/rows.astro' });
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
