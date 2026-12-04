"""Turn the user's own footage (talking head, testimonial, screen recording, UGC) into a module.

  python footage.py <workspace>/incoming/clip.mp4 --id M3 [--from 2.4] [--to 27.8] [--fit crop|blur]
                    [--audio keep|none] [--text "what is said, for captions"]

Writes modules/<id>/<id>_<fmt>.mp4 for every format in config.json (30 fps, the clip cut and framed: crop =
fill the frame, blur = whole clip on a blurred copy of itself), modules/<id>/voiceover.wav (the clip's sound, when
--audio keep) and modules/<id>/module.json, which assemble.py reads instead of a spec.
"""
import argparse, json, pathlib, re, subprocess, sys

import imageio_ffmpeg
import ws as W

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SIZES = {"9x16": (1080, 1920), "4x5": (1080, 1350), "1x1": (1080, 1080)}


def duration(path):
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    if not m: sys.exit(f"Cannot read {path}")
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])


def has_audio(path):
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return "Audio:" in r.stderr


def main():
    ap = argparse.ArgumentParser(description="user footage -> module")
    ap.add_argument("clip"); ap.add_argument("--id", required=True)
    ap.add_argument("--from", dest="t0", type=float, default=0.0); ap.add_argument("--to", dest="t1", type=float)
    ap.add_argument("--fit", choices=["crop", "blur"], default="crop")
    ap.add_argument("--audio", choices=["keep", "none"], default="keep")
    ap.add_argument("--text", default="", help="what is said (for burned-in captions)")
    a = ap.parse_args()
    clip = pathlib.Path(a.clip).resolve()
    ws = W.find_ws(clip); cfg = W.config(ws)
    t1 = a.t1 if a.t1 is not None else duration(clip)
    dur = round(t1 - a.t0, 3)
    if dur <= 0: sys.exit("--to must be after --from")
    d = ws / "modules" / a.id; d.mkdir(parents=True, exist_ok=True)
    for fmt in cfg.get("formats", ["9x16", "4x5"]):
        w, h = SIZES[fmt]
        if a.fit == "crop":
            vf = f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps=30,format=yuv420p"
            cmd = [FFMPEG, "-y", "-loglevel", "error", "-ss", str(a.t0), "-t", str(dur), "-i", str(clip), "-vf", vf]
        else:
            fc = (f"[0:v]split[a][b];[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},boxblur=30:2[bg];"
                  f"[b]scale={w}:{h}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,format=yuv420p[v]")
            cmd = [FFMPEG, "-y", "-loglevel", "error", "-ss", str(a.t0), "-t", str(dur), "-i", str(clip),
                   "-filter_complex", fc, "-map", "[v]"]
        out = d / f"{a.id}_{fmt}.mp4"
        subprocess.run(cmd + ["-an", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-movflags", "+faststart", str(out)], check=True)
        print(out)
    vo = []
    if a.audio == "keep" and has_audio(clip):
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-ss", str(a.t0), "-t", str(dur), "-i", str(clip),
                        "-vn", "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(d / "voiceover.wav")], check=True)
        vo = [{"id": "a", "file": f"modules/{a.id}/voiceover.wav", "start": 0.0, "dur": dur, "t": 0.0, "text": a.text}]
    meta = {"source": "user", "clip": clip.name, "from": a.t0, "to": t1, "fit": a.fit, "duration": dur, "vo": vo}
    (d / "module.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{a.id}: {dur:.2f} s, sound {'kept' if vo else 'none'} -> {d / 'module.json'}")


if __name__ == "__main__":
    main()
