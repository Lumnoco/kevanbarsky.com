# Desktop header and contact: options (KEV-438)

Kevan: the desktop top bar is cluttered (Projects, Contact, Copy, LinkedIn, MIN/MAX, Resume) and inconsistent, and Contact + Copy repeats across the site. He wants one. **Decision (2026-11-16): Kevan picked A**, with no helper text and LinkedIn as a matching outlined control. It's built; see "As built" at the end.

## Audit: where contact appears today

| Where | What it shows | Style |
|---|---|---|
| Desktop header | "Contact" (envelope icon + text, opens mail app) · Copy (icon only) · LinkedIn (icon only) | Three bordered 8 px boxes: one with text, two icon-only |
| Phone menu | the address as text · "Copy" (text button) · "LinkedIn" (text) | A text link with a bordered text button beside it |
| Footer (every page) | the address as text · Copy (icon + "Copy") · `linkedin.com/in/kevanbarsky` | Plain links with a bordered icon+text button between them |
| Résumé, top line | "Seattle, WA · *address* [Copy] · *linkedin.com/in/kevanbarsky*" | Underlined links with a bordered icon+text button |
| Résumé PDF | the address and LinkedIn URL as text | Copy is hidden in print (fine) |
| Home hero, 404 body | no contact (the 404 shows the footer) | |
| Home page metadata | LinkedIn in the Person data for search engines | Not visible |

**Inconsistencies**
- The same thing has three labels: "Contact", the address itself, and an envelope icon.
- LinkedIn appears three ways: an icon (header), "LinkedIn" (menu) and the full URL (footer, résumé).
- Copy appears three ways: icon only (header), text only (menu) and icon + text (footer, résumé).
- On a desktop screen that shows the footer, contact appears twice (header and footer), each with its own Copy.

## Header options (1280 px, MAX and MIN light) and the matching phone menu

![Header options A, B and C, with today, at 1280 px in MAX and MIN light, and the phone menu for each](img/header-contact/header-options.png)

*Mockups: CSS and markup injected into the built page (main at 116d0d4), not built code. Shown on /projects, so "Projects" is highlighted as the current page.*

| | Desktop bar | Phone menu | Trade-off |
|---|---|---|---|
| **A** · Contact menu | Projects · Contact ▾ · MIN/MAX · Resume. Contact opens a small panel: the address (click to copy) and LinkedIn. | Resume · Projects · address (click to copy) · LinkedIn ↗ | Contact stays one click away on every page. Adds a popover that has to handle the keyboard (open, Escape, focus) like the phone menu does. |
| **B** · Plain text (recommended) | Projects · Contact · MIN/MAX · Resume, all plain text. Contact jumps to the footer. | Resume · Projects · Contact (jumps to the footer) | Calmest bar, with no new widgets. The footer becomes *the* contact spot. Copying the address takes two steps from the header: jump, then click. |
| **C** · No contact in the bar | Projects · MIN/MAX · Resume | Same as B | Cleanest bar, but visitors have to find contact in the footer on their own. |

**Recommendation: B.** It removes three boxed controls and every icon from the bar, so the bar reads as text links plus the two things that are actually controls (MIN/MAX and Resume). Contact still has a label in the bar, and there's one contact spot to keep consistent. A is the pick if one-click contact from the header matters more than a quiet bar.

## One contact pattern for the rest of the site

![Footer today vs the single control, and after a click; résumé line today vs the single control](img/header-contact/contact-pattern.png)

*Mockups, MIN light. The résumé crop cuts off the LinkedIn link on the right.*

- **The address is one control:** `contact@kevanbarsky.com ⧉` in a single 8 px bordered box. Clicking it copies the address; the icon turns into a green check and screen readers hear "Email address copied". There's no separate Copy button anywhere.
- **No-JS and mail-app fallback:** the control is a real `mailto:` link, so without JavaScript (or with a long-press, or a right-click and "Copy email address") it still works. With JavaScript, a click copies instead of opening the mail app, because many visitors have no mail app set up. The status message can add "or open your mail app" as a link for people who want that.
- **Plain-http pages:** keep `CopyEmail`'s `execCommand('copy')` fallback. `navigator.clipboard` needs a secure page, and the LAN preview at http://192.168.4.42:4407 isn't one. If both fail, the message shows the address so it can be selected by hand (same as today).
- **LinkedIn is always the word "LinkedIn"** in the same outlined box as the email, with an ↗ arrow, never an icon alone or the raw URL. Exception: the printed résumé keeps the URL, since a printed word can't be clicked.
- **Where it appears:** the footer (every page) and the résumé's top line. The phone menu uses it under option A. The header uses it only inside A's popover.
- **Print:** the control prints as plain text (no box, no icon).

## What building it would touch

`src/components/CopyEmail.astro` (it becomes the single control, with the `mailto` href and click-to-copy), `Header.astro` (the chosen option), `Footer.astro` (add `id="contact"` for B and C, the single control, "LinkedIn" as the label), `resume.astro` (the single control; keep the URL in print).

Not built: this is a proposal. Nothing changes until Kevan picks.

## Update 2026-11-16: Kevan leans to A, without the helper text

The "Click the address to copy it" line is gone. The copy icon inside the box shows what a click does, and the icon turns into a green check after a click. Screen readers get "Copy email address" as the button's label, which desktop also shows as a hover tooltip. The Contact button shows a small chevron and stays highlighted while the panel is open. LinkedIn is now an outlined box like the email, with an ↗ arrow where the email has its copy icon, and both boxes are the same width, so the two rows match (Kevan, 2026-11-16).

![Option A without helper text: open, after a click, and the phone menu](img/header-contact/option-a-no-hint.png)

*Mockup, not built code.*

## As built (KEV-438)

`src/components/Contact.astro` replaces `CopyEmail.astro`. It's used in the header's Contact panel, the phone menu, the footer and the résumé. The printed résumé still reads "Seattle, WA · address · linkedin.com/in/kevanbarsky", so the committed PDF is unchanged.

![Built header: desktop closed, Contact open, after a click, and the phone menu](img/header-contact/built-header.png)

![Built footer and résumé contact line](img/header-contact/built-footer-resume.png)
