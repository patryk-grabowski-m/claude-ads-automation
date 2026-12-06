---
name: setup
description: First-time setup of ads automation for a product – creates the ads workspace, reads the website, designs and materials, sets brand, offer, CTAs and spending limits, connects and checks the Meta ad account, pixel, Page and Instagram, and the Ad Library API. Use when someone says "set up ads", "/setup", "connect Meta ads", "configure ads automation".
---

# Setup

`PLUGIN` = the folder two levels above this skill's base directory (it contains `tools/`, `engine/`,
`workspace-template/`, `docs/`). Run scripts as `python "<PLUGIN>/tools/<script>.py"` from the user's project folder.
Talk to the user in their language; files stay in English unless the user prefers otherwise.

Rules for the whole plugin (repeat them to yourself before any Meta call):
- Keys only go into `.env`. Never ask the user to paste a key into the chat and never print one.
- The user creates accounts, confirms identity, accepts terms and adds payment methods themselves.
- Nothing that spends money happens without the user's explicit OK in the chat for that action, with the amount.
  Setup itself spends nothing. Only `tools/launch.py` creates objects in Meta (always paused) and only it switches
  them on, after the limits check and the user's words with the amount (the `launch` skill).
- Never invent numbers, reviews or testimonials. Facts appear in ads only after the user approves them
  (`config.json` -> `approved_facts`).

## 1. Tools
Check `python --version` (3.10+). Ask once, then install:
`python -m pip install -r "<PLUGIN>/requirements.txt"` and `python -m playwright install chromium`.

## 2. Workspace and .env
- If `ads/config.json` exists, this is an update: read it and only fill what is missing.
- Otherwise copy `<PLUGIN>/workspace-template/` to `./ads/` (all files, including `.gitignore`).
- If `.env` does not exist, copy `<PLUGIN>/.env.example` to `./.env`. Make sure the project's `.gitignore` contains `.env`.
- Ask the user to fill `SITE_URL` and `DESIGNS_URL` in `.env` and to put company materials (offer, price list,
  presentations, recordings, existing ads) into `ads/incoming/`, then say "done".
- If the project already has a video-marketing-manager workspace (`marketing/` with `ui/`, `brand/`, `music/`),
  offer to copy those folders and the brand block of its `config.json` instead of capturing everything again.

## 3. Brand, offer and CTAs
From the site, designs and materials draft:
- `brand` (name, colors, font, logo, short url), `language`, `formats` (default 9x16 and 4x5),
- `offer.summary`: what is sold, to whom, the next step,
- `cta`: 1–3 calls to action that exist on the site, with URLs,
- `goals.events`: the pixel / GA4 events that count as a lead.
Show a short summary and let the user correct it before writing.

## 4. Meta
Walk the user through `<PLUGIN>/docs/meta-setup.md` one section at a time. Then:
- `python "<PLUGIN>/tools/meta.py" check` — it lists the ad accounts the token sees if `meta.ad_account_id` is empty;
  fill the IDs in `config.json` with the user and run it again until every line is OK.
- Ad Library (optional): `python "<PLUGIN>/tools/adlibrary.py" --probe`. If it returns nothing, research uses the Ad
  Library website and material the user drops into `ads/incoming/`.
- Spending limits: ask the user for `limits.currency` (must match the ad account), `max_daily_budget` and
  `max_total_spend`. Explain that 0 means nothing can be switched on. Never suggest amounts as advice; if asked, say
  what the stage needs to be readable (roughly how many impressions per ad) and let the user decide.
- Plan size: show the table from `<PLUGIN>/docs/method.md` ("Plan size") and let the user pick `plan.size`
  (lite / standard / full / custom / auto). A round always tests every combination (hooks × meats × CTAs); hooks are
  written per persona, each persona on 3 to 5 awareness levels with the same number on each (personas × levels ×
  hooks per level). Default lite for a first test. Show the number of ads and the
  estimated test cost (arithmetic: ads × impressions_per_ad × CPM / 1000) and ask for an assumed CPM until the
  account has its own data. With auto, show which combination the limits carry.
- Meat formats: let the user pick `plan.meat_formats` from demonstration, educational, testimonial, story, faceless
  (table in `<PLUGIN>/docs/method.md`, "Meats"). Testimonial only with real recordings or quotes with permission in
  `ads/incoming/`; say so before they pick it.
- `auto_pause` stays `false` unless the user asks for it and approves concrete rules in `rules`.

## 5. Voice-over and music
- AI voice: `GEMINI_API_KEY` in `.env`. Test 2–3 voices on one sentence with
  `python "<PLUGIN>/tools/tts.py" ads/.cache/test.txt --takes 2 --voice <name>` and save the user's choice in
  `voiceover.voice`. Mention the free tier limit (about 10 recordings a day): hooks are recorded as one script and split.
- Own recordings: `voiceover.mode` = `manual`.
- Music: licensed tracks in `ads/music/` listed in `licenses.csv`; no tracks registered in Content ID or Meta Rights
  Manager. `python "<PLUGIN>/tools/beats.py" ads/music/<file>` for BPM and the drop.

## 6. Product screens
If `ads/ui/` is empty: capture 6–15 product screens and their parts with `tools/capture.py` (same as the
video-marketing-manager capture skill: main screens, parts, small cards), with names that ads can refer to.

Finish with a checklist: configured, missing, and what the user has to do next (usually: Meta token, pixel events,
limits). The next skill is `research`.
