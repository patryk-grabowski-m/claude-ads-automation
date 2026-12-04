---
name: ideate
description: Writes the ad matrix for a round – hooks spread evenly across the five awareness levels, meats in the formats the user picked (demonstration, educational, testimonial, story, faceless) and CTAs – sized by the plan (lite, standard, full, custom, auto), into matrix.csv for the user to edit. Use when someone says "write hooks", "new ad round", "/ideate", or after research.
---

# Ideate

`PLUGIN` = two levels above this skill's base directory. Read first: `ads/research.md`, `ads/config.json`
(`plan`, `cta`, `offer`, `approved_facts`, `language`), `<PLUGIN>/docs/method.md` and, for a later round,
`ads/tests.csv` (what won and lost).

## 1. Size of the round
- `python "<PLUGIN>/tools/matrix.py" auto` shows what the limits can test (if a CPM is known). Show the user the plan
  table from `docs/method.md` with the number of ads and the estimated test cost, and confirm `plan.size` (and
  `plan.custom` numbers). The budget is the user's call; don't recommend amounts.
- Confirm `plan.meat_formats`. Testimonial only with real material in `ads/incoming/`.
- Every combination will be made and tested: ads = hooks × meats × CTAs.

## 2. Hooks (multiple of 5, evenly across the levels)
- Same number per level: UN, PA, SA, PR, MA (2 / 5 / 10 per level for lite / standard / full).
- Within a level mix hook types (question, call-out, statement, story, list, contrarian, result, visual) and angles
  from the research; no two hooks should say the same thing in other words.
- Use the audience's words from the research. Spoken: 2–4 s (about 6–12 words). On screen: at most 7 words, readable
  without sound in the first frame.
- A hook ends on a neutral beat so any meat can follow it.
- Meta ad policy: don't assert or imply personal attributes ("Are you in debt?", "You have diabetes?"), no
  before/after body claims, no fake buttons or notifications. Call out situations, not the person's traits
  ("Running a 3-person office?" is fine).
- For a later round: keep winners (`status = winner`), retire losers (`retired`), write new hooks as variations of the
  winners; keep the even split unless the user chooses to weight the levels that won.

## 3. Meats (one per chosen format, different formats when there are several)
For each: format code (DEMO, EDU, TEST, STORY, FACE0), angle, one-line idea, length 15–30 s, which product screens or
footage it needs. It must work after a hook from any level: open with the situation, not with a reply to a hook.
Story without a true story from the user = a clearly illustrative scenario, never a "real customer".

## 4. CTAs
1–3, each linked to a key of `config.json -> cta` (column `link`). One clear next step, 3–5 s, the same promise as the
landing page.

## 5. Write and review
- Write `ads/matrix.csv` (columns in `<PLUGIN>/tools/matrix.py`), ids H01…, M1…, C1…, `status = draft`, `source` =
  `generate`, or `user` when the module will be the user's footage.
- Run `python "<PLUGIN>/tools/matrix.py" check` and fix every problem.
- Show the user the matrix as tables: hooks grouped by level, then meats, then CTAs. Ask them to strike, edit or add.
  Apply their changes, keep the counts even, and set `status = approved` for what they accept.
- Next skill: `script`.
