# Phone header: layout options (KEV-435)

Kevan said the header feels crowded on his iPhone. **Decision (2026-11-15): Kevan picked B.** The other options are kept below for the record.

## What's there today

On phones (640 px wide or less), the bar already hides Projects, Contact and the Copy button. What's left is four things in one row: **name, MIN/MAX, Resume and the menu button**. The crowded feel comes from four large pill shapes with 2 px gaps, the Resume pill nearly touching the bar's edge, and small tap targets (the menu button was 32 px wide).

## The options

![Mockups of options A, B and C](img/nav-phone/options-mockups.png)

*A and C are mockups (CSS injected into the built page); B is the real build. "Today" is main before this branch. All three use the new rounded-rectangle shape. Retaken 2026-11-15 in a private headless Chrome profile on its own port, so no other session's browser state leaks in.*

| | Bar on phones | Moves into the menu | Trade-off |
|---|---|---|---|
| **A** | name, MIN/MAX, Resume, menu | nothing | Smallest change, but nothing is removed, so it may not fix "crowded". |
| **B** (recommended) | name, MIN/MAX, menu | Resume (top row of the menu, filled green) | Resume is one tap further away, but the home page hero, /zoe, /polly and the couch card each have their own Resume button. |
| **C** | name, Resume, menu | MIN/MAX (a "Look" row in the menu) | Keeps Resume one tap away, but hides MIN/MAX, which appears only in the header. |

**Why B:** MIN/MAX is the only way to switch modes and exists only in the header, while Resume already has buttons on the pages people land on. B frees the most room, and that room goes to bigger tap targets (menu button 40 px square, MIN/MAX switch 38 px tall). Desktop keeps its layout and gains a LinkedIn icon beside Contact and Copy (phones keep LinkedIn in the menu).

## B as built (on branch `claude/header-phone-kev-435`)

![Option B built: phone 375 px and desktop 1280 px, MAX, MIN light and MIN dark](img/nav-phone/option-b-built.png)

## Rounded rectangles instead of pills

New token `--radius-ctl: 8px` in `src/styles/global.css`, next to `--radius: 14px`.

- **Changed to 8 px:** header links and the Resume button, the MIN/MAX switch (inner buttons 6 px so they sit evenly inside its border), the menu button, the Copy button (header, menu, footer, résumé), the shared `.btn` (home hero, /zoe "Hire my dad", /polly, couch card, résumé "Download PDF", bag designer), and the chapter jump links on /projects.
- **Changed to 14 px (`--radius`):** the header bar itself, so it matches the cards.
- **Unchanged:** small tag chips (`ChapterTag`, the blog "draft" badge) stay pills, since they're labels, not buttons. The /polly speech bubble was already 12 px. ChapterBand has no pill CTA. Menu links stay at 10 px. The printed résumé hides the PDF button, so the committed PDF doesn't change.

![Buttons on home, /zoe, /résumé and /projects at 375 px, MIN light](img/nav-phone/buttons-on-pages.png)

## Verified vs not

- Verified (headless Chrome, emulated 375×812 and 390×844, 2× pixels): MAX, MIN light and MIN dark on phones and at 1280 px desktop. The keyboard path works with real key presses. On phones: Tab to the menu, Enter opens it, Tab goes Resume, Projects, email, Copy, LinkedIn, and Escape closes it with focus back on the menu button. On desktop: Tab goes name, Projects, Contact, Copy, LinkedIn (`rel="me"`), Min, Max, Resume. `npm run check`: 0 errors. `npm run build` completes.
- UNVERIFIED: how it feels on a real iPhone (Safari's toolbar, tap size in the hand).
