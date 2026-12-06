"""Assemble ads from modules: hook + meat + CTA, one continuous music bed, loudness matched, captions burned in.

  python assemble.py r1                          # every row of ads/r1/plan.csv (from: python matrix.py combos r1)
  python assemble.py r1 --only H07 M2            # only ads that use these modules
  python assemble.py r1 --limit 3 --captions off # a quick look at the first 3 files, no captions

Needs the modules rendered first: modules/<id>/<id>_<fmt>.mp4 (render.py for generated modules, footage.py for the
user's footage). The modules' own soundtracks are not used: the voice-over of each module is re-mixed with one music
bed across the whole ad, so the music does not restart at the cuts. Music: --music, else the hook module's music,
else config.json -> music_default, else a quiet generated pad. If every module lasts a whole number of bars of that
music (spec "end" on a "g:" bar line), every cut lands on a bar.

Output: ads/<round>/<ad_name>.mp4 (+ .srt) and ads/<round>/manifest.csv (name, modules, duration, URL).
Loudness: -16 LUFS integrated, true peak -1.5 dB.
"""
import argparse, csv, json, os, pathlib, subprocess, sys, time

import imageio_ffmpeg
import ws as W
import mix
import render as R

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
STYLE = {  # libass style for burned-in captions; sizes are in a 288-px-high script space, scaled to the video
    "9x16": "FontName=Arial,Fontsize=11,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.6,Shadow=0,Alignment=2,MarginV=64",
    "4x5": "FontName=Arial,Fontsize=11,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.6,Shadow=0,Alignment=2,MarginV=26",
    "1x1": "FontName=Arial,Fontsize=12,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.6,Shadow=0,Alignment=2,MarginV=22",
}


def module_meta(ws, mid, fmt):
    """Duration, voice-over lines (with their place in the module) and music of a rendered module."""
    d = ws / "modules" / mid
    mj = d / "module.json"
    info = json.loads(mj.read_text(encoding="utf-8")) if mj.exists() else {}
    if info.get("source") == "user": return info
    spec = d / "spec.js"
    if not spec.exists(): sys.exit(f"{mid}: no spec.js and no module.json (render it or run footage.py)")
    key = f"meta_{fmt}"; stamp = spec.stat().st_mtime
    if info.get(key, {}).get("spec_mtime") == stamp: return info[key]
    from playwright.sync_api import sync_playwright
    R.SPEC, R.FMT, R.WSP = str(spec), fmt, str(ws)
    with sync_playwright() as pw:
        b, page = R.open_page(pw); meta = page.evaluate("window.__meta"); b.close()
    m = {"spec_mtime": stamp, "duration": meta["duration"], "vo": meta.get("vo", []), "music": meta.get("music")}
    info[key] = m; info.setdefault("source", "generated")
    mj.write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return m


def video_duration(path):
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    import re
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else None


def has_subtitles_filter():
    r = subprocess.run([FFMPEG, "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return " subtitles " in r.stdout


def music_for(ws, cfg, hook_meta, arg):
    if arg: return {"file": arg, "offset": 0}
    m = (hook_meta or {}).get("music") or {}
    if m.get("file"): return {k: m[k] for k in ("file", "offset", "bpm") if k in m}
    if cfg.get("music_default"): return {"file": cfg["music_default"], "offset": 0}
    return {}


def assemble_one(ws, cfg, row, out_dir, captions, music_arg, preset):
    fmt = row["format"]; parts = [row["hook"], row["meat"], row["cta"]]
    metas, files = [], []
    for mid in parts:
        f = ws / "modules" / mid / f"{mid}_{fmt}.mp4"
        if not f.exists(): sys.exit(f"Missing {f}: render the module first")
        files.append(f); metas.append(module_meta(ws, mid, fmt))
    # timeline: each module starts where the previous video ends (real file length, not the spec's)
    t, vo, cut = 0.0, [], []
    for f, m in zip(files, metas):
        dur = video_duration(f) or m["duration"]
        for v in m.get("vo", []):
            if v["t"] >= dur: continue
            vo.append({**v, "id": f"{len(vo)}", "t": round(v["t"] + t, 3), "dur": round(min(v["dur"], dur - v["t"]), 3)})
        cut.append(t); t += dur
    music = music_for(ws, cfg, metas[0], music_arg)
    meta = {"duration": round(t, 3), "vo": vo,
            "music": {**music, "fadeIn": 0.2, "fadeOut": 0.8, "duck": 0.5, "voNorm": "lufs", "voNormAmt": 0.6} if music
                     else {"fadeIn": 0.2, "fadeOut": 0.8, "voNorm": "lufs", "voNormAmt": 0.6}}
    name = row["ad_name"]
    tmp = out_dir / f".{name}"; tmp.mkdir(exist_ok=True)
    wav = tmp / "mix.wav"
    mix.build(meta, wav, base=ws)
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in files), encoding="utf-8")
    srt = out_dir / f"{name}.srt"
    R.srt_from_meta(meta, srt)
    vf = ["setsar=1", "fps=30", "format=yuv420p"]
    if captions == "burn" and srt.read_text(encoding="utf-8").strip():
        (tmp / "subs.srt").write_text(srt.read_text(encoding="utf-8"), encoding="utf-8")
        vf.insert(0, f"subtitles=subs.srt:force_style='{STYLE.get(fmt, STYLE['4x5'])}'")
    mp4 = out_dir / f"{name}.mp4"
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-i", "mix.wav",
           "-map", "0:v", "-map", "1:a", "-vf", ",".join(vf), "-c:v", "libx264", "-crf", "18", "-preset", preset,
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(mp4)]
    subprocess.run(cmd, check=True, cwd=tmp)   # relative names: the subtitles filter cannot take Windows drive paths
    for p in tmp.iterdir(): p.unlink()
    tmp.rmdir()
    return {"ad_name": name, "round": row["round"], "persona": row.get("persona", ""), "awareness": row["awareness"],
            "hook": row["hook"], "meat": row["meat"],
            "meat_format": row["meat_format"], "cta": row["cta"], "format": fmt, "duration": round(t, 2),
            "cuts": " ".join(f"{c:.2f}" for c in cut[1:]), "file": mp4.name, "url": row["url"]}


def main():
    ap = argparse.ArgumentParser(description="hook + meat + CTA -> ads")
    ap.add_argument("round"); ap.add_argument("--only", nargs="*", default=[])
    ap.add_argument("--limit", type=int); ap.add_argument("--music")
    ap.add_argument("--captions", choices=["burn", "srt", "off"])
    ap.add_argument("--preset", default="medium", help="x264 preset; veryfast for quick drafts")
    a = ap.parse_args()
    ws = W.find_ws(); cfg = W.config(ws)
    out_dir = ws / "ads" / a.round
    plan = out_dir / "plan.csv"
    if not plan.exists(): sys.exit(f"No {plan}: run  python matrix.py combos {a.round}")
    rows = list(csv.DictReader(plan.open(encoding="utf-8", newline="")))
    if a.only: rows = [r for r in rows if all(x in (r["hook"], r["meat"], r["cta"]) for x in a.only)]
    if a.limit: rows = rows[:a.limit]
    captions = a.captions or cfg.get("captions", "burn")
    if captions == "burn" and not has_subtitles_filter():
        print("This ffmpeg build has no subtitles filter: writing .srt files only (upload them as captions in Meta).")
        captions = "srt"
    man = out_dir / "manifest.csv"
    done = {r["ad_name"]: r for r in csv.DictReader(man.open(encoding="utf-8", newline=""))} if man.exists() else {}
    t0 = time.time()
    for i, r in enumerate(rows, 1):
        res = assemble_one(ws, cfg, r, out_dir, captions, a.music, a.preset)
        if captions == "off": (out_dir / f"{r['ad_name']}.srt").unlink(missing_ok=True)
        done[res["ad_name"]] = res
        print(f"[{i}/{len(rows)}] {res['file']}  {res['duration']:.1f} s", flush=True)
        with man.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(res)); w.writeheader(); w.writerows(done.values())
    print(f"{len(rows)} ads in {time.time() - t0:.0f} s -> {out_dir}")


if __name__ == "__main__":
    main()
