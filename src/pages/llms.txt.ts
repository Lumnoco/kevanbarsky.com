// KEV-532: /llms.txt, a plain-markdown map of the site for AI tools (format: https://llmstxt.org).
// Built from site.ts so the name, summary and contact links stay in step with the pages.
import type { APIRoute } from 'astro';
import { site, contactLinks } from '../data/site';

export const GET: APIRoute = ({ site: origin }) => {
  const u = (path: string) => new URL(path, origin).href;
  const body = `# ${site.name}

> ${site.description}

Kevan is based in Seattle and open to technical product, prototyping, and solutions roles in emerging tech: remote, hybrid, or in Seattle. He spent nearly 4 years as a product manager on Miris's 3D streaming platform for developers, after joining as the first member of its imaging team. Before that he worked in film and TV production.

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
- [Play fetch with Zoë](${u('/zoe/')}): a small 3D game with Kevan's Australian Shepherd
- [Polly's Escape](${u('/polly/')}): a pixel side scroller with Kevan's terrier
`;
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
