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

- **Hooks**: one VO sentence (two short ones at most), on-screen text ≤ 7 words, the first frame must work muted.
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

## 2. Combination check
Read at least 5 random combinations hook → meat → CTA, one from every awareness level, as one ad. Fix seams: a meat
that repeats the hook, a CTA that contradicts the meat, a jump in tone. Note the total length (aim 20–40 s).

## 3. Refine with the user
Show the document, ask for changes, iterate. Then, for every approved module:
- `ads/modules/<id>/voiceover.txt` — the VO lines, one sentence per line (generated voice), or nothing (footage with
  its own sound, or no VO).
- `ads/modules/<id>/notes.md` — the block from the review document.
Next skill: `produce`.
