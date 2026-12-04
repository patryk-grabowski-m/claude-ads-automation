"""Render a module or ad (spec.js + workspace brand + UI captures) to MP4 with sound, in several formats.

  python render.py <workspace>/modules/<id>/spec.js --fmt 9x16 4x5 --poster 12.5
  python render.py <workspace>/modules/<id>/spec.js --stills 0.5 3 6 9        # PNG check frames
  python render.py <workspace>/modules/<id>/spec.js --preview                  # print a preview URL

Output in the creative folder: <id>_<fmt>.mp4 (poster frame baked in as frame 0 with --poster),
<id>_<fmt>.jpg (poster), <id>.srt (subtitles from the voice-over lines), stills_<fmt>/ for --stills.
Needs: pip install playwright imageio-ffmpeg numpy pillow && python -m playwright install chromium
"""
import argparse, json, math, os, pathlib, subprocess, sys, time
from multiprocessing import Pool

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ws as W
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SIZES = {"9x16": (1080, 1920), "4x5": (1080, 1350), "1x1": (1080, 1080)}
FPS = 30
# parameters go through environment variables, because worker processes (spawn on Windows) re-import this module
SPEC, FMT, WSP = (os.environ.get(k, "") for k in ("VR_SPEC", "VR_FMT", "VR_WS"))


def brand_js(ws):
    """Writes <workspace>/.cache/brand.js from config.json -> brand (logo path becomes a file URL)."""
    b = dict(W.config(ws).get("brand", {}))
    if b.get("logo"):
        p = (ws / b["logo"]).resolve()
        b["logo"] = p.as_uri() if p.exists() else ""
    out = ws / ".cache" / "brand.js"; out.parent.mkdir(exist_ok=True)
    out.write_text("window.BRAND = " + json.dumps(b, ensure_ascii=False) + ";\n", encoding="utf-8")
    return out


def page_url(spec, fmt, ws, render=True, extra=""):
    from urllib.parse import quote
    q = {"spec": spec.resolve().as_uri(), "ui": (ws / "ui").resolve().as_uri() + "/", "brand": brand_js(ws).as_uri(), "fmt": fmt}
    s = "&".join(f"{k}={quote(v, safe=':/')}" for k, v in q.items())
    return (W.ENGINE / "template.html").as_uri() + "?" + s + ("&render=1" if render else "") + extra


def open_page(pw):
    w, h = SIZES.get(FMT, (1080, 1350))
    browser = pw.chromium.launch(args=["--disable-web-security", "--allow-file-access-from-files", "--force-color-profile=srgb"])
    page = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(page_url(pathlib.Path(SPEC), FMT, pathlib.Path(WSP)))
    page.wait_for_function("window.__ready === true || !!window.__err", timeout=90000)
    err = page.evaluate("window.__err || null")
    if errors or err:
        raise RuntimeError("Template error: " + "; ".join(errors + ([err] if err else [])))
    return browser, page


def render_segment(job):
    from playwright.sync_api import sync_playwright
    f0, f1, path = job
    with sync_playwright() as pw:
        b, page = open_page(pw)
        enc = subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                "-vf", "scale=in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
                                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                                "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-r", str(FPS), str(path)], stdin=subprocess.PIPE)
        for f in range(f0, f1):
            page.evaluate(f"Studio.seekAsync({f / FPS})")
            enc.stdin.write(page.screenshot(type="jpeg", quality=95))
        enc.stdin.close(); enc.wait()
        b.close()
    return path


def stills(times):
    from playwright.sync_api import sync_playwright
    d = pathlib.Path(SPEC).parent / f"stills_{FMT}"; d.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        b, page = open_page(pw)
        for t in times:
            page.evaluate(f"Studio.seekAsync({t})")
            p = d / f"s_{t:06.3f}.png"; page.screenshot(path=str(p)); print(p)
        b.close()


def srt_from_meta(meta, path, maxc=42):
    """SRT subtitles from the voice-over lines; long lines split at sentences / commas, timed by letters."""
    import re
    NL = chr(10); cues = []
    for v in meta.get("vo", []):
        txt, t0, d = v.get("text", "").strip(), v["t"], v["dur"]
        if not txt: continue
        parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+", txt) if p.strip()]
        out = []
        for p in parts:
            if len(p) <= maxc: out.append(p); continue
            k = p.find(", ", len(p) // 3)
            out += [p[:k + 1], p[k + 2:]] if 0 < k < len(p) - 8 else [p]
        tot = sum(len(p) for p in out); t = t0
        for p in out:
            dd = d * len(p) / tot
            if len(p) > maxc:
                cut = p.rfind(" ", 0, len(p) // 2 + 6); p = p[:cut] + NL + p[cut + 1:]
            cues.append((t, t + dd, p)); t += dd
    ts = lambda x: f"{int(x // 3600):02}:{int(x % 3600 // 60):02}:{int(x % 60):02},{int(round(x % 1 * 1000)) % 1000:03}"
    path.write_text("".join(f"{i + 1}{NL}{ts(a)} --> {ts(b)}{NL}{c}{NL}{NL}" for i, (a, b, c) in enumerate(cues)), encoding="utf-8")


def render(workers):
    from playwright.sync_api import sync_playwright
    import mix
    t0 = time.time(); spec = pathlib.Path(SPEC); out = spec.parent; name = out.name
    with sync_playwright() as pw:
        b, page = open_page(pw); meta = page.evaluate("window.__meta"); b.close()
    n = int(round(meta["duration"] * FPS))
    wav = out / f"{name}_{FMT}.wav"
    mix.build(meta, wav, base=pathlib.Path(WSP))
    print(f"audio: {wav.name}, frames: {n}, workers: {workers}", flush=True)
    chunk = math.ceil(n / workers)
    tmp = out / f"tmp_{FMT}"; tmp.mkdir(exist_ok=True)
    jobs = [(i * chunk, min(n, (i + 1) * chunk), tmp / f"part_{i:02d}.mp4") for i in range(workers) if i * chunk < n]
    with Pool(len(jobs)) as pool:
        parts = pool.map(render_segment, jobs)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    mp4 = out / f"{name}_{FMT}.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav),
                    "-c:v", "copy", "-af", "volume=-1dB", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(mp4)], check=True)
    for p in parts: p.unlink(missing_ok=True)
    lst.unlink(missing_ok=True)
    try: tmp.rmdir()
    except OSError: pass
    wav.unlink(missing_ok=True)
    srt_from_meta(meta, out / f"{name}.srt")
    print(f"done: {mp4}  ({time.time() - t0:.0f} s)", flush=True)


def poster(spec, fmt, t):
    """Puts the frame at time t in as frame 0 (thumbnail), without adding a frame."""
    out = spec.parent; name = out.name
    mp4 = out / f"{name}_{fmt}.mp4"; jpg = out / f"{name}_{fmt}.jpg"; tmp = out / f"{name}_{fmt}.tmp.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", "-q:v", "2", str(jpg)], check=True)
    w, h = SIZES[fmt]
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(mp4), "-i", str(jpg), "-filter_complex",
                    f"[1:v]scale={w}:{h},format=yuv420p[p];[0:v][p]overlay=enable='eq(n,0)',format=yuv420p[v]",
                    "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "copy",
                    "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(mp4)


if __name__ == "__main__" and "--_run" in sys.argv:
    i = sys.argv.index("--_run"); mode = sys.argv[i + 1]
    w = int(sys.argv[sys.argv.index("--workers") + 1])
    if mode == "stills": stills([float(x) for x in sys.argv[i + 2:sys.argv.index("--workers")]])
    else: render(w)
elif __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Render a creative to MP4")
    ap.add_argument("spec", help="path to modules/<id>/spec.js (or the module folder)")
    ap.add_argument("--fmt", nargs="+", default=["9x16", "4x5"])
    ap.add_argument("--stills", nargs="*", type=float, help="render PNG check frames at these times instead of a video")
    ap.add_argument("--poster", type=float, help="time (s) of the frame used as thumbnail / frame 0")
    ap.add_argument("--preview", action="store_true", help="print preview URLs to open in a browser")
    ap.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) // 2)))
    a = ap.parse_args()
    spec = pathlib.Path(a.spec).resolve()
    if spec.is_dir(): spec = spec / "spec.js"
    if not spec.exists(): sys.exit(f"No spec: {spec}")
    ws = W.find_ws(spec)
    if a.preview:
        for fmt in a.fmt: print(page_url(spec, fmt, ws, render=False))
        sys.exit(0)
    for fmt in a.fmt:
        env = {**os.environ, "VR_SPEC": str(spec), "VR_FMT": fmt, "VR_WS": str(ws)}
        args = [sys.executable, __file__, "--_run", "stills" if a.stills else "render"] + [str(t) for t in (a.stills or [])]
        subprocess.run(args + ["--workers", str(a.workers)], env=env, check=True)
        if a.poster is not None and not a.stills: poster(spec, fmt, a.poster)
