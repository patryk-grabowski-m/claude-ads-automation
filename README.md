# Claude Ads Automation

A community plugin for [Claude Code](https://claude.com/claude-code). Not made or endorsed by Anthropic.

Paid video ads for Facebook and Instagram with the **hook / meat / CTA** method popularized by Alex Hormozi
(not affiliated with or endorsed by him):

**your website, designs and materials → research and competitors' ads → 50 hooks, 3–5 meats, 1–3 CTAs → scripts
with you → generated videos or your own footage → ads assembled from modules → Meta campaigns created paused →
monitoring and recommendations.**

> **Status: early (v0.0.1).** Setup, the workspace, the video engine and read-only Meta tools (account check,
> results, Ad Library) are here. Research, ideation, production, launching and optimization skills come next; see
> the roadmap below.

## Safety first
- New ads are always created **paused**. The agent never switches anything on by itself.
- Every activation, budget change and pause needs your OK in the chat, with the amount.
- Hard caps in `config.json` (`max_daily_budget`, `max_total_spend`): the tools refuse anything above them.
- Every change made through the API is logged in `changes.csv` with who approved it.
- No invented statistics, reviews or testimonials.
- Keys stay in `.env`.

## What you need
- [Claude Code](https://claude.com/claude-code), Python 3.10+
- A Meta business portfolio with an ad account, Page, Instagram account and pixel, plus a Marketing API app and a
  system user token ([docs/meta-setup.md](docs/meta-setup.md))
- Optional: Ad Library API access (competitors' ads), [Google AI Studio](https://aistudio.google.com/apikey) key
  for AI voice-over, Google Analytics 4

## Install
In Claude Code:
```
/plugin marketplace add patryk-grabowski-m/claude-ads-automation
/plugin install ads-automation@ads-automation
```
Then ask Claude: **"set up ads"**.

## How it works
| stage | skill | what happens |
|---|---|---|
| 0 | `setup` | workspace `ads/`, brand, offer, CTAs, spending limits, Meta account check |
| 1 | `research` *(next)* | website, designs, your materials and competitors' ads → `research.md` |
| 2 | `ideate` *(next)* | hooks evenly across 5 awareness levels, meats in the formats you pick (demonstration, educational, testimonial, story, faceless), CTAs; counts from the plan size → `matrix.csv` for you to edit |
| 3 | `script` *(next)* | scripts for every module, refined with you |
| 4 | `produce` *(next)* | generate (AI voice + product screens) or use your footage; modules → assembled ads with music and burned-in captions |
| 5 | `launch` *(planned)* | upload, campaigns / ad sets / ads created **paused**, summary for your approval |
| 6 | `monitor` *(planned)* | daily results: spend, hook rate, hold rate, CTR, cost per lead |
| 7 | `optimize` *(planned)* | what to pause, scale and rewrite; the next test stage; changes only after your OK |

Every round tests **all combinations** (ads = hooks × meats × CTAs), and hooks are split evenly across the five
awareness levels (unaware, problem aware, solution aware, product aware, most aware), one ad set per level. Pick a plan
size that fits your budget: **lite** 10 × 1 × 1 = 10 ads, **standard** 25 × 2 × 1 = 50, **full** 50 × 5 × 3 = 750,
**custom**, or **auto** (computed from your daily budget and CPM); see [docs/method.md](docs/method.md).

## Tools available now
```
python tools/meta.py check                 # token, permissions, ad account, pixel, Page, Instagram
python tools/meta.py insights --days 7     # per-ad results with hook rate, hold rate, CPL
python tools/adlibrary.py "keyword"        # competitors' active ads (EU/UK through the API)
python tools/render.py ads/modules/<id>/spec.js --fmt 9x16 4x5
python tools/tts.py ads/modules/<id>/voiceover.txt
```

## Workspace (in your project)
```
.env              keys (git-ignored)
ads/
  config.json     brand, offer, CTAs, formats, Meta IDs, limits, voice, goal events
  research.md     audience, problems, objections, proof, competitors
  matrix.csv      hooks, meats, CTAs with status
  scripts/        module scripts
  incoming/       your materials and footage
  modules/        rendered modules
  ads/            assembled ads
  tests.csv       test stages and results
  changes.csv     log of every change in Meta
  brand/ ui/ music/ research/ reports/
```

## Shared engine
The video engine (`engine/`, `tools/render.py`, `tts.py`, `beats.py`, `mix.py`, `capture.py`) comes from
[claude-video-marketing-manager](https://github.com/patryk-grabowski-m/claude-video-marketing-manager); the source
commit is in `ENGINE_VERSION`. Update with `python tools/sync_engine.py <path to that repo>`.

## License
MIT. Music, fonts, footage and your product screens keep their own licenses.
