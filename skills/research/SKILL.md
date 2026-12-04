---
name: research
description: Researches the product, the audience and the competitors before writing ads – reads the website, designs and the user's materials, pulls competitors' running ads from the Meta Ad Library, collects the audience's own words, and writes research.md for the user to review. Use when someone says "research my market", "look at my competitors", "/research", or before the first ad round.
---

# Research

`PLUGIN` = two levels above this skill's base directory. Workspace = `ads/` (see the `setup` skill). Talk to the
user in their language; write `research.md` in the language of the ads (`config.json` -> `language`).

The output is `ads/research.md` (template already there). Every claim gets a source (URL, file name, ad ID). Never
invent numbers, customers, reviews or results.

## 1. The product and the offer
- Read `SITE_URL` (home, product, pricing, sign-up, FAQ, about) and `DESIGNS_URL` (product screens).
- Read everything in `ads/incoming/`: offers, price lists, decks, transcripts, existing ads, customer emails the user
  chose to share. Material with customers' personal data: use only the insight, never names or details.
- Fill **Offer**: what is sold, to whom, the next step and what it costs the customer (money, time, effort).
- Propose `config.json -> offer.summary` and ask the user to confirm it.

## 2. Competitors
- Ask the user for 3–8 competitors (names, websites or Facebook pages). Suggest more from a web search, and let the
  user confirm the list.
- Ad Library API (if `adlibrary.py --probe` worked in setup): for each competitor
  `python "<PLUGIN>/tools/adlibrary.py" "<name>"` or `--page <page id>`; raw data lands in `ads/research/`.
  Ads that have run longest are probably profitable: study those first.
- Without API access: ask the user to open https://www.facebook.com/ads/library/ for each competitor and drop
  screenshots or copied texts into `ads/incoming/competitors/`.
- For each competitor note: number of active ads, the longest-running ones, main angles, hooks they repeat, formats
  (demo, testimonial, talking head, faceless…), CTA and offer.

## 3. The audience's own words
- Look for how customers describe the problem: competitors' reviews (app stores, Google, G2/Capterra, Trustpilot),
  forums and groups, Q&A sites, comments under competitors' ads. Quote short phrases, with the source.
- Fill **Audience** (2–5 segments), **Problems and desires**, **Objections** (with the answer we can *show*: a
  screen, a feature, a guarantee the site offers).

## 4. Awareness map
For each of the five levels (unaware, problem aware, solution aware, product aware, most aware) write 2–3 lines: what
a person at that level believes, what they need to hear first, and what the product can show them. Ideation
uses this map to spread hooks evenly.

## 5. Proof and gaps
- **Proof we can use**: only what is on the site or in the designs, or what the user confirms. Propose facts for
  `config.json -> approved_facts` and add them only after the user says yes.
- **Gaps**: angles nobody uses and angles everyone uses.

## 6. Review
Show the user a short summary (offer, segments, top 5 objections, what competitors do, gaps) and ask for corrections.
Write the final `research.md` after their answer. Next skill: `ideate`.
