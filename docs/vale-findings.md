# Vale findings (KEV-548)

Run: `npm run build && vale dist`. Config in `.vale.ini`; custom rules in `.vale/styles/Kevan/`.
First run 2026-12-18: 75 flags after turning off three noisy rules.

## Clean
- No em dashes anywhere on the built site.
- No AI buzzwords (delve, seamless, leverage, robust, etc.) and no "not just X, but Y".

## Repeated phrases (Kevan.Repeats)
| Phrase | Pages |
|---|---|
| "emerging tech" | home (4), resume (4), 404 (2), build (1) — mostly the tagline + site description repeated in meta tags |
| "usable products" | home (4), 404 (2) — same tagline |
| "actually use" | tinker (4) |
| "I'd love to hear about it" | build, film, tinker, resume (deliberate pattern from KEV-547) |
| "filled gaps" | build (1) |

## Jargon (Kevan.Jargon)
- "BD": build (3), resume (1)
- "SLA": build (2), resume (1)
- "agentic": build (1), resume (2)
- "go-to-market": resume (2); "groomed", "stood up": resume (1 each)
- "QC'd": film, resume

## General style (write-good, proselint)
- Build page: "it was" ×5 and "was used" ×4 (passive) in the case studies; one "very".
- Tinker page: "things" ×3, "really", "only".
- Zoë: exclamation density (character dialogue, so expected).
- "tiny" on Polly and "several" on Film are flagged as weasel words; probably fine.

## Not covered
- Strings built in JavaScript inside the Bag Designer and Exact Extract apps (Vale only reads the HTML).

## Oxford comma (Kevan.SerialComma, added 2026-12-18)
Kevan's rule: Oxford comma everywhere. The Vale check is a rough pattern (suggestion level), so review each hit by hand.
- Fixed: Polly lede, Bag Designer and Exact Extract page copy, Projects hub alt text, share image alt, two Exact Extract app strings.
- Known false alarms: "and" inside a single list item (resume skills such as "PRDs and specs", "LiDAR and 3D scanning") and clauses like "…, then handed it off or ran it".
- Still to fix in the Bag Designer repo (synced in, so not edited here): "cap ease or posture" (js/ui.js), "front, back or sleeve" (js/handles.js).
- Vale doesn't read HTML attributes (meta descriptions, alt text), so grep the source for those.
