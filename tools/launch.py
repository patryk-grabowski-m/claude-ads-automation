"""Launch a round on Meta: plan -> create (everything PAUSED) -> activate; then budget, pause, status.

  python launch.py plan r1 --daily 50                   # summary and checks, no calls to Meta -> ads/r1/launch-plan.json
  python launch.py create r1 --approve "<user's words>" # uploads the videos, creates campaign, ad sets, ads: all PAUSED
  python launch.py activate r1 --approve "<user's words with the amount>"
  python launch.py budget r1 --daily 40 --approve "<user's words with the amount>"
  python launch.py pause r1 [--ads <name> ...] [--adsets <name> ...] --approve "<user's words>"
  python launch.py status r1                            # delivery, review problems, spend against the limits

--dry-run (create, activate, budget, pause): nothing is sent to Meta; fake ids; files get a .dry suffix.

Money rules, enforced here and not only in the skill:
- Nothing is created active. Every ad set budget and every switch-on needs --approve with the user's own words, and
  for activate / budget / create those words must contain the daily amount.
- config.json -> limits: max_daily_budget (all active rounds together) and max_total_spend (spend of all rounds so
  far + daily x remaining test days) must not be exceeded; 0 = nothing can be switched on.
- Ad sets get an end time (test_days) when they are switched on, so a forgotten test stops by itself.
- Every change is a row in changes.csv (before, after, the user's quote); tests.csv gets the Meta ids.
"""
import argparse, csv, datetime as dt, json, math, re, sys, time

import ws as W
from meta import Meta, MetaError, SPEND_FIELDS

LEVELS = ["UN", "PA", "SA", "PR", "MA"]
EU = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
NO_DECIMALS = set("CLP COP CRC HUF ISK IDR JPY KRW PYG TWD VND".split())   # Meta budgets in whole units
BUTTONS = set("LEARN_MORE SIGN_UP BOOK_NOW CONTACT_US GET_QUOTE APPLY_NOW DOWNLOAD SUBSCRIBE GET_OFFER SHOP_NOW "
              "ORDER_NOW REQUEST_TIME GET_STARTED SEE_MORE".split())
GOALS = {  # objective -> (optimization_goal, needs a pixel, default event)
    "OUTCOME_LEADS": ("OFFSITE_CONVERSIONS", True, "LEAD"),
    "OUTCOME_SALES": ("OFFSITE_CONVERSIONS", True, "PURCHASE"),
    "OUTCOME_TRAFFIC": ("LANDING_PAGE_VIEWS", False, None),
}
CHANGES = ["time", "action", "object_type", "object_id", "field", "before", "after", "approved_by", "approval_quote"]
TESTS = ["round", "ad_name", "persona", "awareness", "hook", "meat", "cta", "format", "meta_adset_id", "meta_ad_id", "status",
         "spend", "impressions", "views_3s", "thruplays", "clicks", "leads", "hook_rate", "hold_rate", "ctr", "cpl",
         "conclusion"]


# ---------------------------------------------------------------- files

class Files:
    def __init__(self, ws, rnd, dry):
        self.ws, self.rnd, self.dry = ws, rnd, dry
        self.dir = ws / "ads" / rnd
        sfx = ".dry" if dry else ""
        self.state = self.dir / f"launch{sfx}.json"
        self.plan = self.dir / "launch-plan.json"
        self.changes = (self.dir / "changes.dry.csv") if dry else ws / "changes.csv"
        self.tests = (self.dir / "tests.dry.csv") if dry else ws / "tests.csv"

    def load(self):
        return json.loads(self.state.read_text(encoding="utf-8")) if self.state.exists() else None

    def save(self, st):
        self.state.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")

    def log(self, action, otype, oid, field="", before="", after="", quote=""):
        new = not self.changes.exists() or not self.changes.read_text(encoding="utf-8").strip()
        with self.changes.open("a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CHANGES)
            if new: w.writeheader()
            w.writerow({"time": dt.datetime.now().isoformat(timespec="seconds"), "action": action, "object_type": otype,
                        "object_id": oid, "field": field, "before": before, "after": after,
                        "approved_by": "user" if quote else "", "approval_quote": quote})

    def tests_upsert(self, rows):
        old = list(csv.DictReader(self.tests.open(encoding="utf-8", newline=""))) if self.tests.exists() else []
        idx = {(r.get("round"), r.get("ad_name")): r for r in old}
        for r in rows:
            k = (r["round"], r["ad_name"])
            if k in idx: idx[k].update(r)
            else: old.append({**{f: "" for f in TESTS}, **r}); idx[k] = old[-1]
        with self.tests.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=TESTS, extrasaction="ignore"); w.writeheader(); w.writerows(old)


# ---------------------------------------------------------------- plan

def minor(amount, currency):
    return int(math.floor(amount * (1 if currency in NO_DECIMALS else 100) + 1e-6))


def from_minor(v, currency):
    return v / (1 if currency in NO_DECIMALS else 100)


def money(v, cur):
    return f"{v:,.2f} {cur}".replace(",", " ")


def other_rounds(ws, rnd, dry):
    """Launch states of the other rounds (to add up their daily budgets and spend)."""
    sfx = ".dry" if dry else ""
    out = []
    for f in (ws / "ads").glob(f"*/launch{sfx}.json"):
        if f.parent.name == rnd: continue
        try: out.append(json.loads(f.read_text(encoding="utf-8")))
        except Exception: pass
    return out


def adset_key(cfg, rows):
    """persona when the hooks have personas (launch.adset_by "persona", the default), else awareness."""
    want = (cfg.get("launch", {}).get("adset_by") or "persona").lower()
    if want == "persona" and all(r.get("persona") for r in rows): return "persona"
    return "awareness"


def build_plan(ws, cfg, rnd, daily):
    """Everything launch needs, computed offline from config.json, plan.csv and the assembled files."""
    errors, warns = [], []
    meta, lim, plan_cfg = cfg.get("meta", {}), cfg.get("limits", {}), cfg.get("plan", {})
    cur = lim.get("currency") or "USD"
    d = ws / "ads" / rnd
    plan_csv = d / "plan.csv"
    if not plan_csv.exists(): sys.exit(f"No {plan_csv}: run  python matrix.py combos {rnd}  and assemble.py first")
    rows = list(csv.DictReader(plan_csv.open(encoding="utf-8", newline="")))
    missing = [r["ad_name"] for r in rows if not (d / f"{r['ad_name']}.mp4").exists()]
    if missing: errors.append(f"{len(missing)} ad files not assembled yet, e.g. {missing[0]}.mp4 (run assemble.py {rnd})")

    # ad sets: one per persona (or per awareness level), split into chunks of max_ads_per_adset
    per = int(cfg.get("launch", {}).get("max_ads_per_adset") or 50)
    by = adset_key(cfg, rows)
    groups = list(dict.fromkeys(r[by] for r in rows))
    if by == "awareness": groups = [lv for lv in LEVELS if lv in groups] + sorted(set(groups) - set(LEVELS))
    adsets = []
    for g in groups:
        names = [r["ad_name"] for r in rows if r[by] == g]
        n = math.ceil(len(names) / per)
        size = math.ceil(len(names) / n)            # even chunks: 60 ads -> 30 + 30, not 50 + 10
        for i in range(n):
            adsets.append({"name": f"{rnd}_{g}" + (f"_{i + 1}" if n > 1 else ""), "group": g, "chunks": n,
                           "ads": names[i * size:(i + 1) * size]})
    # equal budget per persona (or level), split equally inside it
    if daily <= 0: errors.append("--daily must be above 0")
    per_group = daily / max(1, len(groups))
    for a in adsets:
        a["daily_minor"] = minor(per_group / a["chunks"], cur)
        a["daily"] = from_minor(a["daily_minor"], cur)
    total = round(sum(a["daily"] for a in adsets), 2)
    small = [a for a in adsets if a["daily"] < 1]
    if small: errors.append(f"ad set {small[0]['name']} would get {money(small[0]['daily'], cur)} a day: raise --daily "
                            "or test fewer ads (Meta has a minimum daily budget per ad set, often a few units)")
    elif min(a["daily"] for a in adsets) < 5:
        warns.append("some ad sets get under 5 a day: Meta may refuse that budget for conversion optimisation")

    days = int(plan_cfg.get("test_days") or 0)
    if days < 2: errors.append("plan.test_days must be 2 or more (a daily budget needs more than 24 h)")
    max_daily, max_total = float(lim.get("max_daily_budget") or 0), float(lim.get("max_total_spend") or 0)
    if max_daily <= 0 or max_total <= 0:
        errors.append("config.json -> limits.max_daily_budget and max_total_spend are 0: the user sets them first")
    others = [o for o in other_rounds(ws, rnd, False) if o.get("active")]
    others_daily = sum(float(o.get("daily") or 0) for o in others)
    if max_daily > 0 and total + others_daily > max_daily:
        errors.append(f"daily {money(total, cur)}" + (f" + {money(others_daily, cur)} of active rounds" if others_daily else "")
                      + f" is above limits.max_daily_budget {money(max_daily, cur)}")
    if max_total > 0 and total * days > max_total:
        errors.append(f"{money(total, cur)} x {days} days = {money(total * days, cur)} is above limits.max_total_spend "
                      f"{money(max_total, cur)}")

    # Meta settings
    obj = meta.get("objective") or "OUTCOME_LEADS"
    if obj not in GOALS: errors.append(f"meta.objective {obj}: supported {', '.join(GOALS)}")
    goal, needs_pixel, ev = GOALS.get(obj, ("", False, None))
    goal = meta.get("optimization_goal") or goal
    promoted = None
    if needs_pixel:
        if not meta.get("pixel_id"): errors.append("meta.pixel_id is empty (needed to optimise for leads or sales)")
        promoted = {"pixel_id": str(meta.get("pixel_id"))}
        if meta.get("custom_conversion_id"):
            promoted.update(custom_event_type="OTHER", custom_conversion_id=str(meta["custom_conversion_id"]))
        else:
            promoted["custom_event_type"] = (meta.get("optimization_event") or ev).upper()
    for k in ("ad_account_id", "page_id"):
        if not meta.get(k): errors.append(f"meta.{k} is empty")
    if not meta.get("instagram_user_id"): warns.append("meta.instagram_user_id is empty: Instagram placements use the Page")
    countries = [c.upper() for c in meta.get("countries") or []]
    targeting = dict(meta.get("targeting") or {})
    if not targeting:
        if not countries: errors.append("meta.countries is empty")
        targeting = {"geo_locations": {"countries": countries}, "age_min": int(meta.get("age_min") or 18)}
        if meta.get("advantage_audience") is not None:
            targeting["targeting_automation"] = {"advantage_audience": int(meta["advantage_audience"])}
    geo = set(c.upper() for c in targeting.get("geo_locations", {}).get("countries", []))
    if geo & EU and not (meta.get("dsa_beneficiary") and meta.get("dsa_payor")):
        errors.append("EU countries targeted: fill meta.dsa_beneficiary and meta.dsa_payor (who benefits, who pays)")

    # copy and CTA buttons
    copy = cfg.get("ad_copy", {})
    ctas = {}
    for cid in sorted({r["cta"] for r in rows}):
        link = next((m["link"] for m in csv.DictReader((ws / "matrix.csv").open(encoding="utf-8", newline=""))
                     if m["id"] == cid), None)
        c = cfg.get("cta", {}).get(link or "", {})
        button = (c.get("button") or "LEARN_MORE").upper()
        if button not in BUTTONS: warns.append(f"CTA {cid}: button {button} is not one I know; Meta may refuse it")
        ctas[cid] = {"button": button, "primary_text": c.get("primary_text") or copy.get("primary_text", ""),
                     "headline": c.get("headline") or copy.get("headline", ""),
                     "description": c.get("description") or copy.get("description", "")}
        if not ctas[cid]["primary_text"] or not ctas[cid]["headline"]:
            errors.append(f"CTA {cid}: ad_copy.primary_text and headline are empty (config.json -> ad_copy)")
    return {
        "round": rnd, "created": dt.datetime.now().isoformat(timespec="seconds"), "currency": cur,
        "daily": total, "test_days": days, "test_cost_max": round(total * days, 2),
        "campaign": {"name": cfg.get("launch", {}).get("campaign_name") or f"{rnd}_{cfg.get('utm', {}).get('utm_campaign', 'ads')}",
                     "objective": obj, "special_ad_categories": meta.get("special_ad_categories") or []},
        "adset_common": {"optimization_goal": goal, "billing_event": "IMPRESSIONS", "bid_strategy": "LOWEST_COST_WITHOUT_CAP",
                         "destination_type": "WEBSITE", "promoted_object": promoted, "targeting": targeting,
                         "dsa_beneficiary": meta.get("dsa_beneficiary") or None, "dsa_payor": meta.get("dsa_payor") or None},
        "adset_by": by,
        "adsets": [{k: a[k] for k in ("name", "group", "daily", "daily_minor", "ads")} for a in adsets],
        "ads": {r["ad_name"]: {"persona": r.get("persona", ""), **{k: r[k] for k in ("awareness", "hook", "meat", "cta", "format", "url")}}
                for r in rows},
        "ctas": ctas, "errors": errors, "warnings": warns, "ready": not errors,
    }


def print_plan(p):
    cur = p["currency"]
    print(f"Round {p['round']}: campaign \"{p['campaign']['name']}\" ({p['campaign']['objective']}, "
          f"optimised for {p['adset_common']['optimization_goal']}"
          + (f" {p['adset_common']['promoted_object'].get('custom_event_type')}" if p['adset_common']['promoted_object'] else "") + ")")
    print(f"{len(p['ads'])} ads in {len(p['adsets'])} ad sets (one per {p.get('adset_by', 'awareness')}, equal budgets), "
          "everything created PAUSED:")
    for a in p["adsets"]:
        print(f"  {a['name']:<14} {len(a['ads']):>4} ads   {money(a['daily'], cur):>14} a day")
    print(f"Daily total {money(p['daily'], cur)}; test {p['test_days']} days -> at most about {money(p['test_cost_max'], cur)} "
          "(Meta may spend up to 75% more on a single day, not more over the test)")
    for cid, c in p["ctas"].items():
        print(f"Copy for {cid}: [{c['button']}] {c['headline']!r} / {c['primary_text'][:90]!r}")
    for w in p["warnings"]: print(f"WARNING {w}")
    for e in p["errors"]: print(f"NOT READY {e}")
    print("Ready to create (paused)." if p["ready"] else "Fix the NOT READY lines, then run plan again.")


# ---------------------------------------------------------------- approval and limits

def amount_in(quote, amount):
    nums = [float(x.replace(",", ".").replace(" ", "")) for x in re.findall(r"\d[\d ]*(?:[.,]\d+)?", quote or "")]
    return any(abs(n - amount) < 0.005 for n in nums)


def need_quote(quote, amount=None):
    if not quote or len(quote.strip()) < 2: sys.exit("--approve needs the user's own words from the chat")
    if amount is not None and not amount_in(quote, amount):
        sys.exit(f"The approval must contain the daily amount ({amount:g}); ask the user to confirm it with the number.")


def spent_so_far(m, ws, rnd, dry):
    """Lifetime spend of every round's campaign (this one included)."""
    total = 0.0
    states = other_rounds(ws, rnd, dry)
    mine = Files(ws, rnd, dry).load()
    if mine: states.append(mine)
    for st in states:
        cid = (st.get("campaign") or {}).get("id")
        if not cid: continue
        for r in m.get(f"{cid}/insights", fields="spend", date_preset="maximum").get("data", []):
            total += float(r.get("spend") or 0)
    return total


def check_limits(m, cfg, ws, rnd, dry, daily, days_left):
    lim = cfg.get("limits", {}); cur = lim.get("currency") or "USD"
    max_daily, max_total = float(lim.get("max_daily_budget") or 0), float(lim.get("max_total_spend") or 0)
    if max_daily <= 0 or max_total <= 0: sys.exit("limits.max_daily_budget / max_total_spend are 0: the user sets them first")
    others = sum(float(o.get("daily") or 0) for o in other_rounds(ws, rnd, dry) if o.get("active"))
    if daily + others > max_daily:
        sys.exit(f"Refused: {money(daily, cur)} + {money(others, cur)} active elsewhere > max_daily_budget {money(max_daily, cur)}")
    spent = spent_so_far(m, ws, rnd, dry)
    if spent + daily * days_left > max_total:
        sys.exit(f"Refused: spent {money(spent, cur)} + {money(daily, cur)} x {days_left} days > max_total_spend "
                 f"{money(max_total, cur)}. Lower the budget or the days, or the user raises the limit.")
    print(f"Limits OK: {money(daily, cur)} a day (max {money(max_daily, cur)}), spent so far {money(spent, cur)}, "
          f"this test at most {money(daily * days_left, cur)} more (max total {money(max_total, cur)}).")


# ---------------------------------------------------------------- Meta stand-in for --dry-run

class DryMeta(Meta):
    """Answers like Meta would, sends nothing; every request it would send goes to requests.dry.jsonl."""
    def __init__(self, ws, log):
        self.ws = ws; self.cfg = W.config(ws).get("meta", {}); self.version = self.cfg.get("api_version") or "v24.0"
        self.token = "dry-run"; self.n = 0; self.log = log

    def _keep(self, path, params):
        with self.log.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"POST": path, **params}, ensure_ascii=False, default=str) + chr(10))

    def get(self, path, **p):
        if path.endswith("/thumbnails"): return {"data": [{"uri": "https://example.invalid/thumb.jpg", "is_preferred": True}]}
        if path.endswith("/insights"): return {"data": [{"spend": "0"}]}
        if path.startswith("act_"):
            return {"currency": W.config(self.ws).get("limits", {}).get("currency", "USD"), "account_status": 1, "name": "dry"}
        if "status" in str(p.get("fields", "")): return {"status": {"video_status": "ready"}, "effective_status": "PAUSED"}
        return {"data": []}

    def post(self, path, spend=False, **params):
        if not spend and (str(params.get("status", "")).upper() == "ACTIVE" or SPEND_FIELDS & set(params)):
            raise MetaError(f"refused: {path} without the spend check")
        self.n += 1; self._keep(path, params)
        return {"id": f"dry{self.n}", "success": True}

    def upload_video(self, act, file, name):
        self.n += 1; self._keep(f"{act}/advideos", {"source": str(file), "name": name})
        return f"dryvid{self.n}"


def connect(ws, f):
    return DryMeta(ws, f.dir / "requests.dry.jsonl") if f.dry else Meta(ws)


# ---------------------------------------------------------------- commands

def cmd_plan(ws, cfg, a):
    p = build_plan(ws, cfg, a.round, a.daily)
    f = Files(ws, a.round, False)
    f.plan.write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")
    print_plan(p)
    print(f"-> {f.plan}")
    return 0 if p["ready"] else 1


def cmd_create(ws, cfg, a):
    f = Files(ws, a.round, a.dry_run)
    if not f.plan.exists(): sys.exit(f"No {f.plan}: run  python launch.py plan {a.round} --daily <amount>  first")
    saved = json.loads(f.plan.read_text(encoding="utf-8"))
    p = build_plan(ws, cfg, a.round, saved["daily"])           # recheck with today's files and config
    if not p["ready"]: print_plan(p); sys.exit("Not ready.")
    if set(p["ads"]) != set(saved["ads"]) or p["daily"] != saved["daily"]:
        sys.exit("plan.csv or the budget changed since the plan was shown: run plan again and show it to the user")
    need_quote(a.approve, p["daily"])
    m = connect(ws, f)
    act = m.act()
    acc = m.get(act, fields="currency,account_status,name")
    if acc.get("account_status") != 1: sys.exit(f"Ad account {act} is not active (status {acc.get('account_status')})")
    if acc.get("currency") != p["currency"]:
        sys.exit(f"limits.currency is {p['currency']} but the account uses {acc.get('currency')}: fix config.json")
    st = f.load() or {"round": a.round, "plan": p["created"], "currency": p["currency"], "daily": p["daily"],
                      "test_days": p["test_days"], "active": False, "campaign": {}, "adsets": {}, "ads": {}}
    q = a.approve
    d = ws / "ads" / a.round

    # 1. videos
    todo = [n for n in p["ads"] if not st["ads"].get(n, {}).get("video_id")]
    for i, n in enumerate(todo, 1):
        vid = m.upload_video(act, d / f"{n}.mp4", n)
        st["ads"].setdefault(n, {})["video_id"] = vid; f.save(st)
        print(f"[video {i}/{len(todo)}] {n} -> {vid}", flush=True)
    # 2. wait until Meta has processed them, take the preferred thumbnail
    waiting = [n for n in p["ads"] if not st["ads"][n].get("thumb")]
    t0 = time.time()
    while waiting:
        for n in list(waiting):
            vid = st["ads"][n]["video_id"]
            s = (m.get(vid, fields="status").get("status") or {}).get("video_status")
            if s == "error": sys.exit(f"Meta could not process the video of {n} ({vid})")
            if s == "ready":
                th = m.get(f"{vid}/thumbnails", fields="uri,is_preferred").get("data", [])
                pick = next((t for t in th if t.get("is_preferred")), th[0] if th else None)
                if pick: st["ads"][n]["thumb"] = pick["uri"]; waiting.remove(n); f.save(st)
        if waiting:
            if time.time() - t0 > 1200: sys.exit(f"{len(waiting)} videos still processing after 20 min: run create again later")
            print(f"  {len(waiting)} videos processing…", flush=True); time.sleep(10)
    # 3. campaign
    if not st["campaign"].get("id"):
        c = p["campaign"]
        params = dict(name=c["name"], objective=c["objective"], status="PAUSED", buying_type="AUCTION",
                      special_ad_categories=c["special_ad_categories"], is_adset_budget_sharing_enabled=False)
        if c["special_ad_categories"]:
            params["special_ad_category_country"] = p["adset_common"]["targeting"].get("geo_locations", {}).get("countries", [])
        cid = m.post(f"{act}/campaigns", **params)["id"]
        st["campaign"] = {"id": cid, "name": c["name"], "status": "PAUSED"}; f.save(st)
        f.log("create", "campaign", cid, "status", "", "PAUSED", q)
    # 4. ad sets (paused, with the approved budget)
    common = {k: v for k, v in p["adset_common"].items() if v is not None}
    for s in p["adsets"]:
        if st["adsets"].get(s["name"], {}).get("id"): continue
        sid = m.post(f"{act}/adsets", spend=True, name=s["name"], campaign_id=st["campaign"]["id"], status="PAUSED",
                     daily_budget=s["daily_minor"], **common)["id"]
        st["adsets"][s["name"]] = {"id": sid, "group": s["group"], "daily": s["daily"], "status": "PAUSED"}; f.save(st)
        f.log("create", "adset", sid, "daily_budget", "", f"{s['daily']} {p['currency']} (PAUSED)", q)
    # 5. creatives and ads
    meta = cfg.get("meta", {})
    adset_of = {n: s["name"] for s in p["adsets"] for n in s["ads"]}
    rows = []
    for i, (n, info) in enumerate(p["ads"].items(), 1):
        ad = st["ads"][n]
        if not ad.get("creative_id"):
            c = p["ctas"][info["cta"]]
            vd = {"video_id": ad["video_id"], "image_url": ad["thumb"], "message": c["primary_text"], "title": c["headline"],
                  "call_to_action": {"type": c["button"], "value": {"link": info["url"]}}}
            if c["description"]: vd["link_description"] = c["description"]
            spec = {"page_id": str(meta["page_id"]), "video_data": vd}
            if meta.get("instagram_user_id"): spec["instagram_user_id"] = str(meta["instagram_user_id"])
            ad["creative_id"] = m.post(f"{act}/adcreatives", name=n, object_story_spec=spec)["id"]; f.save(st)
        if not ad.get("ad_id"):
            sname = adset_of[n]
            ad["ad_id"] = m.post(f"{act}/ads", name=n, adset_id=st["adsets"][sname]["id"], status="PAUSED",
                                 creative={"creative_id": ad["creative_id"]})["id"]
            ad.update(adset=sname, status="PAUSED"); f.save(st)
            f.log("create", "ad", ad["ad_id"], "status", "", "PAUSED", q)
            print(f"[ad {i}/{len(p['ads'])}] {n}", flush=True)
        rows.append({"round": a.round, "ad_name": n, "persona": info.get("persona", ""), "awareness": info["awareness"],
                     "hook": info["hook"], "meat": info["meat"],
                     "cta": info["cta"], "format": info["format"], "meta_adset_id": st["adsets"][ad["adset"]]["id"],
                     "meta_ad_id": ad["ad_id"], "status": "paused"})
    f.tests_upsert(rows)
    print(f"Created PAUSED: campaign {st['campaign']['id']}, {len(st['adsets'])} ad sets, {len(st['ads'])} ads. "
          f"Nothing spends until activate. -> {f.state}")


def set_status(m, f, otype, oid, before, after, q, spend=False, **extra):
    m.post(oid, spend=spend, status=after, **extra)
    f.log("status", otype, oid, "status", before, after, q)


def cmd_activate(ws, cfg, a):
    f = Files(ws, a.round, a.dry_run); st = f.load()
    if not st or not st["campaign"].get("id"): sys.exit("Nothing created yet: run create first")
    if any(not x.get("ad_id") for x in st["ads"].values()): sys.exit("Some ads were not created: run create again")
    need_quote(a.approve, st["daily"])
    m = connect(ws, f)
    days = int(cfg.get("plan", {}).get("test_days") or st["test_days"])
    check_limits(m, cfg, ws, a.round, a.dry_run, st["daily"], days)
    end_dt = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=days)).replace(microsecond=0)
    end = end_dt.isoformat()
    q = a.approve
    for n, ad in st["ads"].items():               # ads first, campaign last: nothing runs before all is set
        if ad.get("status") != "ACTIVE":
            set_status(m, f, "ad", ad["ad_id"], ad.get("status", "PAUSED"), "ACTIVE", q, spend=True); ad["status"] = "ACTIVE"
    for name, s in st["adsets"].items():
        m.post(s["id"], spend=True, end_time=int(end_dt.timestamp())); f.log("update", "adset", s["id"], "end_time", "", end, q)
        set_status(m, f, "adset", s["id"], s["status"], "ACTIVE", q, spend=True); s["status"] = "ACTIVE"
    set_status(m, f, "campaign", st["campaign"]["id"], st["campaign"].get("status", "PAUSED"), "ACTIVE", q, spend=True)
    st["campaign"]["status"] = "ACTIVE"; st["active"] = True; st["end_time"] = end
    st["activated"] = dt.datetime.now().isoformat(timespec="seconds"); f.save(st)
    f.tests_upsert([{"round": a.round, "ad_name": n, "status": "active"} for n in st["ads"]])
    print(f"Active: {len(st['ads'])} ads, {money(st['daily'], st['currency'])} a day, ends {end} (UTC).")


def cmd_budget(ws, cfg, a):
    f = Files(ws, a.round, a.dry_run); st = f.load()
    if not st: sys.exit("Nothing created yet")
    m = connect(ws, f)
    cur = st["currency"]
    grp = lambda s: s.get("group") or s.get("level")          # "level" in rounds launched before personas
    n_groups = len({grp(s) for s in st["adsets"].values()})
    chunks = {}
    for s in st["adsets"].values(): chunks[grp(s)] = chunks.get(grp(s), 0) + 1
    new = {k: from_minor(minor(a.daily / n_groups / chunks[grp(s)], cur), cur) for k, s in st["adsets"].items()}
    total = round(sum(new.values()), 2)
    need_quote(a.approve, a.daily)
    left = int(cfg.get("plan", {}).get("test_days") or st["test_days"])
    if st.get("end_time"):
        left = max(1, math.ceil((dt.datetime.fromisoformat(st["end_time"]) - dt.datetime.now(dt.timezone.utc)).total_seconds() / 86400))
    check_limits(m, cfg, ws, a.round, a.dry_run, total, left)
    for k, s in st["adsets"].items():
        m.post(s["id"], spend=True, daily_budget=minor(new[k], cur))
        f.log("budget", "adset", s["id"], "daily_budget", f"{s['daily']} {cur}", f"{new[k]} {cur}", a.approve)
        s["daily"] = new[k]
    st["daily"] = total; f.save(st)
    print(f"Daily budget of {a.round}: {money(total, cur)} across {len(new)} ad sets.")


def cmd_pause(ws, cfg, a):
    f = Files(ws, a.round, a.dry_run); st = f.load()
    if not st: sys.exit("Nothing created yet")
    need_quote(a.approve)
    m = connect(ws, f)
    if not a.ads and not a.adsets:               # the whole round
        set_status(m, f, "campaign", st["campaign"]["id"], st["campaign"].get("status"), "PAUSED", a.approve)
        st["campaign"]["status"] = "PAUSED"; st["active"] = False; f.save(st)
        f.tests_upsert([{"round": a.round, "ad_name": n, "status": "paused"} for n in st["ads"]])
        print(f"Round {a.round} paused (campaign {st['campaign']['id']})."); return
    for n in a.ads or []:
        ad = st["ads"].get(n) or sys.exit(f"No ad {n} in {a.round}")
        set_status(m, f, "ad", ad["ad_id"], ad.get("status"), "PAUSED", a.approve); ad["status"] = "PAUSED"
    for k in a.adsets or []:
        s = st["adsets"].get(k) or sys.exit(f"No ad set {k} in {a.round}")
        set_status(m, f, "adset", s["id"], s.get("status"), "PAUSED", a.approve); s["status"] = "PAUSED"
    f.save(st)
    f.tests_upsert([{"round": a.round, "ad_name": n, "status": "paused"} for n in a.ads or []])
    print(f"Paused: {len(a.ads or [])} ads, {len(a.adsets or [])} ad sets.")


def cmd_status(ws, cfg, a):
    f = Files(ws, a.round, False); st = f.load()
    if not st: sys.exit("Nothing created yet")
    m = Meta(ws); cur = st["currency"]
    c = m.get(st["campaign"]["id"], fields="name,effective_status")
    print(f"Campaign {c.get('name')}: {c.get('effective_status')}" + (f", ends {st.get('end_time')}" if st.get("end_time") else ""))
    for name, s in st["adsets"].items():
        r = m.get(s["id"], fields="effective_status,daily_budget")
        print(f"  {name:<14} {r.get('effective_status'):<12} {money(from_minor(int(r.get('daily_budget') or 0), cur), cur)} a day")
    counts, problems = {}, []
    for ad in m.pages(f"{st['campaign']['id']}/ads", fields="name,effective_status,ad_review_feedback,issues_info", limit=200):
        counts[ad.get("effective_status")] = counts.get(ad.get("effective_status"), 0) + 1
        fb = ad.get("ad_review_feedback") or {}
        if ad.get("effective_status") in ("DISAPPROVED", "WITH_ISSUES") or fb or ad.get("issues_info"):
            problems.append((ad.get("name"), ad.get("effective_status"), json.dumps(fb or ad.get("issues_info"), ensure_ascii=False)[:300]))
    print("Ads: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    for p in problems: print(f"  PROBLEM {p[0]}: {p[1]} {p[2]}")
    lim = cfg.get("limits", {})
    spent = spent_so_far(m, ws, a.round, False)
    print(f"Spent, all rounds: {money(spent, cur)} of max_total_spend {money(float(lim.get('max_total_spend') or 0), cur)}")


def main():
    ap = argparse.ArgumentParser(description="Launch a round on Meta (paused first, money only with approval)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("round"); p.add_argument("--daily", type=float, required=True,
                                                                          help="daily budget of the whole round, account currency")
    for name in ("create", "activate", "budget", "pause"):
        p = sub.add_parser(name); p.add_argument("round"); p.add_argument("--approve", required=True)
        p.add_argument("--dry-run", action="store_true")
        if name == "budget": p.add_argument("--daily", type=float, required=True)
        if name == "pause": p.add_argument("--ads", nargs="*"); p.add_argument("--adsets", nargs="*")
    p = sub.add_parser("status"); p.add_argument("round")
    a = ap.parse_args()
    ws = W.find_ws(); cfg = W.config(ws)
    try:
        r = {"plan": cmd_plan, "create": cmd_create, "activate": cmd_activate, "budget": cmd_budget,
             "pause": cmd_pause, "status": cmd_status}[a.cmd](ws, cfg, a)
        sys.exit(r or 0)
    except MetaError as e:
        sys.exit(f"Meta refused: {e}\nNothing after this step was done; what was done is in changes.csv. Run the same command "
                 "again after fixing it: finished steps are skipped.")


if __name__ == "__main__":
    main()
