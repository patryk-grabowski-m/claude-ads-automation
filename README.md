# Claude Ads Automation

A community plugin for [Claude Code](https://claude.com/claude-code). Not made or endorsed by Anthropic.

Paid video ads for Facebook and Instagram with the **hook / meat / CTA** method popularized by Alex Hormozi
(not affiliated with or endorsed by him):

**your website, designs and materials → research and competitors' ads → 50 hooks, 3–5 meats, 1–3 CTAs → scripts
with you → generated videos or your own footage → ads assembled from modules → Meta campaigns created paused →
monitoring and recommendations.**

> **Status: early (v0.2.0).** Setup, research, ideation, scripts, production and launch work: every ad of a round is
> made, uploaded to Meta and created paused, then switched on after your OK with the amount. Monitoring and
> optimization come next; until then `meta.py insights` gives the numbers per ad.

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
Then ask Claude: **"set up ads"**, then **"research my market"**, **"write hooks"**, **"write the scripts"**,
**"make the ads"**, **"launch the round"**.

## How it works
| stage | skill | what happens |
|---|---|---|
| 0 | `setup` | workspace `ads/`, brand, offer, CTAs, spending limits, Meta account check |
| 1 | `research` | website, designs, your materials and competitors' ads → `research.md` |
| 2 | `ideate` | hooks evenly across 5 awareness levels, meats in the formats you pick (demonstration, educational, testimonial, story, faceless), CTAs; counts from the plan size → `matrix.csv` for you to edit |
| 3 | `script` | scripts for every module, refined with you |
| 4 | `produce` | generate (AI voice + product screens) or use your footage; modules → assembled ads with music and burned-in captions |
| 5 | `launch` | upload, campaign / ad set per awareness level / ads created **paused**; switched on, budget changed or paused only after your OK with the amount, within your limits |
| 6 | `monitor` *(planned)* | daily results: spend, hook rate, hold rate, CTR, cost per lead |
| 7 | `optimize` *(planned)* | what to pause, scale and rewrite; the next round; changes only after your OK |

Every round tests **all combinations** (ads = hooks × meats × CTAs), and hooks are split evenly across the five
awareness levels (unaware, problem aware, solution aware, product aware, most aware), one ad set per level. Pick a plan
size that fits your budget: **lite** 10 × 1 × 1 = 10 ads, **standard** 25 × 2 × 1 = 50, **full** 50 × 5 × 3 = 750,
**custom**, or **auto** (computed from your daily budget and CPM); see [docs/method.md](docs/method.md).

## Tools available now
```
python tools/meta.py check                 # token, permissions, ad account, pixel, Page, Instagram
python tools/meta.py insights --days 7     # per-ad results with hook rate, hold rate, CPL
python tools/adlibrary.py "keyword"        # competitors' active ads (EU/UK through the API)
python tools/matrix.py check               # hooks per awareness level, meat formats, ads in the round, test cost
python tools/matrix.py auto                # what your spending limits can test
python tools/matrix.py combos r1           # every hook × meat × CTA -> ads/ads/r1/plan.csv
python tools/vo_batch.py script --kind hook   # voice-over for many modules in one TTS request
python tools/tts.py ads/.cache/vo/batch-1.txt
python tools/vo_batch.py split ads/.cache/vo/batch-1.wav
python tools/render.py ads/modules/<id>    # a generated module (engine) in all formats
python tools/footage.py ads/incoming/clip.mp4 --id M2 --from 2 --to 28   # your footage as a module
python tools/assemble.py r1                # all ads of the round, one music bed, captions burned in
python tools/launch.py plan r1 --daily 40  # what would be created and what it can cost; no calls to Meta
python tools/launch.py create r1 --approve "<your words>"     # upload, everything PAUSED
python tools/launch.py activate r1 --approve "<your words with the amount>"
python tools/launch.py status r1           # delivery, rejected ads, spend against your limits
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
  modules/<id>/   one folder per module: voice-over, spec.js or your footage, renders
  ads/<round>/    assembled ads, plan.csv, manifest.csv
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
