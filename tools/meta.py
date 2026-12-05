"""Meta Marketing API helper: access check, reads, and the low-level writes used by launch.py.
This file never switches anything on by itself: Meta.post refuses status ACTIVE and any budget unless the caller
passes spend=True, which only launch.py does after the limits check and the user's quoted approval.

  python meta.py check                     # token, scopes, ad account, page, Instagram account, pixel
  python meta.py insights --days 7         # per-ad results incl. video metrics (hook rate, hold rate, CPL)
  python meta.py top --by hook_rate --n 10 [--download]   # the account's best past ads, for research
  python meta.py get <path> [field,...]    # raw read of any object, e.g.  get act_123/campaigns name,status

The token is read from META_ACCESS_TOKEN (environment or .env) and is never printed.
"""
import argparse, json, mimetypes, pathlib, sys, time, uuid, urllib.error, urllib.parse, urllib.request

import ws as W

GRAPH = "https://graph.facebook.com/{v}/{path}"
VIDEO_FIELDS = ["video_p25_watched_actions", "video_p50_watched_actions", "video_p75_watched_actions",
                "video_p100_watched_actions", "video_thruplay_watched_actions", "video_play_actions"]
INSIGHT_FIELDS = ["ad_id", "ad_name", "spend", "impressions", "reach", "clicks", "inline_link_clicks", "ctr",
                  "cpc", "actions", "cost_per_action_type"] + VIDEO_FIELDS


RETRY_CODES = {1, 2, 4, 17, 32, 341, 613, 80000, 80003, 80004}   # transient errors and rate limits
SPEND_FIELDS = {"daily_budget", "lifetime_budget", "spend_cap", "bid_amount"}


class MetaError(RuntimeError):
    def __init__(self, msg, code=None, subcode=None):
        super().__init__(msg); self.code, self.subcode = code, subcode


class Meta:
    def __init__(self, ws=None, token_names=("META_ACCESS_TOKEN",)):
        self.ws = ws or W.find_ws()
        self.cfg = W.config(self.ws).get("meta", {})
        self.version = self.cfg.get("api_version") or "v24.0"
        self.token = next((t for t in (W.env(n, self.ws) for n in token_names) if t), None)
        if not self.token:
            sys.exit(f"No {' or '.join(token_names)} in the environment or .env. See docs/meta-setup.md.")

    def get(self, path, **params):
        params = {k: (",".join(v) if isinstance(v, (list, tuple)) else v) for k, v in params.items() if v is not None}
        params["access_token"] = self.token
        url = GRAPH.format(v=self.version, path=path.lstrip("/")) + "?" + urllib.parse.urlencode(params)
        return self._open(url)

    def post(self, path, spend=False, **params):
        """Create or change an object. Anything that can spend money needs spend=True (launch.py only)."""
        if not spend and (str(params.get("status", "")).upper() == "ACTIVE" or SPEND_FIELDS & set(params)):
            raise MetaError(f"refused: {path} would switch on delivery or set a budget without the spend check")
        body = {k: (json.dumps(v) if isinstance(v, (dict, list)) else str(v).lower() if isinstance(v, bool) else v)
                for k, v in params.items() if v is not None}
        body["access_token"] = self.token
        url = GRAPH.format(v=self.version, path=path.lstrip("/"))
        return self._open(urllib.request.Request(url, data=urllib.parse.urlencode(body).encode("utf-8"), method="POST"))

    def upload_video(self, act, file, name):
        """Upload a video file to the ad account's library; returns the video id."""
        file = pathlib.Path(file)
        boundary = uuid.uuid4().hex
        nl = chr(13) + chr(10)
        parts = [f'--{boundary}{nl}Content-Disposition: form-data; name="{k}"{nl}{nl}{v}{nl}'.encode("utf-8")
                 for k, v in {"name": name, "title": name, "access_token": self.token}.items()]
        ctype = mimetypes.guess_type(file.name)[0] or "video/mp4"
        head = f'--{boundary}{nl}Content-Disposition: form-data; name="source"; filename="{file.name}"{nl}Content-Type: {ctype}{nl}{nl}'
        parts.append(head.encode("utf-8") + file.read_bytes() + nl.encode())
        parts.append(f"--{boundary}--{nl}".encode("utf-8"))
        url = GRAPH.format(v=self.version, path=f"{act}/advideos").replace("graph.facebook", "graph-video.facebook")
        req = urllib.request.Request(url, data=b"".join(parts), method="POST",
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        return self._open(req, timeout=600)["id"]

    def _open(self, req, timeout=60, tries=5):
        for i in range(tries):
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                try: err = json.loads(e.read().decode("utf-8")).get("error", {})
                except Exception: err = {}
                msg = err.get("error_user_msg") or err.get("message") or str(e)
                if self.token in msg: msg = msg.replace(self.token, "<token>")
                if err.get("code") in RETRY_CODES and i < tries - 1:
                    time.sleep(min(60, 5 * 2 ** i)); continue
                raise MetaError(f"Graph API {e.code} (code {err.get('code')}, subcode {err.get('error_subcode')}): {msg}",
                                err.get("code"), err.get("error_subcode"))
            except urllib.error.URLError as e:
                if i < tries - 1: time.sleep(5 * 2 ** i); continue
                raise MetaError(f"network: {e.reason}")

    def pages(self, path, **params):
        """All rows of a paged edge."""
        res = self.get(path, **params)
        while True:
            yield from res.get("data", [])
            nxt = res.get("paging", {}).get("next")
            if not nxt: break
            res = self._open(nxt)

    def act(self):
        a = str(self.cfg.get("ad_account_id") or "").strip()
        if not a: return None
        return a if a.startswith("act_") else "act_" + a


def action_value(rows, kind):
    for r in rows or []:
        if r.get("action_type") == kind: return float(r.get("value", 0))
    return 0.0


def check(m):
    ok = True
    def line(good, label, text):
        nonlocal ok
        ok = ok and good
        print(f"{'OK ' if good else 'NO '} {label}: {text}")

    try:
        me = m.get("me", fields="id,name")
        line(True, "token", f"works, belongs to {me.get('name')} ({me.get('id')})")
    except MetaError as e:
        line(False, "token", e); return False
    try:
        dbg = m.get("debug_token", input_token=m.token).get("data", {})
        scopes = set(dbg.get("scopes", []))
        need = {"ads_management", "ads_read"}
        line(need <= scopes, "permissions", ", ".join(sorted(scopes)) or "(none listed)")
        exp = dbg.get("expires_at")
        print(f"    token expires: {'never' if not exp else exp}")
    except MetaError as e:
        line(False, "permissions", e)

    act = m.act()
    if not act:
        line(False, "ad account", "config.json -> meta.ad_account_id is empty")
        try:
            accts = list(m.pages("me/adaccounts", fields="id,name,currency,account_status", limit=50))
            for a in accts: print(f"    available: {a['id']}  {a.get('name')}  {a.get('currency')}  status {a.get('account_status')}")
        except MetaError as e:
            print(f"    could not list ad accounts: {e}")
    else:
        try:
            a = m.get(act, fields="name,currency,account_status,disable_reason,amount_spent,spend_cap,timezone_name")
            status = {1: "active", 2: "disabled", 3: "unsettled", 7: "pending review", 9: "in grace period",
                      100: "pending closure", 101: "closed"}.get(a.get("account_status"), a.get("account_status"))
            line(a.get("account_status") == 1, "ad account",
                 f"{a.get('name')} ({act}), {a.get('currency')}, {status}, timezone {a.get('timezone_name')}")
            cur = W.config(m.ws).get("limits", {}).get("currency")
            if cur and cur != a.get("currency"):
                line(False, "currency", f"config.json limits.currency is {cur}, the account uses {a.get('currency')}")
            try:
                px = list(m.pages(f"{act}/adspixels", fields="id,name,last_fired_time", limit=25))
                want = str(m.cfg.get("pixel_id") or "")
                for p in px: print(f"    pixel: {p['id']}  {p.get('name')}  last fired {p.get('last_fired_time', 'never')}")
                line(bool(px) and (not want or any(p["id"] == want for p in px)), "pixel",
                     f"{len(px)} on the account" + (f", config pixel_id {want}" if want else ", config pixel_id empty"))
            except MetaError as e:
                line(False, "pixel", e)
        except MetaError as e:
            line(False, "ad account", e)

    page = m.cfg.get("page_id")
    if page:
        try: line(True, "page", m.get(str(page), fields="name").get("name"))
        except MetaError as e: line(False, "page", e)
    else:
        line(False, "page", "config.json -> meta.page_id is empty")
    ig = m.cfg.get("instagram_user_id")
    if ig:
        try: line(True, "instagram", "@" + str(m.get(str(ig), fields="username").get("username")))
        except MetaError as e: line(False, "instagram", e)
    else:
        line(False, "instagram", "config.json -> meta.instagram_user_id is empty (ads then run only on Facebook placements)")
    print("\nAll set for reading results." if ok else "\nFix the NO lines (docs/meta-setup.md).")
    return ok


def ad_row(r, lead_events):
    """One insights row -> spend, impressions, 3-second views, ThruPlays, clicks, leads and the rates."""
    imp = float(r.get("impressions", 0) or 0)
    acts = r.get("actions", [])
    v3 = action_value(acts, "video_view")                      # 3-second video views
    thru = action_value(r.get("video_thruplay_watched_actions"), "video_view")
    leads = sum(action_value(acts, k) for k in ["lead", "offsite_conversion.fb_pixel_lead", *lead_events,
                                               *[f"offsite_conversion.fb_pixel_custom.{e}" for e in lead_events]])
    spend = float(r.get("spend", 0) or 0)
    return {
        "ad_name": r.get("ad_name"), "ad_id": r.get("ad_id"), "spend": spend, "impressions": int(imp),
        "views_3s": int(v3), "thruplays": int(thru), "clicks": int(float(r.get("inline_link_clicks", 0) or 0)),
        "leads": leads,
        "hook_rate": round(v3 / imp, 4) if imp else None,
        "hold_rate": round(thru / v3, 4) if v3 else None,
        "ctr": float(r.get("ctr", 0) or 0) / 100,
        "cpl": round(spend / leads, 2) if leads else None,
    }


def insights(m, days):
    act = m.act()
    if not act: sys.exit("config.json -> meta.ad_account_id is empty")
    preset = {1: "yesterday", 7: "last_7d", 14: "last_14d", 28: "last_28d", 30: "last_30d", 90: "last_90d"}.get(days)
    params = dict(level="ad", fields=INSIGHT_FIELDS, limit=200)
    if preset: params["date_preset"] = preset
    else:
        import datetime as dt
        today = dt.date.today()
        params["time_range"] = json.dumps({"since": str(today - dt.timedelta(days=days)), "until": str(today)})
    lead_events = W.config(m.ws).get("goals", {}).get("events", [])
    rows = [ad_row(r, lead_events) for r in m.pages(f"{act}/insights", **params)]
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    if not rows: print("(no ads with delivery in this period)", file=sys.stderr)
    return rows


TOP_KEYS = {"hook_rate": True, "hold_rate": True, "ctr": True, "cpl": False}   # True = higher is better


def top(m, by, n, min_imp, download):
    """The account's best past ads (all campaigns, all time) with their copy, for research: what already works."""
    act = m.act()
    if not act: sys.exit("config.json -> meta.ad_account_id is empty")
    lead_events = W.config(m.ws).get("goals", {}).get("events", [])
    rows = [ad_row(r, lead_events) for r in m.pages(f"{act}/insights", level="ad", fields=INSIGHT_FIELDS,
                                                       date_preset="maximum", limit=200)]
    have = [r for r in rows if r["impressions"] >= min_imp]
    if not have:
        print(f"No past ads with at least {min_imp} impressions in {act}: nothing of our own to learn from yet. "
              "Research then relies on competitors (and on the user's ads from other channels in incoming/own-ads/).")
        return []
    # rank by the chosen metric; every ad also gets its rank on each metric, so a hook that stops people but
    # never converts is visible as such
    for k, high in TOP_KEYS.items():
        vals = sorted([r for r in have if r[k] is not None], key=lambda r: r[k], reverse=high)
        for i, r in enumerate(vals, 1): r[f"rank_{k}"] = f"{i}/{len(vals)}"
    best = sorted([r for r in have if r[by] is not None], key=lambda r: r[by], reverse=TOP_KEYS[by])[:n]
    out_dir = m.ws / "research" / "own-ads"
    out_dir.mkdir(parents=True, exist_ok=True)
    for r in best:
        try:
            ad = m.get(r["ad_id"], fields="name,created_time,effective_status,preview_shareable_link,"
                                          "creative{title,body,video_id,thumbnail_url,object_story_spec,asset_feed_spec}")
        except MetaError as e:
            r["error"] = str(e); continue
        cr = ad.get("creative") or {}
        vd = (cr.get("object_story_spec") or {}).get("video_data") or {}
        feed = cr.get("asset_feed_spec") or {}
        r.update(created=str(ad.get("created_time", ""))[:10], status=ad.get("effective_status"),
                 preview=ad.get("preview_shareable_link"),
                 primary_text=cr.get("body") or vd.get("message") or " | ".join(b.get("text", "") for b in feed.get("bodies", [])),
                 headline=cr.get("title") or vd.get("title") or " | ".join(t.get("text", "") for t in feed.get("titles", [])),
                 video_id=cr.get("video_id") or vd.get("video_id")
                 or next((v.get("video_id") for v in feed.get("videos", [])), None),
                 thumbnail=cr.get("thumbnail_url"))
        if download and r.get("video_id"):
            try:
                src = m.get(str(r["video_id"]), fields="source").get("source")
                if src:
                    f = out_dir / f"{r['ad_id']}.mp4"
                    with urllib.request.urlopen(src, timeout=300) as resp: f.write_bytes(resp.read())
                    r["video_file"] = str(f)
            except (MetaError, urllib.error.URLError, OSError) as e:
                r["video_error"] = str(e)[:200]
    (out_dir / "top.json").write_text(json.dumps({"by": by, "min_impressions": min_imp, "ads_with_data": len(have),
                                                 "best": best}, ensure_ascii=False, indent=1), encoding="utf-8")
    for i, r in enumerate(best, 1):
        rates = "  ".join(f"{k} {r[k]:.2%}" if k != "cpl" else f"cpl {r[k]}" for k in TOP_KEYS if r.get(k) is not None)
        print(f"{i:2d}. {r['ad_name']}  ({r['impressions']} impr., spend {r['spend']:.2f})  {rates}")
        if r.get("headline") or r.get("primary_text"):
            print(f"    {(r.get('headline') or '')[:60]!r} / {(r.get('primary_text') or '')[:120]!r}")
        if r.get("video_file"): print(f"    video: {r['video_file']}  (python teardown.py \"{r['video_file']}\")")
    print(f"-> {out_dir / 'top.json'}  ({len(have)} ads with at least {min_imp} impressions)")
    return best


def main():
    ap = argparse.ArgumentParser(description="Meta Marketing API: check and read (writes: launch.py)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("insights"); p.add_argument("--days", type=int, default=7)
    p = sub.add_parser("top", help="best past ads of the account (all time), with their copy and videos")
    p.add_argument("--by", choices=list(TOP_KEYS), default="hook_rate")
    p.add_argument("--n", type=int, default=10)
    p.add_argument("--min-impressions", type=int, default=1000)
    p.add_argument("--download", action="store_true", help="save the videos to research/own-ads/ for teardown.py")
    p = sub.add_parser("get"); p.add_argument("path"); p.add_argument("fields", nargs="?")
    a = ap.parse_args()
    m = Meta()
    try:
        if a.cmd == "check": sys.exit(0 if check(m) else 1)
        if a.cmd == "insights": insights(m, a.days)
        if a.cmd == "top": top(m, a.by, a.n, a.min_impressions, a.download)
        if a.cmd == "get": print(json.dumps(m.get(a.path, fields=a.fields), ensure_ascii=False, indent=1))
    except MetaError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
