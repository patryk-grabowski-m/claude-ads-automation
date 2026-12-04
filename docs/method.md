# Method: hooks, meats, CTAs

An ad is three parts cut together:

| part | length | job |
|---|---|---|
| **Hook** | 2–4 s | stop the scroll and call out the right person |
| **Meat** | 15–30 s | make them want it: the problem, the product solving it, proof, the objection answered |
| **CTA** | 3–5 s | one clear next step |

The hook decides most of the result, so we make many hooks (around 50) and few meats (3–5) and CTAs (1–3). Every
part is written to fit with every other part: a hook ends on a neutral beat, a meat never refers back to a specific
hook, a CTA works after any meat.

## Hook types we mix
- **Question** to the person with the problem ("Still answering the same customer question five times a day?")
- **Call-out** of a group ("If you run a service business with fewer than 5 people…")
- **Bold statement** that is true and checkable
- **Story** start ("Last Tuesday a client booked at 11:40 pm…")
- **List** ("3 things clients ask every week")
- **Contrarian** ("Stop sending documents by email")
- **Result** the viewer wants, shown on screen
- **Visual** pattern break: the first frame alone must be readable without sound

Each hook is tagged with its type and angle in `matrix.csv`, so results show which types work, not just which line.

## Meats
Different angles, not different edits: product demo, problem → solution, objection → answer, before/after, a day in
the life. Only features visible on the site or in the designs, and only facts the user approved.

## Testing in stages
1. **Hooks:** all hooks × the strongest meat × one CTA. Judge by hook rate (3-second views / impressions) and CTR.
   Keep the top 5–10.
2. **Meats:** winning hooks × 3–5 meats. Judge by hold rate (ThruPlays / 3-second views) and cost per lead.
3. **CTAs:** winners × 1–3 CTAs. Judge by cost per lead.
4. **Scale and refresh:** more budget for winners (by steps the user approves), new hooks as variations of the
   winners, repeat.

Small budgets split stage 1 into batches of 10–15 hooks so each ad gets enough impressions to judge.

## Naming
`<stage>_<hook>_<meat>_<cta>_<format>`, e.g. `t1-hooks_H07_M2_C1_9x16`. The same value goes into `utm_content`, so
Meta and Google Analytics results join on it.

This plugin builds ads with the hook / meat / CTA structure popularized by Alex Hormozi. It is not affiliated with or
endorsed by him.
