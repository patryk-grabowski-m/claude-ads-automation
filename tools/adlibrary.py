"""Competitors' ads from the Meta Ad Library API (read-only).

  python adlibrary.py "competitor name or keyword" [--country PL DE] [--all] [--min-days 30]   # search by text
  python adlibrary.py --page 123456789 [--country PL]                         # one advertiser's page ID
  python adlibrary.py --probe                                                 # does the API return commercial ads here?
  python adlibrary.py --web "competitor" --country US                         # Ad Library website link (no token)

Saves raw results to <workspace>/research/adlibrary-<slug>.json and prints a short summary (advertiser, ad id, start
date, how long it has been running, ad text, platforms), longest-running first. An ad that has run for weeks is
probably paying for itself: those are the ones worth studying (--min-days hides the younger ones in the summary).
--web prints the Ad Library website address for a search: the website shows commercial ads from every country
(the US included), which the API does not; open it in a browser and study the long-running video ads there.

Token: META_AD_LIBRARY_TOKEN, else META_ACCESS_TOKEN (environment or .env). The Ad Library API needs a Meta
developer account with confirmed identity (docs/meta-setup.md). Outside the EU and the UK the API only returns ads
about social issues, elections or politics; for other ads use the Ad Library website.
"""
import argparse, datetime as dt, json, re, sys, urllib.parse

import ws as W
from meta import Meta, MetaError

FIELDS = ["id", "page_id", "page_name", "ad_creation_time", "ad_delivery_start_time", "ad_delivery_stop_time",
          "ad_creative_bodies", "ad_creative_link_titles", "ad_creative_link_descriptions", "ad_creative_link_captions",
          "ad_snapshot_url", "publisher_platforms", "languages", "eu_total_reach"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "ads"


def search(m, terms=None, page=None, country="PL", active=True, limit=200):
    params = dict(ad_reached_countries=json.dumps([country]), ad_type="ALL",
                  ad_active_status="ACTIVE" if active else "ALL", fields=FIELDS, limit=min(limit, 100))
    if terms: params["search_terms"] = terms
    if page: params["search_page_ids"] = json.dumps([str(page)])
    out = []
    for ad in m.pages("ads_archive", **params):
        out.append(ad)
        if len(out) >= limit: break
    return out


def days_running(ad):
    start = ad.get("ad_delivery_start_time")
    if not start: return None
    stop = ad.get("ad_delivery_stop_time")
    end = dt.date.fromisoformat(stop[:10]) if stop else dt.date.today()
    return (end - dt.date.fromisoformat(start[:10])).days


def summary(ads, min_days=0):
    ads = sorted(ads, key=lambda a: days_running(a) or 0, reverse=True)
    shown = [a for a in ads if (days_running(a) or 0) >= min_days]
    for a in shown:
        body = " | ".join(a.get("ad_creative_bodies") or [])[:160].replace("\n", " ")
        print(f"- {a.get('page_name')}  ·  id {a.get('id')}  ·  {days_running(a)} d  ·  since "
              f"{str(a.get('ad_delivery_start_time'))[:10]}  ·  {','.join(a.get('countries') or [])}  ·  "
              f"{','.join(a.get('publisher_platforms') or [])}\n    {body}")
    if min_days and len(shown) < len(ads): print(f"({len(ads) - len(shown)} ads running under {min_days} days not shown)")


def web_url(terms=None, page=None, country="ALL"):
    """The public Ad Library website for a search: active ads, all types, videos only, most impressions first."""
    q = {"active_status": "active", "ad_type": "all", "country": country, "media_type": "video",
         "sort_data[direction]": "desc", "sort_data[mode]": "total_impressions"}
    if page: q.update(view_all_page_id=str(page), search_type="page")
    else: q.update(q=terms or "", search_type="keyword_unordered")
    return "https://www.facebook.com/ads/library/?" + urllib.parse.urlencode(q)


def main():
    ap = argparse.ArgumentParser(description="Meta Ad Library (read-only)")
    ap.add_argument("terms", nargs="?")
    ap.add_argument("--page")
    ap.add_argument("--country", nargs="+", help="countries the ads reached, e.g. PL DE (API: EU and UK only)")
    ap.add_argument("--min-days", type=int, default=0, help="summary shows only ads running at least this long")
    ap.add_argument("--web", action="store_true", help="print the Ad Library website link instead (any country, no token)")
    ap.add_argument("--all", action="store_true", help="include inactive ads")
    ap.add_argument("--limit", type=int, default=200)
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    if a.web:
        if not (a.terms or a.page): ap.error("give search terms or --page")
        for c in a.country or ["ALL"]: print(web_url(a.terms, a.page, c.upper()))
        return
    m = Meta(token_names=("META_AD_LIBRARY_TOKEN", "META_ACCESS_TOKEN"))
    countries = [c.upper() for c in a.country or (W.config(m.ws).get("meta", {}).get("countries") or ["PL"])[:1]]
    country = countries[0]
    try:
        if a.probe:
            # a common commercial word: if only political/issue ads come back, commercial ads are not available here
            ads = search(m, terms="software", country=country, limit=25)
            print(f"{len(ads)} active ads for 'software' reaching {country}.")
            summary(ads[:10])
            print("Commercial ads are available through the API for this country." if ads else
                  "Nothing returned: use the Ad Library website for this country, or check the token (identity confirmed?).")
            return
        if not (a.terms or a.page): ap.error("give search terms or --page")
        ads, seen = [], {}
        for c in countries:       # one search per country, merged; each ad lists the countries it was found in
            for ad in search(m, a.terms, a.page, c, not a.all, a.limit):
                if ad["id"] in seen: seen[ad["id"]]["countries"].append(c); continue
                ad["countries"] = [c]; seen[ad["id"]] = ad; ads.append(ad)
    except MetaError as e:
        sys.exit(str(e))
    out = m.ws / "research" / f"adlibrary-{slug(a.terms or a.page)}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"query": {"terms": a.terms, "page": a.page, "countries": countries,
                                         "fetched": dt.datetime.now().isoformat(timespec="seconds")},
                               "ads": ads}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(ads)} ads -> {out}")
    summary(ads, a.min_days)


if __name__ == "__main__":
    main()
