"""Teardown of a video ad (yours or a competitor's): what is said, shown and written, second by second.

  python teardown.py research/own-ads/1234.mp4             # one file
  python teardown.py incoming/competitors/                   # every video in a folder
  python teardown.py clip.mp4 --no-ai                        # frames only, no Gemini

For each video, in <workspace>/research/teardown/<name>/:
  frames/ + sheet.png   frames at 0, 0.5 … 3 s (the hook) and every 3 s after, as one contact sheet to look at
  teardown.json         with GEMINI_API_KEY: transcript with times, on-screen text, the first 3 seconds (spoken,
                        written, visual), the meat format, the structure beat by beat, the CTA, the length
Use it to learn the pattern (angle, structure, type of hook, pacing), never to copy someone's words or footage.
"""
import argparse, base64, json, pathlib, re, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ws as W
import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
MAX_INLINE = 18 * 1024 * 1024            # Gemini inline request limit is about 20 MB
PROMPT = """You are analysing a video ad for a marketer. Answer in {language}. Return JSON only, with these keys:
"length_s": number,
"hook": {{"spoken": words said in the first 3 seconds, "on_screen": text visible in the first 3 seconds,
         "visual": what the first frame and the first 3 seconds show, "type": one of question, call-out, statement,
         story, list, contrarian, result, visual, "awareness": one of UN (unaware), PA (problem aware),
         SA (solution aware), PR (product aware), MA (most aware)}},
"meat": {{"format": one of DEMO (product shown step by step), EDU (teaches something), TEST (a real customer
         speaks), STORY (situation, turning point, result), FACE0 (no person: text, screens, motion), OTHER,
         "angle": the main promise or argument in one sentence,
         "beats": list of {{"t": start second, "what": what happens, one short sentence}}}},
"cta": {{"spoken": ..., "on_screen": ..., "offer": what the viewer gets for acting}},
"transcript": list of {{"t": start second, "text": one sentence as spoken, verbatim, in the original language}},
"on_screen_text": list of {{"t": second, "text": verbatim}},
"people": "none", "presenter", "customer", "actor" or "unclear",
"why_it_may_work": two short sentences, observations only, no guesses about results.
Do not invent anything that is not in the video. If there is no speech, "transcript" is []."""


def duration(f):
    err = subprocess.run([FFMPEG, "-i", str(f)], capture_output=True, text=True, errors="replace").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0.0


def frames(f, out, length):
    d = out / "frames"; d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.png"): old.unlink()
    times = [0, 0.5, 1, 1.5, 2, 2.5, 3] + [t for t in range(6, int(length), 3)]
    for t in times:
        if t >= length > 0: break
        subprocess.run([FFMPEG, "-v", "error", "-ss", f"{t}", "-i", str(f), "-frames:v", "1", "-vf", "scale=360:-2",
                        "-y", str(d / f"s_{t:05.1f}.png")], check=False)
    sheet = out / "sheet.png"
    subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("contact.py")), str(d), str(sheet), "7", "200"],
                   check=False, capture_output=True)
    return sheet if sheet.exists() else None


def analyse(f, key, language):
    import tts
    data = pathlib.Path(f).read_bytes()
    if len(data) > MAX_INLINE:   # too big to send whole: send a small copy (360p, low bitrate)
        small = pathlib.Path(f).with_suffix(".small.mp4")
        subprocess.run([FFMPEG, "-v", "error", "-i", str(f), "-vf", "scale=-2:360", "-b:v", "400k", "-b:a", "64k",
                        "-y", str(small)], check=True)
        data = small.read_bytes(); small.unlink()
        if len(data) > MAX_INLINE: return {"error": "video too long to analyse inline; use the frames and listen to it"}
    body = {"contents": [{"parts": [{"text": PROMPT.format(language=language)},
                                    {"inline_data": {"mime_type": "video/mp4", "data": base64.b64encode(data).decode()}}]}],
            "generationConfig": {"responseMimeType": "application/json"}}
    last = None
    for model in ["gemini-flash-latest", "gemini-flash-lite-latest"]:
        try:
            text = tts.call(model, body, key, 300)["candidates"][0]["content"]["parts"][0]["text"]
            return {"model": model, **json.loads(text)}
        except (RuntimeError, KeyError, ValueError) as e:
            last = str(e)[:300]
    return {"error": f"Gemini could not analyse it: {last}"}


def main():
    ap = argparse.ArgumentParser(description="What a video ad says and shows, second by second")
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--no-ai", action="store_true", help="frames only")
    a = ap.parse_args()
    files = []
    for p in map(pathlib.Path, a.paths):
        files += sorted(x for x in p.rglob("*") if x.suffix.lower() in VIDEO) if p.is_dir() else [p]
    if not files: sys.exit("No video files given")
    ws = W.find_ws()
    cfg = W.config(ws)
    key = None if a.no_ai else W.env("GEMINI_API_KEY", ws)
    if not a.no_ai and not key: print("No GEMINI_API_KEY: frames only (look at sheet.png and listen to the video).")
    for f in files:
        out = ws / "research" / "teardown" / re.sub(r"[^\w.-]+", "-", f.stem)[:60]
        out.mkdir(parents=True, exist_ok=True)
        length = duration(f)
        sheet = frames(f, out, length)
        res = {"file": str(f), "length_s": round(length, 1), "sheet": str(sheet) if sheet else None}
        if key: res.update(analyse(f, key, cfg.get("language", "English")))
        (out / "teardown.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        h = res.get("hook") or {}
        print(f"{f.name}: {length:.1f} s" + (f"  ·  hook [{h.get('type')}/{h.get('awareness')}] {h.get('spoken') or h.get('on_screen')!r}"
                                             if h else "") + (f"  ·  meat {res['meat'].get('format')}" if res.get("meat") else "")
              + (f"  ·  {res['error']}" if res.get("error") else ""))
        print(f"   -> {out}")


if __name__ == "__main__":
    main()
