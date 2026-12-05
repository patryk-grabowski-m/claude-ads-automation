# Research

Filled by the `research` skill from the website, designs, materials in `incoming/` and competitors' ads
(`research/` holds the raw Ad Library data). Every claim has a source. The user reviews this file before ideation.

## Offer
- What we sell, to whom, the next step (demo, trial, purchase) and what it costs the customer:

## Audience
| segment | who they are | situation that makes them look for this | how they describe the problem (their words) |
|---|---|---|---|

## Problems and desires
- Problems (with the cost of doing nothing):
- Desired result (what life looks like after):
- Time and effort they expect it to take:

## Objections
| objection | answer we can show (screen, feature, guarantee) | source |
|---|---|---|

## Proof we can use
Only facts that are visible on the site or in the designs, or approved by the user (`config.json` -> `approved_facts`).
No invented numbers, reviews or testimonials.

## Our ads (what already worked)
From `research/own-ads/top.json` (`meta.py top`), winners of earlier rounds (`tests.csv`) and the user's ads from other
channels in `incoming/own-ads/`. Empty when the user has no ads yet: then the proven patterns come from competitors.
| ad | impressions | hook rate | hold rate | CTR | CPL | hook (first 3 s) | meat format and angle | source |
|---|---|---|---|---|---|---|---|---|

## Competitors
Local market (the country we advertise in) and abroad (bigger markets in the same category, usually the US, the UK,
Germany), so we see what is proven at home and what has not reached our market yet.
| competitor | market | ads running (count, longest in days) | main angles | hooks they repeat | meat formats | CTA and offer | source |
|---|---|---|---|---|---|---|---|

## Proven patterns
What already works, from our best ads and competitors' long-running ads (running 30+ days, or several variants of
the same idea). Ideation builds most hooks and meats on these (`matrix.csv -> inspired_by`). A pattern is the idea
and the structure, never someone's words or footage.
| id | kind (hook / meat / CTA) | pattern in one line | example (ad, market, days running or our numbers) | awareness | type or format | source |
|---|---|---|---|---|---|---|

## Gaps
- Angles and promises nobody in the market uses yet:
- Angles everyone uses (we need a different way in):
