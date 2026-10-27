export const site = {
  name: 'Kevan Barsky',
  title: 'Kevan Barsky · Product, 3D and imaging',
  description:
    'Product manager for 3D, imaging and developer tools. Named inventor on 17 US patents in 3D capture and interaction.',
  // Which hero scene the home page loads. See src/scenes/index.ts and docs/hero-concepts.md.
  heroScene: 'kit' as const,
};

// Contact links shown in the footer and on the resume. Never add a phone number or street address.
// contact@ is the site's address (forwarded by Squarespace); kevan@ is kept for the resume document,
// so either can be retired on its own if it attracts spam.
export const contactLinks: { label: string; href: string }[] = [
  { label: 'contact@kevanbarsky.com', href: 'mailto:contact@kevanbarsky.com' },
];

export const nav = [
  { label: 'Projects', href: '/projects/' },
  { label: 'Blog', href: '/blog/' },
  { label: 'Resume', href: '/resume/', primary: true },
];
