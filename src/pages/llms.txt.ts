// KEV-532: /llms.txt, a plain-markdown map of the site for AI tools (format: https://llmstxt.org).
// Built from site.ts so the name, summary and contact links stay in step with the pages.
import type { APIRoute } from 'astro';
import { site, contactLinks } from '../data/site';

export const GET: APIRoute = ({ site: origin }) => {
  const u = (path: string) => new URL(path, origin).href;
  const body = `# ${site.name}

> ${site.description}

Kevan lives in Seattle. He's looking for work that starts with people's actual problems: product engineer, UX researcher, design or creative technologist, product manager, or prototyping roles. He'd especially like to work on connected hardware, in fields like healthcare, civic tech, transit, food, film, or non-profits. Mostly remote, with a day or two a week in a Seattle lab or office. He spent nearly four years as a product manager on Miris's 3D streaming platform, after joining as the first member of its imaging team. Before that he worked in film and TV.

## At a glance

- Location: Seattle, WA, USA
- Looking for: product engineer, UX / user researcher, design or creative technologist, product manager, solutions or prototyping engineer
- Work style: mostly remote, with one or two days a week in a Seattle lab or office
- Interested in: connected hardware; healthcare, civic tech, transit, food, film, non-profits
- Most recent role: Product Manager, Miris (Jan 2023 – Oct 2026); before that first member of the Imaging Team (Oct 2019 – Jan 2023, when the company was Illuscio)
- Earlier: film, TV, and aerial camera work (2008 – 2019)
- Education: degree in film production, focused on cinematography
- Patents: named inventor on 17 granted US patents (10 families, sole inventor on 4) in 3D capture, imaging, and 3D interfaces
- Tools: Claude Code, git, Linear, Playwright; taught himself AI tooling while building internal tools at Miris

## Main pages

- [Resume](${u('/resume/')}): experience, skills, 17 granted US patents, education
- [Projects](${u('/projects/')}): three groups of work
  - [Build](${u('/projects/build/')}): product management at Miris (case studies)
  - [Film](${u('/projects/film/')}): film, TV, and aerial work
  - [Tinker](${u('/projects/tinker/')}): personal projects
- [Patents](${u('/resume/#patents')}): 17 granted US patents in 3D capture, imaging, and 3D interfaces, each linked to Google Patents
- [Resume PDF](${u('/Kevan-Barsky-Resume.pdf')}): the same resume as a printable document

## Contact

${contactLinks.map((l) => `- [${l.label}](${l.href})`).join('\n')}

## Optional

- [Bag designer](${u('/projects/bag-designer/')}): a parametric pattern drafter for bags and cycling tops that runs in the browser
- [Exact Extract](${u('/projects/exact-extract/')}): Kevan's iPad app for his pressure-profiling espresso machine, running in the browser against a simulated machine
- [Play fetch with Zoë](${u('/zoe/')}): a small 3D game with Kevan's Australian Shepherd
- [Polly's Escape](${u('/polly/')}): a pixel side scroller with Kevan's terrier
`;
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
