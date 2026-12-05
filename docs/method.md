# Method: hooks, meats, CTAs

An ad is three parts cut together:

| part | length | job |
|---|---|---|
| **Hook** | 3–8 s | the grab in the first 1–3 s stops the scroll; then context and the promise |
| **Meat** | 15–30 s | make them want it: the problem, the product solving it, proof, the objection answered |
| **CTA** | 3–5 s | one clear next step |

The hook decides most of the result, so we make many hooks and few meats and CTAs. Every part is written to fit with
every other part: a hook ends on the payoff or a bridge to it, a meat never refers back to a specific hook, a CTA works after any
meat. That is what lets us cut **every combination** of them into an ad.

## Proven first, then experiments
A round is not a lottery of new ideas. Most hooks and meats are built on **what already works**, and only a part
tries something new:

| basis | where it comes from | share |
|---|---|---|
| **proven** | our own best ads (`meta.py top`: hook rate, hold rate, CTR, cost per lead), winners of earlier rounds, and competitors' **long-running** ads, at home and abroad (an ad that runs 30+ days is probably paying for itself) | the rest |
| **experiment** | a new angle: a gap nobody uses, a pattern seen abroad but not at home yet, a bold idea | `plan.experiment_share`, default 30% (rounded down) |

With the default, lite has 7 proven and 3 experimental hooks and one proven meat; standard 18 + 7 hooks and 2 proven
meats; full 35 + 15 hooks and 4 + 1 meats. Research writes the **proven patterns** (P01, P02…) into `research.md`;
each proven hook or meat names its pattern in `matrix.csv -> inspired_by`, and `matrix.py check` refuses a matrix
with too many experiments or a proven module without a source. A pattern is the idea and the structure (the type of
hook, the angle, the order of beats, the pacing), written again for our product in our own words. We never copy
another advertiser's script, footage or claims.

Foreign markets matter because ideas are often proven in bigger markets (the US, the UK, Germany) before they reach a
smaller one: a pattern that has run for months abroad and nobody uses at home is proven and new to our audience at
the same time. A new advertiser with no ads of their own starts from competitors only; from the second round our
own winners come first.

## Hooks across the five awareness levels
Hooks are split **evenly** across the five levels of awareness (Eugene Schwartz's levels, which Hormozi uses), so
every test shows which level of the market responds, not only which line:

| level | the viewer… | the hook… | example (for a booking app) |
|---|---|---|---|
| **unaware** | doesn't see a problem yet | starts from a situation or result they recognize | "It's 11:40 pm. Someone wants to book you right now." |
| **problem aware** | feels the pain, doesn't know solutions | names the pain in their words | "Still confirming appointments by phone?" |
| **solution aware** | knows tools exist, hasn't picked one | shows a better way to solve it | "Clients can book themselves. Here's how that looks." |
| **product aware** | knows us, isn't convinced | answers the objection, shows the product | "Think online booking is hard to set up? Watch." |
| **most aware** | wants it, needs a reason now | offer, next step, urgency that is true | "Free for 30 days. Set it up today." |

The number of hooks is always a multiple of 5 (2, 5 or 10 per level). `matrix.csv` stores each hook's `awareness`
level and `type`, and reports add results up per level and per type.

### Hook types we mix within each level
- **Question** to the person with the problem ("Still answering the same customer question five times a day?")
- **Call-out** of a group ("If you run a service business with fewer than 5 people…")
- **Bold statement** that is true and checkable
- **Story** start ("Last Tuesday a client booked at 11:40 pm…")
- **List** ("3 things clients ask every week")
- **Contrarian** ("Stop sending documents by email")
- **Result** the viewer wants, shown on screen
- **Visual** pattern break: the first frame alone must be readable without sound

## Meats: five formats, chosen by the user
Every meat is one of five formats. The user picks which formats the round uses (`plan.meat_formats`); with several
meats, each one should be a different format, so the test also shows which format works.

| format | code | what it is | who makes it |
|---|---|---|---|
| **Demonstration** | DEMO | the product doing the job on screen, step by step, from problem to result | generated from product screens, or the user's screen recording |
| **Educational** | EDU | teaches something useful about the problem (a mistake, a method, a checklist) and shows the product as the easy way to do it | generated (voice-over + screens + text), or the user on camera |
| **Testimonial** | TEST | a real customer says what changed for them | **only real material**: the user's recording or a quote with the customer's written permission, in `incoming/` |
| **Story** | STORY | a short narrative: situation → turning point → result | generated as a clearly illustrative scenario ("Imagine…", "It's 11:40 pm…"), or a true story the user provides |
| **Faceless** | FACE0 | no person on camera: text on screen, product screens, motion and voice-over or music | generated (the engine's default style) |

Rules for every format:
- Each meat must work after a hook from any awareness level.
- Only features visible on the site or in the designs, and only facts the user approved.
- Never invented testimonials, customers, reviews or results. A story that is not true is written so it is clearly an
  example, never presented as a real customer. If the user picks Testimonial without real material, the agent says so
  and proposes another format.

In `matrix.csv` a meat's `type` is its format code (DEMO, EDU, TEST, STORY, FACE0), so reports add results up per
format as well.

## Plan size: every combination, sized to the budget
A round makes and tests **all** combinations: ads = hooks × meats × CTAs. The plan size sets those three numbers.

| size | hooks (per level) | meats | CTAs | ads in the round | estimated test cost* |
|---|---|---|---|---|---|
| **lite** | 10 (2) | 1 | 1 | **10** | 200 |
| **standard** | 25 (5) | 2 | 1 | **50** | 1,000 |
| **full** | 50 (10) | 5 | 3 | **750** | 15,000 |
| **custom** | your numbers (multiple of 5) | 1–5 | 1–3 | hooks × meats × CTAs | |
| **auto** | from the budget | | | as many as the budget carries | |

\* Arithmetic, not advice: ads × `impressions_per_ad` × CPM / 1000, here with 1,000 impressions per ad and an
illustrative CPM of 20 in the account currency. The real CPM comes from the account once there is data; before that
the agent asks for `plan.assumed_cpm` and says it is an assumption.

`auto` turns the budget into a plan: `max ads = max_daily_budget × test_days / (impressions_per_ad × CPM / 1000)`,
then proposes hooks (a multiple of 5), meats and CTAs whose product fits. Example: 50 a day for 4 days at CPM 20 carries
10 ads, which is lite. The budget is always the user's decision; the agent only shows what a budget can test.

A smaller plan also means less work before the first result: lite needs 10 hook modules, 1 meat and 1 CTA, which fit
in one day of free AI voice-over.

## How a round runs in Meta
- One campaign per round, **one ad set per awareness level** with equal budgets, so Meta cannot spend everything on
  one level. Each ad set holds that level's hooks × all meats × all CTAs. If an ad set would exceed Meta's limit of
  ads per ad set (`launch.max_ads_per_adset`, 50 by default), it is split and the level's budget is shared.
- Meta still spends unevenly between ads inside an ad set. That is why results are read **per module**: a hook's
  score adds up all its ads (every meat and CTA it was cut with), and the same for each meat, CTA and level.
- What we judge by: hooks by hook rate (3-second views / impressions) and CTR; meats by hold rate (ThruPlays /
  3-second views); CTAs and the whole ad by cost per lead.

## Next round
Keep the winning hooks, meats and CTAs, retire the rest, write new hooks as variations of the winners (still evenly
across the levels, or weighted to the levels that won if the user agrees), and run the next round. Scaling a winner
(more budget) is a separate decision the user approves with an amount.

## Naming
`<round>_<level>_<hook>_<meat>_<cta>_<format>`, e.g. `r1_PA_H07_M2_C1_9x16` (levels: UN, PA, SA, PR, MA). The same value goes into `utm_content`, so
Meta and Google Analytics results join on it.

This plugin builds ads with the hook / meat / CTA structure popularized by Alex Hormozi. It is not affiliated with or
endorsed by him.
