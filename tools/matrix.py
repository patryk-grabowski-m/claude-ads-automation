"""The ad matrix: hooks, meats and CTAs in <workspace>/matrix.csv, and every combination of them.

  python matrix.py check                  # counts per awareness level and meat format, problems, ads and test cost
  python matrix.py auto                   # what the spending limits can test (max ads, a fitting plan)
  python matrix.py combos r1              # every combination of approved modules -> ads/r1/plan.csv

matrix.csv columns: id, kind (hook | meat | cta), awareness (hooks: UN PA SA PR MA), type (hooks: question,
call-out, statement, story, list, contrarian, result, visual; meats: DEMO EDU TEST STORY FACE0), text, angle,
link (CTAs: key in config.json -> cta), source (generate | user), status (draft | approved | rejected | winner |
retired), basis (hooks and meats: proven | experiment), inspired_by (proven: the patterns it is built on, e.g. P03 from
research.md, an own ad, a winner of an earlier round), notes.

Proven and experiment: most hooks and meats are built on what already works (our own best ads and competitors'
long-running ads, research.md -> Proven patterns); at most plan.experiment_share of them (default 0.3, rounded down)
try something new.
"""
import argparse, csv, itertools, math, sys
from collections import Counter
from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl

import ws as W

LEVELS = {"UN": "unaware", "PA": "problem aware", "SA": "solution aware", "PR": "product aware", "MA": "most aware"}
FORMATS = {"DEMO": "demonstration", "EDU": "educational", "TEST": "testimonial", "STORY": "story", "FACE0": "faceless"}
LIVE = {"approved", "winner"}
BASIS = ("proven", "experiment")


def experiment_share(cfg):
    v = cfg.get("plan", {}).get("experiment_share")
    return 0.3 if v is None or v == "" else float(v)


def max_experiments(n, share):
    return int(math.floor(n * share + 1e-9))


def load(ws):
    p = ws / "matrix.csv"
    if not p.exists(): sys.exit(f"No {p}")
    with p.open(encoding="utf-8", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def plan_numbers(cfg):
    plan = cfg.get("plan", {})
    size = plan.get("size", "lite")
    if size == "custom": n = plan.get("custom", {})
    elif size == "auto": n = None
    else: n = plan.get("presets", {}).get(size)
    return size, n


def cpm(cfg):
    return float(cfg.get("plan", {}).get("assumed_cpm") or 0)


def cost(cfg, ads):
    c = cpm(cfg)
    if not c: return None
    return ads * float(cfg.get("plan", {}).get("impressions_per_ad", 1000)) * c / 1000


def check(ws, cfg, rows):
    problems = []
    ids = Counter(r["id"] for r in rows)
    problems += [f"duplicate id {i}" for i, n in ids.items() if n > 1]
    live = [r for r in rows if r["status"] in LIVE or r["status"] == "draft"]
    hooks = [r for r in live if r["kind"] == "hook"]
    meats = [r for r in live if r["kind"] == "meat"]
    ctas = [r for r in live if r["kind"] == "cta"]
    for r in rows:
        if r["kind"] not in ("hook", "meat", "cta"): problems.append(f"{r['id']}: kind must be hook, meat or cta")
    # hooks across the awareness levels
    lv = Counter(r["awareness"] for r in hooks)
    for r in hooks:
        if r["awareness"] not in LEVELS: problems.append(f"{r['id']}: awareness must be one of {', '.join(LEVELS)}")
    if hooks and len(hooks) % 5: problems.append(f"{len(hooks)} hooks: must be a multiple of 5 (even across 5 levels)")
    if hooks and len(set(lv[k] for k in LEVELS)) > 1: problems.append("hooks are not even across the levels")
    # meats in the chosen formats
    allowed = cfg.get("plan", {}).get("meat_formats") or list(FORMATS)
    for r in meats:
        if r["type"] not in FORMATS: problems.append(f"{r['id']}: meat type must be one of {', '.join(FORMATS)}")
        elif r["type"] not in allowed: problems.append(f"{r['id']}: format {r['type']} is not in plan.meat_formats {allowed}")
        if r["type"] == "TEST" and r["source"] != "user":
            problems.append(f"{r['id']}: a testimonial needs real material from the user (source = user)")
    fm = Counter(r["type"] for r in meats)
    if len(meats) > 1 and len(fm) < min(len(meats), len(allowed)):
        problems.append("several meats share a format while other chosen formats are unused")
    for r in ctas:
        if r["link"] not in cfg.get("cta", {}): problems.append(f"{r['id']}: link must be a key of config.json -> cta")
    # proven vs experiment
    share = experiment_share(cfg)
    basis_line = []
    for kind, group in (("hooks", hooks), ("meats", meats)):
        for r in group:
            b = r.get("basis", "")
            if b not in BASIS: problems.append(f"{r['id']}: basis must be proven or experiment")
            elif b == "proven" and not r.get("inspired_by"):
                problems.append(f"{r['id']}: proven needs inspired_by (a pattern from research.md, an own ad or a winner)")
        exp = sum(1 for r in group if r.get("basis") == "experiment")
        cap = max_experiments(len(group), share)
        if exp > cap:
            problems.append(f"{exp} experimental {kind} of {len(group)}: at most {cap} ({share:.0%}, plan.experiment_share); "
                            "base the rest on proven patterns")
        if group: basis_line.append(f"{kind} proven {sum(1 for r in group if r.get('basis') == 'proven')}, "
                                    f"experiment {exp} (max {cap})")
    # against the plan size
    size, n = plan_numbers(cfg)
    if n:
        for kind, have in (("hooks", len(hooks)), ("meats", len(meats)), ("ctas", len(ctas))):
            if n.get(kind) and have != n[kind]: problems.append(f"plan {size}: {n[kind]} {kind} expected, matrix has {have}")
    ads = len(hooks) * len(meats) * len(ctas)
    print(f"plan: {size}" + (f" ({n['hooks']} × {n['meats']} × {n['ctas']})" if n else ""))
    print("hooks per level: " + ", ".join(f"{k} {lv.get(k, 0)}" for k in LEVELS))
    print("meats per format: " + (", ".join(f"{k} {v}" for k, v in fm.items()) or "-"))
    print(f"CTAs: {len(ctas)}")
    if basis_line: print(f"basis ({share:.0%} experiments allowed): " + "; ".join(basis_line))
    print(f"ads in the round: {len(hooks)} × {len(meats)} × {len(ctas)} = {ads}  "
          f"(× {len(cfg.get('formats', ['9x16']))} formats = {ads * len(cfg.get('formats', ['9x16']))} files)")
    c = cost(cfg, ads)
    cur = cfg.get("limits", {}).get("currency", "")
    if c is not None:
        print(f"estimated test cost: {c:,.0f} {cur} (arithmetic: {ads} ads × {cfg['plan'].get('impressions_per_ad', 1000)} "
              f"impressions × CPM {cpm(cfg):g} / 1000; CPM is an assumption until the account has data)")
    st = Counter(r["status"] for r in rows)
    print("status: " + ", ".join(f"{k or 'empty'} {v}" for k, v in st.items()))
    if problems:
        print("\nPROBLEMS:"); [print(" - " + p) for p in problems]
        return False
    print("\nOK")
    return True


def auto(cfg):
    lim = cfg.get("limits", {}); plan = cfg.get("plan", {})
    budget, days = float(lim.get("max_daily_budget") or 0), float(plan.get("test_days") or 4)
    c, imp = cpm(cfg), float(plan.get("impressions_per_ad") or 1000)
    if not budget or not c:
        sys.exit("auto needs limits.max_daily_budget and plan.assumed_cpm (or the account's CPM) in config.json")
    total = min(budget * days, float(lim.get("max_total_spend") or budget * days))
    max_ads = int(total / (imp * c / 1000))
    print(f"budget {budget:g}/day × {days:g} days = {total:g} {lim.get('currency', '')}; CPM {c:g}; "
          f"{imp:g} impressions per ad -> up to {max_ads} ads in a round")
    options = []
    for h in range(5, 55, 5):
        for m in range(1, 6):
            for k in range(1, 4):
                if h * m * k <= max_ads: options.append((h * m * k, h, m, k))
    if not options:
        print("Not enough for 5 ads (the smallest even split across the 5 levels). Raise the budget or the test days, "
              "or lower impressions_per_ad."); return
    best = sorted(options, reverse=True)[:5]
    print("largest plans that fit (ads = hooks × meats × CTAs):")
    for ads, h, m, k in best: print(f"  {ads:4d} = {h} × {m} × {k}")
    print("More hooks find a winner faster; more meats and CTAs test the body and the ask. The user decides.")


def with_utm(url, params):
    s = urlsplit(url)
    q = dict(parse_qsl(s.query)); q.update(params)
    return urlunsplit((s.scheme, s.netloc, s.path, urlencode(q), s.fragment))


def combos(ws, cfg, rows, rnd):
    hooks = [r for r in rows if r["kind"] == "hook" and r["status"] in LIVE]
    meats = [r for r in rows if r["kind"] == "meat" and r["status"] in LIVE]
    ctas = [r for r in rows if r["kind"] == "cta" and r["status"] in LIVE]
    if not (hooks and meats and ctas): sys.exit("Need at least one approved hook, meat and CTA (status approved).")
    utm = {k: v for k, v in cfg.get("utm", {}).items() if k.startswith("utm_")}
    out = ws / "ads" / rnd; out.mkdir(parents=True, exist_ok=True)
    fields = ["ad_name", "round", "awareness", "hook", "meat", "meat_format", "cta", "format", "hook_basis", "meat_basis", "url"]
    n = 0
    with (out / "plan.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for h, m, c in itertools.product(hooks, meats, ctas):
            for fmt in cfg.get("formats", ["9x16", "4x5"]):
                name = f"{rnd}_{h['awareness']}_{h['id']}_{m['id']}_{c['id']}_{fmt}"
                url = with_utm(cfg["cta"][c["link"]]["url"], {**utm, "utm_content": name})
                w.writerow({"ad_name": name, "round": rnd, "awareness": h["awareness"], "hook": h["id"], "meat": m["id"],
                            "meat_format": m["type"], "cta": c["id"], "format": fmt,
                            "hook_basis": h.get("basis", ""), "meat_basis": m.get("basis", ""), "url": url})
                n += 1
    print(f"{len(hooks)} × {len(meats)} × {len(ctas)} = {len(hooks) * len(meats) * len(ctas)} ads, {n} files -> {out / 'plan.csv'}")


def main():
    ap = argparse.ArgumentParser(description="hooks × meats × CTAs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check"); sub.add_parser("auto")
    p = sub.add_parser("combos"); p.add_argument("round", help="round name, e.g. r1")
    a = ap.parse_args()
    ws = W.find_ws(); cfg = W.config(ws)
    if a.cmd == "check": sys.exit(0 if check(ws, cfg, load(ws)) else 1)
    if a.cmd == "auto": auto(cfg)
    if a.cmd == "combos": combos(ws, cfg, load(ws), a.round)


if __name__ == "__main__":
    main()
