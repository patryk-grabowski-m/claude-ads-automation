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

Small budgets split stage 1 into batches so each ad gets enough impressions to judge.

## Plan size (what your budget can carry)
No mode ever runs every combination at once: stages run one after another and only a batch of ads is live at a time.

| size | hooks | meats | CTAs | ads live at once | for |
|---|---|---|---|---|---|
| **lite** | 10 | 1 | 1 | 5 | first test, small budget: stage 1 in two batches, stage 2 = top 2–3 hooks × 1 meat, no CTA stage |
| **standard** | 25 | 3 | 2 | 10 | a steady weekly budget |
| **full** | 50 | 5 | 3 | 15 | bigger budgets and a team that can review many scripts |
| **auto** | from the budget | | | computed | see below |

`auto` computes how many ads can run in one batch:
`batch = max_daily_budget × test_days / (impressions_per_ad × CPM / 1000)`.
Example: a daily budget of 50, 4 test days, 1,000 impressions per ad and a CPM of 20 give 50 × 4 / 20 = 10 ads per
batch. The CPM comes from the account's own results once there are any; before that the agent asks the user for an
assumed CPM (`plan.assumed_cpm`) and says it is an assumption. The budget is always the user's decision; the agent
only shows what a given budget can test.

A smaller plan also means less work before the first result: lite needs 10 hook modules, 1 meat and 1 CTA, which
fit in one day of free AI voice-over.

## Naming
`<stage>_<hook>_<meat>_<cta>_<format>`, e.g. `t1-hooks_H07_M2_C1_9x16`. The same value goes into `utm_content`, so
Meta and Google Analytics results join on it.

This plugin builds ads with the hook / meat / CTA structure popularized by Alex Hormozi. It is not affiliated with or
endorsed by him.
