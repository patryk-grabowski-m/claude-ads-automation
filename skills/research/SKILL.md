---
name: research
description: Researches what already works before writing ads – the user's own best-performing ads, competitors' long-running ads at home and abroad (Meta Ad Library), the website, designs and materials, the audience's own words – and writes research.md with a list of proven hook and meat patterns for the user to review. Use when someone says "research my market", "look at my competitors", "analyse my ads", "/research", or before the first ad round.
---

# Research

`PLUGIN` = two levels above this skill's base directory. Workspace = `ads/` (see the `setup` skill). Talk to the
user in their language; write `research.md` in the language of the ads (`config.json` -> `language`).

The output is `ads/research.md` (template already there). Every claim gets a source (URL, file name, ad ID). Never
invent numbers, customers, reviews or results.

The goal is not only to describe the market but to find **what already works**: most hooks and meats of a round are
built on proven patterns (our best ads, competitors' long-running ads), and only a part
(`config.json -> plan.experiment_share`) tries something new. Learn the pattern (angle, structure, type of hook,
pacing), never copy another advertiser's words, footage or design.

## 1. The product and the offer
- **Who is the round for?** Many sites serve more than one audience (customers and partners, buyers and sellers,
  consumers and businesses). Ask the user which one this round targets and which product or feature it sells
  before any other research: competitors, words and patterns all depend on it.
- **The exact name** of what the round sells. A company with several products or sides (a marketplace and a tool
  for its sellers, an app and its business edition) often uses one name for both: write in `research.md` which name
  the ads use for the product and when, if ever, the other name may appear. When the product does more than its
  headline feature, position it by the broader value (a calendar for the whole team that also takes online bookings,
  not only a booking tool): it gives a bigger reason to buy and reaches both one-person and team buyers.
- Read `SITE_URL` (home, product, pricing, sign-up, FAQ, about) and `DESIGNS_URL` (product screens). A Claude
  design canvas or artifact link: read it with the artifact tools (list its files, save the screens you need into
  `ads/incoming/designs/`) and extract the visible text, so the scripts only show features that exist. Numbers,
  names and prices in designs are usually placeholders: never quote them.
- Read everything in `ads/incoming/`: offers, price lists, decks, transcripts, customer emails the user chose to
  share. Material with customers' personal data: use only the insight, never names or details.
- Fill **Offer**: what is sold, to whom, the next step and what it costs the customer (money, time, effort).
- Propose `config.json -> offer.summary` and ask the user to confirm it.

## 2. Our own ads (what already worked for us)
Ask the user whether they have run ads before, on Meta or elsewhere. If not, say that this part is skipped and the
proven patterns will come from competitors, then go on.
- **Meta, with the token set up**: `python "<PLUGIN>/tools/meta.py" top --by hook_rate --n 10 --download`, then the
  same with `--by cpl` (and `ctr` for ads without leads). It ranks every past ad of the account with at least
  1,000 impressions (`--min-impressions`) and saves their copy and videos to `ads/research/own-ads/`. Rank by
  more than one metric: a hook that stops people but never brings leads is a different lesson from one that
  converts.
- **Without the token, or other channels** (TikTok, YouTube, Google, organic posts that did well): ask the user to
  put the videos and an export with their numbers (Ads Manager -> Reports -> Export) into `ads/incoming/own-ads/`.
- Earlier rounds of this plugin: winners in `matrix.csv` (`status = winner`) and `tests.csv`.
- Teardown of each best video: `python "<PLUGIN>/tools/teardown.py" ads/research/own-ads/` (or
  `ads/incoming/own-ads/`). Look at `sheet.png` and read `teardown.json`: the first 3 seconds (spoken, on screen,
  visual), the meat format and its beats, the CTA. Without `GEMINI_API_KEY` you get the frames only: watch them and
  ask the user what is said.
- Fill **Our ads** with the numbers as they are; no number that is not in the data.

## 3. Competitors at home and abroad
- Ask the user for 3–8 **local** competitors (the country in `meta.countries`) and 3–5 **foreign** ones: bigger
  markets in the same category, usually the US, the UK and Germany, where ideas are often tested before they reach
  smaller markets. Suggest names from a web search and let the user confirm the list.
- Add 2–3 **analogues**: companies selling the same mechanism to another profession in our market (e.g. for a
  booking tool for accountants: booking tools for doctors or hair salons). When direct competitors barely advertise, their
  long-running ads are often the best proven patterns at home. Mark them as analogues in the table.
- **Ad Library API** (if `adlibrary.py --probe` worked in setup), for EU and UK markets:
  `python "<PLUGIN>/tools/adlibrary.py" "<name>" --country PL DE --min-days 30` or `--page <page id>`; raw data in
  `ads/research/`. The API does not return commercial ads shown only outside the EU and the UK.
- **Ad Library website** for every other market (and when there is no API access):
  `python "<PLUGIN>/tools/adlibrary.py" "<name>" --web --country US` prints the link; open it in the browser you
  have (it is public, no login needed). If it asks for a login or you have no browser, ask the user to open the link
  and save the competitors' best videos or screenshots to `ads/incoming/competitors/<name>/`.
  - Results load a few seconds after the page; the site sorts by impressions. Read them as text in one pass (a
    short script in the page that splits the text on the library ID and keeps advertiser, start date, video
    length, ad text, headline) rather than page by page, and keep the ids for the source column.
  - Keyword search is fuzzy (a brand name also matches cars, films, people): keep only cards whose advertiser is
    the competitor. No active ads is a finding too; write it down.
  - Use one browser tab of your own (by its id) and don't run another agent in the same browser at the same time:
    they switch each other's tabs.
  - Without saved videos and `GEMINI_API_KEY` you see the text, not the first 3 seconds: say in research.md that
    the patterns rest on copy, headline and length. Downloading a competitor's video needs the user's OK.
- Study the **long-running** video ads first: an ad that has run 30+ days, or an idea with many variants, is
  probably paying for itself. For each one note the first 3 seconds, the meat format and structure, the CTA and the
  offer. Saved videos: `python "<PLUGIN>/tools/teardown.py" ads/incoming/competitors/`.
- Fill **Competitors** (market column: local / the country abroad): active ads, the longest-running, main angles,
  hooks they repeat, meat formats, CTA and offer.

## 4. Proven patterns
From sections 2 and 3, write **Proven patterns** (P01, P02…): one line per pattern that already works, e.g.
"question naming a daily annoyance, then a 3-step demo on the phone", with the example it comes from (our ad with its
numbers, or the competitor, market and days running), its awareness level and hook type or meat format. Aim for at
least one hook pattern for every persona and level the plan uses (a pattern may serve several hooks), and a
pattern for each chosen meat format. Mark patterns seen abroad but not yet at home: they are proven elsewhere and
new to our audience. Ideation builds the proven hooks and meats on these ids.

## 5. The audience's own words
- Look for how customers describe the problem: competitors' reviews (app stores, Google, G2/Capterra, Trustpilot),
  forums and groups, Q&A sites, comments under competitors' ads. Quote short phrases, with the source.
- Fill **Audience** (2–5 segments), **Problems and desires**, **Objections** (with the answer we can *show*: a
  screen, a feature, a guarantee the site offers).

## 6. Personas and the awareness map
- Turn the segments into **Personas** (usually 3–6): an id of letters, digits or "-" (it goes into ad names, e.g.
  `solo`, `team`), who they are, their situation in one scene, the pain in their words, what they want, the main
  objection, and the product feature that answers it. Each persona must be a different buyer, not the same buyer with
  another feature: different scene, pain and promise. Only segments the research shows; no invented numbers.
- For each persona pick **3 to 5 awareness levels** (unaware, problem aware, solution aware, product aware, most
  aware) where it has something to say, usually neighbouring ones, and for each of those levels write 1–2 lines: what
  that person believes at that level, what they need to hear first, and what the product can show them.
- Ideation writes the hooks per persona on these levels, the same number on each.

## 7. Proof and gaps
- **Proof we can use**: only what is on the site or in the designs, or what the user confirms. Propose facts for
  `config.json -> approved_facts` and add them only after the user says yes.
- **Gaps**: angles nobody uses and angles everyone uses. Gaps feed the experimental hooks and meats.

## 8. Review
Show the user a short summary (offer, segments, top 5 objections, our best ads, what competitors at home and abroad
do, the proven patterns, gaps) and ask for corrections. Write the final `research.md` after their answer. Next
skill: `ideate`.
