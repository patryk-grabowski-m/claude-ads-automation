"""Meta Marketing API helper. This version is READ-ONLY: it checks access and reads results.
Creating and changing campaigns comes in a later version, always as PAUSED and within config.json -> limits.

  python meta.py check                     # token, scopes, ad account, page, Instagram account, pixel
  python meta.py insights --days 7         # per-ad results incl. video metrics (hook rate, hold rate, CPL)
  python meta.py get <path> [field,...]    # raw read of any object, e.g.  get act_123/campaigns name,status

The token is read from META_ACCESS_TOKEN (environment or .env) and is never printed.
"""
import argparse, json, sys, urllib.error, urllib.parse, urllib.request

import ws as W

GRAPH = "https://graph.facebook.com/{v}/{path}"
VIDEO_FIELDS = ["video_p25_watched_actions", "video_p50_watched_actions", "video_p75_watched_actions",
                "video_p100_watched_actions", "video_thruplay_watched_actions", "video_play_actions"]
INSIGHT_FIELDS = ["ad_id", "ad_name", "spend", "impressions", "reach", "clicks", "inline_link_clicks", "ctr",
                  "cpc", "actions", "cost_per_action_type"] + VIDEO_FIELDS


class MetaError(RuntimeError):
    pass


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

    def _open(self, url):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try: err = json.loads(e.read().decode("utf-8")).get("error", {})
            except Exception: err = {}
            msg = err.get("message") or str(e)
            if self.token in msg: msg = msg.replace(self.token, "<token>")
            raise MetaError(f"Graph API {e.code} (code {err.get('code')}, subcode {err.get('error_subcode')}): {msg}")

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
    rows = []
    for r in m.pages(f"{act}/insights", **params):
        imp = float(r.get("impressions", 0) or 0)
        acts = r.get("actions", [])
        v3 = action_value(acts, "video_view")                      # 3-second video views
        thru = action_value(r.get("video_thruplay_watched_actions"), "video_view")
        leads = sum(action_value(acts, k) for k in ["lead", "offsite_conversion.fb_pixel_lead", *lead_events,
                                                   *[f"offsite_conversion.fb_pixel_custom.{e}" for e in lead_events]])
        spend = float(r.get("spend", 0) or 0)
        rows.append({
            "ad_name": r.get("ad_name"), "ad_id": r.get("ad_id"), "spend": spend, "impressions": int(imp),
            "views_3s": int(v3), "thruplays": int(thru), "clicks": int(float(r.get("inline_link_clicks", 0) or 0)),
            "leads": leads,
            "hook_rate": round(v3 / imp, 4) if imp else None,
            "hold_rate": round(thru / v3, 4) if v3 else None,
            "ctr": float(r.get("ctr", 0) or 0) / 100,
            "cpl": round(spend / leads, 2) if leads else None,
        })
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    if not rows: print("(no ads with delivery in this period)", file=sys.stderr)
    return rows


def main():
    ap = argparse.ArgumentParser(description="Meta Marketing API (read-only)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("insights"); p.add_argument("--days", type=int, default=7)
    p = sub.add_parser("get"); p.add_argument("path"); p.add_argument("fields", nargs="?")
    a = ap.parse_args()
    m = Meta()
    try:
        if a.cmd == "check": sys.exit(0 if check(m) else 1)
        if a.cmd == "insights": insights(m, a.days)
        if a.cmd == "get": print(json.dumps(m.get(a.path, fields=a.fields), ensure_ascii=False, indent=1))
    except MetaError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
