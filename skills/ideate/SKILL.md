---
name: ideate
description: Writes the ad matrix for a round – hooks per persona, each persona on 3 to 5 awareness levels with the same number of hooks on each, meats in the formats the user picked (demonstration, educational, testimonial, story, faceless) and CTAs – most of them built on proven patterns (the user's best ads, competitors' long-running ads at home and abroad) and only a set share experimental, sized by the plan (lite, standard, full, custom, auto), into matrix.csv for the user to edit. Use when someone says "write hooks", "new ad round", "/ideate", or after research.
---

# Ideate

`PLUGIN` = two levels above this skill's base directory. Read first: `ads/research.md` (above all **Our ads** and **Proven
patterns**), `ads/config.json` (`plan`, `cta`, `offer`, `approved_facts`, `language`), `<PLUGIN>/docs/method.md`
and, for a later round, `ads/tests.csv` (what won and lost). No proven patterns in `research.md` yet: run `research`
first.

## 1. Size of the round
- **A pool to pick from** (when the user wants to choose rather than test everything): write a bigger matrix, e.g.
  the full size, all `draft`; the user picks the best, those become `approved` and the rest `rejected`; then set
  `plan.size` (or `plan.custom`) to the picked numbers. Picking on paper before anything is recorded saves the
  presenter's time; or the person records the whole pool and the user picks from the takes (ask which). Either way,
  pick before rendering.
- `python "<PLUGIN>/tools/matrix.py" auto` shows what the limits can test (if a CPM is known). Show the user the plan
  table from `docs/method.md` with the number of ads and the estimated test cost, and confirm `plan.size` (and
  `plan.custom` numbers). The budget is the user's call; don't recommend amounts.
- Confirm `plan.meat_formats`. Testimonial only with real material in `ads/incoming/`.
- Every combination will be made and tested: ads = hooks × meats × CTAs (a meat written for one persona goes only
  with that persona's hooks).
- Confirm the personas (from `research.md -> Personas`), the levels of each (3 to 5) and the hooks per level, so
  hooks = personas × levels × hooks per level (e.g. 5 × 3 × 2 = 30). More different personas give Meta more really
  different ads; a small niche audience can't carry hundreds of ads, so keep the round to what `auto` shows and add
  new hooks in later rounds. With one persona, its hooks may leave the persona column empty.
- Confirm `plan.experiment_share` (default 0.3): the share of hooks and of meats that may try something new; the
  rest are built on proven patterns. Show what it means for this plan (lite: 7 proven + 3 experimental hooks, the
  one meat proven).

## Proven and experimental
- **Proven** (`basis = proven`): built on a pattern from `research.md -> Proven patterns`, an own ad that worked or
  a winner of an earlier round; `inspired_by` names it (e.g. `P03`, `P03 P07`, `own:<ad name>`, `win:r1/H04`).
  Priority: our own winners and best ads, then local competitors' long-running ads, then foreign ones. Take the idea
  and the structure (type of hook, angle, order of beats, pacing) and write it for our product and audience in our
  own words; never copy or translate a competitor's script word for word, never reuse their footage or claims.
- **Experimental** (`basis = experiment`): a new angle, usually from the **Gaps** or a pattern nobody uses yet;
  at most `plan.experiment_share` of the hooks and of the meats (rounded down), spread across the personas and levels.
- Without any ads of our own (first round of a new advertiser), proven patterns come from competitors only. Say so
  to the user.

## 2. Hooks (per persona, evenly across its levels)
- Every hook has a `persona` and an `awareness` level. Each persona uses 3 to 5 levels (UN, PA, SA, PR, MA), the ones
  from its line in the research; the same number of hooks on each of its levels and in every persona.
- A persona's hooks speak to that persona: its scene, pain and words. Two personas must not get the same hook with
  another word swapped in; if a hook fits every persona, give it to the one it fits best.
- Within a level mix hook types (question, call-out, statement, story, list, contrarian, result, visual) and angles
  from the research; no two hooks should say the same thing in other words. Most of each level's hooks are proven,
  the experimental ones are spread across the personas and levels.
- Variety is the point of a round of many combinations. Don't drop a hook only because its topic is close to
  another; keep it when it brings its own scene, emotion, motive or opening. Spread the motives (losing customers or
  money, time, the customer's convenience, image, control, ease of setup, privacy, the team, after hours) and the
  ways of opening (provocative question, contrast, short story, challenge, surprising statement, demonstration,
  number), not only "You…" and "Your customers…". Include the customer's customer: how their client books, step by
  step.
- Judge every hook on three questions: is it understood on the first hearing? do the first 2–3 s give a reason to
  keep watching? does it bring its own test hypothesis (scene, emotion, motive, opening)?
- Careful wording: no promise beyond the product ("you do nothing" → "no manual reminders"); don't imply the
  viewer's staff is useless ("even without a receptionist"); say what works around the clock (the booking, not the
  person); no absolutes ("no more phone calls" → "fewer calls just to set a time"); security and privacy only as
  the product's documentation states it; no assumption about the viewer that may be false ("You don't lack
  clients", "some of them won't call back"); no statistic from another industry in a hook, it pulls attention away
  from the offer; in languages where verbs show gender, address the viewer in forms that fit everyone ("during your
  hearing", not a masculine "when you were in court").
- Use the audience's words from the research. Two parts: the grab, the first sentence, lands in 1–3 s (best in the
  first second; about 8 words at most), then context and the promise, 3–5 s more (about 20 words in all). On screen:
  the grab in at most 7 words, readable without sound in the first frame.
- A hook has one job: win the first second of attention. The grab's first two or three words carry it: a moment ("23:40.",
  "You're in court and…"), a number, a pain the viewer recognizes, a direct question about their situation, a
  surprising contrast. Never open with a feature, a term or the product name (except a question to people who already
  know it: "Know Acme Booking?"). A feature or a term (cancel anytime, one demo, everything in one calendar) is not a
  hook on its own: start from the viewer's worry or moment it answers ("Don't want a contract for years? …"). Test
  each hook alone, with nothing after it: would the viewer know what it is about and want the next sentence?
- Call-outs (the grab names who the ad is for: "One-person office?", "Already using booking software?") are a proven
  opening, and with broad targeting the ad itself tells Meta and the viewer who it is for. Name one group by its
  situation and put the scene in the same sentence or the next ("One-person office? You're with a client and the
  phone rings again."). No announcement before the content ("Watch this:", "Here's a situation:"), no "X or Y" (two
  groups weaken both), no yes/no question about who the viewer is ("Are you a dentist?"). In each persona mix
  call-outs with hooks that open on a scene, a number or a contrast (e.g. 2 of 6, on different levels), give them
  `type = call-out` and don't start two hooks of a persona with the same words, so the test shows which opening works
  for that audience.
- Concrete and sensible, a picture the viewer sees at once: a moment from their day ("You're in court and a client
  calls for the third time", "7:52, the office still closed, and a client has already booked Thursday") and what
  the product does about it, said plainly. No vague objects ("Setup takes weeks?" setup of what? "this", "it",
  "give them a choice" of what?), no wordplay or metaphor the viewer has to decode.
- A hook ends on the payoff (what the viewer gets) or a bridge that promises it ("Did you know it can be easier?"),
  never on the bare problem: a problem left hanging reads oddly before some meats.
- A hook is heard with no context: say who does what to whom. Not "The reminder goes out by itself, the day before"
  (which reminder? before what?), but "Your client gets a text the day before the appointment".
- Meta ad policy: don't assert or imply personal attributes ("Are you in debt?", "You have diabetes?"), no
  before/after body claims, no fake buttons or notifications. Call out situations, not the person's traits
  ("Running a 3-person office?" is fine).
- For a later round: keep winners (`status = winner`), retire losers (`retired`), write new proven hooks as
  variations of the winners (`inspired_by = win:<round>/<id>`); keep the even split unless the user chooses to weight
  the personas or levels that won; drop a persona that lost on every level only with the user's OK.

## 3. Meats (one per chosen format, different formats when there are several; optionally per persona)
For each: format code (DEMO, EDU, TEST, STORY, FACE0), angle, one-line idea, length 15–30 s, which product screens or
footage it needs, `basis` and `inspired_by` (a meat pattern from the research: the structure of a long-running
competitor's meat, or of our best ad). With one meat it is always proven. It must work after a hook from any level: open with the situation, not with a reply to a hook.
A meat may be written for one persona (its `persona` column set): it then shows that persona's scene and is cut only
with that persona's hooks, after any of its levels. General meats (persona empty) go with every hook. Give every
persona the same number of persona meats, so the personas' ad sets stay comparable. When the presenter records the
whole pool at once, write one meat per persona on top of the general ones: the later rounds can then pair each
persona with its own meat without a new recording.
Story without a true story from the user = a clearly illustrative scenario, never a "real customer".

## 4. CTAs
1–3, each linked to a key of `config.json -> cta` (column `link`). One clear next step, 3–5 s, the same promise as the
landing page.
- Testing landing pages (e.g. a demo form vs a product page) means one CTA per page, so every extra page multiplies
  the ads (25 × 2 × 2 = 100). Tell the user the count and offer the alternatives: fewer hooks, one meat, or the page
  test in a later round with the winning hooks.
- Open each landing page before writing the CTA: a page that is missing (404) or promises something the user
  ruled out (an old offer) must be fixed before launch; tell the user.

## 5. Write and review
- Write `ads/matrix.csv` (columns in `<PLUGIN>/tools/matrix.py`), ids H01…, M1…, C1…, `status = draft`, `source` =
  `generate`, or `user` when the module will be the user's footage, `basis` and `inspired_by` for hooks and meats.
- Run `python "<PLUGIN>/tools/matrix.py" check` and fix every problem.
- Show the user the matrix as tables: hooks grouped by persona and level (with a column proven / experiment and what each proven
  one is based on), then meats, then CTAs. Ask them to strike, edit or add.
  Apply their changes, keep the counts even, and set `status = approved` for what they accept.
- Next skill: `script`.
