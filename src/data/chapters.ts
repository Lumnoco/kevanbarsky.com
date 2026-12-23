// KEV-418 / KEV-442 / KEV-434: the three groups of projects, Build, Film and Tinker. `id` is the
// page under /projects/ (KEV-546: /projects/build/ and so on).
export const chapters = {
  tech: { id: 'build', word: 'Build' },
  film: { id: 'film', word: 'Film' },
  personal: { id: 'tinker', word: 'Tinker' },
} as const;

export type ChapterKey = keyof typeof chapters;
export const chapterOrder: ChapterKey[] = ['tech', 'film', 'personal'];
