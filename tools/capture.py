"""Product UI captures for the videos: screenshots of screens and elements -> <workspace>/ui/ + ui/boxes.js.

  # a whole screen (viewport or one element) from your app, website, Figma prototype or Claude artifact
  python capture.py https://app.example.com/dashboard --name Dashboard --width 1440 --height 1000
  python capture.py https://example.com --name Pricing --selector "#pricing"
  # parts of that screen as separate captures (positions are stored relative to the main capture,
  # so the template can build the screen from parts, highlight them or show them as side cards)
  python capture.py https://app.example.com/dashboard --name Dashboard --part Stats=".kpis" --part Calendar="#cal"
  # pages behind a login: sign in once in a visible browser, the session is kept in <workspace>/.cache/browser
  python capture.py --login https://www.figma.com
  # images you exported yourself (e.g. from Figma at 2x): put PNGs into ui/ and index them
  python capture.py --register --scale 2
  python capture.py --list

Captures are taken at 2x (device scale factor) for sharp video frames; sizes in boxes.js are CSS pixels.
"""
import argparse, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ws as W


def load(ui):
    f = ui / "boxes.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def save(ui, boxes):
    (ui / "boxes.json").write_text(json.dumps(boxes, indent=1, ensure_ascii=False), encoding="utf-8")
    (ui / "boxes.js").write_text("window.BOXES = " + json.dumps(boxes, ensure_ascii=False) + ";\n", encoding="utf-8")


def safe(name):
    if not re.fullmatch(r"[A-Za-z][\w-]*", name): sys.exit(f"Bad name {name!r}: use letters, digits, _ or -, starting with a letter")
    return name


def context(pw, ws, a, headless=True):
    prof = ws / ".cache" / "browser"
    return pw.chromium.launch_persistent_context(str(prof), headless=headless, viewport={"width": a.width, "height": a.height},
                                                 device_scale_factor=a.scale)


def capture(a, ws, ui):
    from playwright.sync_api import sync_playwright
    boxes = load(ui)
    with sync_playwright() as pw:
        ctx = context(pw, ws, a)
        page = ctx.new_page()
        page.goto(a.url, wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(a.wait)
        if a.css: page.add_style_tag(content=a.css)
        name = safe(a.name)
        if a.selector:
            el = page.locator(a.selector).first
            el.scroll_into_view_if_needed()
            r = el.bounding_box()
            el.screenshot(path=str(ui / f"{name}.png"))
        else:
            r = {"x": 0, "y": 0, "width": a.width, "height": a.height}
            if a.full_page:
                r["height"] = page.evaluate("document.documentElement.scrollHeight")
            page.screenshot(path=str(ui / f"{name}.png"), full_page=a.full_page)
        boxes[name] = {"file": f"{name}.png", "w": round(r["width"], 2), "h": round(r["height"], 2), "source": a.url}
        print(f"{name}: {r['width']:.0f}×{r['height']:.0f}")
        for spec in a.part or []:
            pn, sel = spec.split("=", 1); pn = safe(f"{name}_{pn}")
            el = page.locator(sel).first
            pr = el.bounding_box()
            if not pr: print(f"   part {pn}: selector not found: {sel}"); continue
            el.screenshot(path=str(ui / f"{pn}.png"))
            boxes[pn] = {"file": f"{pn}.png", "x": round(pr["x"] - r["x"], 2), "y": round(pr["y"] - r["y"], 2),
                         "w": round(pr["width"], 2), "h": round(pr["height"], 2), "of": name}
            print(f"   {pn}: at {boxes[pn]['x']:.0f},{boxes[pn]['y']:.0f}  {pr['width']:.0f}×{pr['height']:.0f}")
        ctx.close()
    save(ui, boxes)


def register(a, ui):
    from PIL import Image
    boxes = load(ui)
    for f in sorted(ui.glob("*.png")):
        n = f.stem
        if n in boxes: continue
        safe(n)
        im = Image.open(f)
        boxes[n] = {"file": f.name, "w": round(im.width / a.scale, 2), "h": round(im.height / a.scale, 2), "source": "manual"}
        print(f"{n}: {boxes[n]['w']:.0f}×{boxes[n]['h']:.0f}")
    save(ui, boxes)


def main():
    ap = argparse.ArgumentParser(description="Capture product UI for the video template")
    ap.add_argument("url", nargs="?")
    ap.add_argument("--name")
    ap.add_argument("--selector", help="CSS selector of the element to capture (default: the viewport)")
    ap.add_argument("--part", action="append", help="Name=CSS selector of a part of the main capture (repeatable)")
    ap.add_argument("--width", type=int, default=1440); ap.add_argument("--height", type=int, default=1000)
    ap.add_argument("--scale", type=float, default=2)
    ap.add_argument("--wait", type=int, default=1500, help="ms to wait after load (animations, fonts)")
    ap.add_argument("--full-page", action="store_true")
    ap.add_argument("--css", help="extra CSS injected before the capture (e.g. hide cookie banners)")
    ap.add_argument("--login", action="store_true", help="open a visible browser to sign in; the session is reused later")
    ap.add_argument("--register", action="store_true", help="index PNG files already in ui/")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    ws = W.find_ws(); ui = ws / "ui"; ui.mkdir(exist_ok=True)
    if a.list:
        for n, b in load(ui).items(): print(f"{n:32} {b['w']:.0f}×{b['h']:.0f}" + (f"  part of {b['of']} at {b['x']:.0f},{b['y']:.0f}" if "of" in b else ""))
        return
    if a.register: return register(a, ui)
    if not a.url: ap.error("give a URL")
    if a.login:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            ctx = context(pw, ws, a, headless=False); page = ctx.new_page(); page.goto(a.url)
            print("Sign in in the browser window, then close it. The session stays in .cache/browser (keep it out of git).")
            page.wait_for_event("close", timeout=0); ctx.close()
        return
    if not a.name: ap.error("give --name for the capture")
    capture(a, ws, ui)


if __name__ == "__main__":
    main()
