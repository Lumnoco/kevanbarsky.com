import { getCollection } from 'astro:content';
import { nav } from './site';

/** Published posts, newest first. Drafts are included only in `npm run dev`. */
export async function getPosts() {
  const posts = await getCollection('blog', ({ data }) => import.meta.env.DEV || !data.draft);
  return posts.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

export const formatDate = (d: Date) =>
  d.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });

/**
 * The site nav, minus Blog while there are no published posts (KEV-426), so visitors never land
 * on "No posts yet". Blog comes back on its own with the first post that isn't a draft. Drafts
 * never count, not even in `npm run dev`, so previews show the same nav as the real site; read
 * them there at /blog/.
 */
export async function getNav() {
  const hasPosts = (await getPosts()).some((p) => !p.data.draft);
  return nav.filter((item) => hasPosts || item.href !== '/blog/');
}
