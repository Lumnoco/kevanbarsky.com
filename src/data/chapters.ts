// KEV-418: the three home-page chapters, shared so Projects and Resume use the same names,
// colours and images as the landing page. `id` is the anchor on /projects/ that each chapter's
// button links to. Colours are the Dusk palette from the landing page.
// index.astro's `floraChapters` spreads these and adds the diorama, caption and CTA.
export const chapters = {
  tech: { id: 'miris', word: 'Technology development', bg: '#0c2a4a', eye: '#85b7eb', ink: '#e6f1fb', img: 'product' },
  film: { id: 'film', word: 'Film production', bg: '#04342c', eye: '#5dcaa5', ink: '#e1f5ee', img: 'imaging' },
  personal: { id: 'personal', word: 'Personal projects', bg: '#2c2c2a', eye: '#d3d1c7', ink: '#f1efe8', img: 'projects' },
} as const;

export type ChapterKey = keyof typeof chapters;
export const chapterOrder: ChapterKey[] = ['tech', 'film', 'personal'];
