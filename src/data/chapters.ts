// KEV-418 / KEV-442 / KEV-434: the three groups of projects, Build, Film and Tinker. `id` is the
// page under /projects/ (KEV-546: /projects/build/ and so on). `sub` says plainly what each
// covers.
export const chapters = {
  tech: { id: 'build', word: 'Build', sub: 'Product management at Miris' },
  film: { id: 'film', word: 'Film', sub: 'Film, TV, and aerial' },
  personal: { id: 'tinker', word: 'Tinker', sub: 'Personal projects' },
} as const;

export type ChapterKey = keyof typeof chapters;
export const chapterOrder: ChapterKey[] = ['tech', 'film', 'personal'];
