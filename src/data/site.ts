export const site = {
  name: 'Kevan Barsky',
  title: 'Kevan Barsky · Product, 3D and imaging',
  description:
    'Product manager for 3D, imaging and developer tools. Named inventor on 17 US patents in 3D capture and interaction.',
  // Which hero scene the home page loads. See src/scenes/index.ts and docs/hero-concepts.md.
  heroScene: 'kit' as const,
};

// Contact links shown in the footer and on the resume. Empty until Kevan picks which to show
// (e.g. email, LinkedIn, GitHub). Never add a phone number or street address.
export const contactLinks: { label: string; href: string }[] = [];

export const nav = [
  { label: 'Projects', href: '/projects/' },
  { label: 'Blog', href: '/blog/' },
  { label: 'Resume', href: '/resume/', primary: true },
];
