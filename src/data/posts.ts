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
 * on "No posts yet". Blog comes back on its own with the first post that isn't a draft. In
 * `npm run dev` drafts count, so the link shows there.
 */
export async function getNav() {
  const hasPosts = (await getPosts()).length > 0;
  return nav.filter((item) => hasPosts || item.href !== '/blog/');
}
