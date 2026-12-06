---
name: script
description: Turns the approved hooks, meats and CTAs of a round into production scripts – voice-over lines, on-screen text, visuals and timing for every module – and refines them with the user until every combination reads well. Use when someone says "write the scripts", "/script", or after the matrix is approved.
---

# Script

`PLUGIN` = two levels above this skill's base directory. Input: approved rows of `ads/matrix.csv`, `ads/research.md`,
`ads/config.json`, the product screens in `ads/ui/` (`python "<PLUGIN>/tools/capture.py" --list` names them).

## 1. Review document
Write `ads/scripts/<round>.md` (round = r1, r2…) with one block per module:

```
## H07 · PA · question · 3 s
VO: Still confirming every appointment by phone?
ON SCREEN: Still confirming | appointments **by phone**?
VISUAL: three missed-call cards land one by one (Calls_1..3)
```

- **Hooks**: the grab (first sentence, 1–3 s) then context and the payoff (3–5 s), three short VO sentences at most,
  on-screen text ≤ 7 words, the first frame must work muted.
- **Meats**: 4–8 VO lines, one sentence per line, 15–30 s; visual per line (product screen + camera move, cards,
  the user's footage with in/out times). Format rules:
  - DEMO: problem → the product doing it step by step → result, on real screens.
  - EDU: one useful lesson (mistake, method, checklist), the product as the easy way to apply it.
  - TEST: the user's real recording or quote: write only the cut list (in/out times) and on-screen text, never
    new words in the customer's mouth.
  - STORY: situation → turning point → result; if not a true story, wording that makes it an example.
  - FACE0: text, screens and motion carry it; VO optional (then on-screen text tells the whole story).
- **CTAs**: one VO line + button text + URL text from `config.json -> cta`, 3–5 s, the end card holds ≥ 2 s.
- Proven modules (`basis = proven`) keep the structure of their pattern (`inspired_by`, see `research.md -> Proven
  patterns`): the type of opening, the order of beats, the pacing. The words, visuals and claims are ours; never a
  competitor's script copied or translated.
- Only features visible in the designs or on the site, only `approved_facts` numbers.

### A real person on camera (founder, owner, employee)
- Write lines the person can say as themselves: first person ("I'll show you", "we built"), their way of speaking,
  nothing they could not truthfully say about themselves (role, story, numbers: ask). In languages where the past
  tense or nouns show gender, avoid those forms until you know how the person speaks about themselves.
- Hooks: the first frame is an action or a prop, not a person getting ready (holding the phone to the lens, closing
  the office door); note the prop per hook.
- Meats: mark each line `K` (to camera) or `E` (screen on the picture, their voice goes on). They say the whole meat
  to camera; the edit covers the `E` lines with product screens.
- Write a recording guide next to the scripts (`ads/scripts/<round>-recording.md`, in the user's language): phone
  upright, lavalier mic, eyes at the upper third and the face in the middle (the 4:5 crop and the app's buttons at
  the bottom), light from the front, no client data in the background, first word in the first second, 2–3 takes,
  and a card with the module code held to the lens before each take so the files can be matched to modules.
  When they record the whole pool, mark a first set to record first (about 15 hooks, each from a different angle),
  in case time or energy runs out, and order the guide by place and props (desk, with the phone, other places, meats,
  CTAs, voice only), not by awareness level, as a checklist, and add printable code cards
  (`ads/scripts/<round>-cards.html`, a few large codes per A4 page). Mark lines that wait for a fact check: they
  are recorded but used only once the fact is approved. Tell them they may reword a line to sound like themselves
  (keep the meaning, the hook's first words and any facts) and note the change next to the code: captions are made
  from the text, so it has to match what they said.

## 2. Combination check
Read at least 5 random combinations hook → meat → CTA, one from every persona and every awareness level used, as one ad. Fix seams: a meat
that repeats the hook, a CTA that contradicts the meat, a jump in tone. Note the total length (aim 20–40 s).
When a group of hooks promises something a meat doesn't show (hooks about the team calendar before a meat that
shows only booking), add one bridge line to the meat that pays off the other theme; don't drop the pairs. Every hook
has to meet every meat so hooks and meats can be compared fairly: holes in the grid mix a hook's effect with its
meat's. A persona meat meets only its persona's hooks; read it after one hook of each of that persona's levels.
In the review document add a table of the most natural hook → meat pairings, as a hint for picking, not a
rule.

## 3. Refine with the user
Show the document, ask for changes, iterate. Then, for every approved module:
- `ads/modules/<id>/voiceover.txt` — the VO lines, one sentence per line (generated voice), or nothing (footage with
  its own sound, or no VO).
- A person on camera: set `matrix.csv -> source = user` for their modules and `config.json -> voiceover.mode =
  manual` if any generated module uses their voice.
- `ads/modules/<id>/notes.md` — the block from the review document.
Next skill: `produce`.
