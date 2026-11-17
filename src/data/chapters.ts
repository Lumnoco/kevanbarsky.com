// KEV-418: the three home-page chapters, shared so Projects and Resume use the same names,
// colours and images as the landing page. `id` is the anchor on /projects/ that each chapter's
// button links to. Colours are the Dusk palette from the landing page.
// index.astro's `floraChapters` spreads these and adds the diorama, caption and CTA.
// KEV-442: no longer "chapters" to visitors. They're the three groups of projects: Built, Filmed,
// Tinkered. `sub` says plainly what each covers; `cta` is the home page button.
export const chapters = {
  tech: { id: 'built', word: 'Built', sub: 'Product management at Miris', cta: 'See what I built', bg: '#0c2a4a', eye: '#85b7eb', ink: '#e6f1fb', img: 'product' },
  film: { id: 'filmed', word: 'Filmed', sub: 'Film, TV, and aerial', cta: 'See what I filmed', bg: '#04342c', eye: '#5dcaa5', ink: '#e1f5ee', img: 'imaging' },
  personal: { id: 'tinkered', word: 'Tinkered', sub: 'Personal projects', cta: 'See what I tinker with', bg: '#2c2c2a', eye: '#d3d1c7', ink: '#f1efe8', img: 'projects' },
} as const;

export type ChapterKey = keyof typeof chapters;
export const chapterOrder: ChapterKey[] = ['tech', 'film', 'personal'];
