export const site = {
  name: 'Kevan Barsky',
  title: 'Kevan Barsky · Product, prototyping, and solutions',
  description:
    'Kevan Barsky works with people to find the actual problem, then prototypes the fix. Product and 3D imaging background, film before that. Named inventor on 17 granted US patents.',
  // GoatCounter site code (KEV-530): counts go to https://<code>.goatcounter.com. See Analytics.astro.
  goatcounter: 'kevanbarsky',
};

// Contact links shown in the header's Contact menu and on the resume. Never add a phone number or street address.
// contact@ is the site's address (forwarded by Squarespace); kevan@ is kept for the resume document,
// so either can be retired on its own if it attracts spam.
// `name` is the short word shown on screen for web links; the printed resume shows `label`.
export const contactLinks: { label: string; href: string; name?: string }[] = [
  { label: 'contact@kevanbarsky.com', href: 'mailto:contact@kevanbarsky.com' },
  // Label is the address itself so it still reads on the printed resume and PDF.
  { label: 'linkedin.com/in/kevanbarsky', href: 'https://www.linkedin.com/in/kevanbarsky/', name: 'LinkedIn' },
  // KEV-544: Kevan's GitHub org. Only public repos show there; most are private by default.
  { label: 'github.com/Lumnoco', href: 'https://github.com/Lumnoco', name: 'GitHub' },
];

export const nav: { label: string; href: string; primary?: boolean; external?: boolean; footerOnly?: boolean }[] = [
  { label: 'Projects', href: '/projects/' },
  { label: 'Blog', href: '/blog/' },
  // KEV-547: GitHub sits in the header's Contact menu now, so the nav link is footer-only.
  { label: 'GitHub', href: 'https://github.com/Lumnoco', external: true, footerOnly: true },
  { label: 'Resume', href: '/resume/', primary: true },
];

// The miris.com/vs comparison is served from this Vercel app (miris.com/vs embeds it). Link here
// rather than miris.com, since that page may change. Kevan confirmed he may link it (2026-10-27).
export const mirisVsDemo = 'https://downloadvsstream.vercel.app';
