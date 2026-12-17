// KEV-418 / KEV-442 / KEV-434: the three groups of projects, Build, Film and Tinker. `id` is the
// page under /projects/ (KEV-546: /projects/build/ and so on). `sub` says plainly what each
// covers. `shade` picks the card colour on /projects/: one of three shades of the accent
// (--shade-1..3 in global.css), darkest first; KEV-546 dropped the old per-group colours.
export const chapters = {
  tech: { id: 'build', word: 'Build', sub: 'Product management at Miris', shade: 1 },
  film: { id: 'film', word: 'Film', sub: 'Film, TV, and aerial', shade: 2 },
  personal: { id: 'tinker', word: 'Tinker', sub: 'Personal projects', shade: 3 },
} as const;

export type ChapterKey = keyof typeof chapters;
export const chapterOrder: ChapterKey[] = ['tech', 'film', 'personal'];
