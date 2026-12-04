"""Voice-over for many modules in a few TTS requests (the free Gemini tier allows about 10 a day).

  python vo_batch.py script H01 H02 ... [--kind hook] [--chunk 25]   # -> .cache/vo/batch-1.txt (+ .map.json), ...
  python tts.py <workspace>/.cache/vo/batch-1.txt --takes 1           # the usual TTS + transcript check
  python vo_batch.py split <workspace>/.cache/vo/batch-1.wav           # -> modules/<id>/voiceover.wav + .json

Each module's lines come from modules/<id>/voiceover.txt (one sentence per line). "script" joins the modules of
a batch into one script and remembers which lines belong to which module; "split" cuts the recorded batch back into
one voice-over per module, with line timings starting at 0 (the same format tts.py writes).
With --kind, all approved modules of that kind in matrix.csv are taken, so no ids are needed.
"""
import argparse, csv, json, pathlib, sys, wave

import ws as W

PAD_IN, PAD_OUT = 0.05, 0.25   # seconds kept before the first and after the last line of a module


def module_lines(ws, mid):
    p = ws / "modules" / mid / "voiceover.txt"
    if not p.exists(): sys.exit(f"No {p} (write the module's voice-over first)")
    return [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def script(ws, ids, chunk):
    out = ws / ".cache" / "vo"; out.mkdir(parents=True, exist_ok=True)
    made = []
    for b in range(0, len(ids), chunk):
        part = ids[b:b + chunk]; lines, mp = [], []
        for mid in part:
            ls = module_lines(ws, mid)
            mp.append({"id": mid, "first": len(lines), "count": len(ls)}); lines += ls
        n = b // chunk + 1
        txt = out / f"batch-{n}.txt"
        txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
        txt.with_suffix(".map.json").write_text(json.dumps(mp, indent=1), encoding="utf-8")
        made.append(txt); print(f"{txt}  ({len(part)} modules, {len(lines)} lines)")
    print("Next: python tts.py <each batch .txt>, listen, then python vo_batch.py split <batch .wav>")


def split(ws, wav_path):
    wav_path = pathlib.Path(wav_path).resolve()
    mp = json.loads(wav_path.with_name(wav_path.stem + ".map.json").read_text(encoding="utf-8"))
    lines = json.loads(wav_path.with_suffix(".json").read_text(encoding="utf-8"))
    need = sum(m["count"] for m in mp)
    if len(lines) != need:
        sys.exit(f"The recording splits into {len(lines)} lines, the script has {need}. Listen to the take: the voice "
                 f"may have merged or split sentences. Record again, or fix {wav_path.with_suffix('.json').name} by hand.")
    with wave.open(str(wav_path), "rb") as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    fb = ch * sw; total = len(raw) // fb
    for m in mp:
        ls = lines[m["first"]: m["first"] + m["count"]]
        a = max(0.0, ls[0]["start"] - PAD_IN)
        b = min(total / sr, ls[-1]["start"] + ls[-1]["dur"] + PAD_OUT)
        d = ws / "modules" / m["id"]; d.mkdir(parents=True, exist_ok=True)
        with wave.open(str(d / "voiceover.wav"), "wb") as w:
            w.setnchannels(ch); w.setsampwidth(sw); w.setframerate(sr)
            w.writeframes(raw[int(a * sr) * fb: int(b * sr) * fb])
        js = [{"id": chr(97 + i), "start": round(l["start"] - a, 2), "dur": l["dur"], "text": l["text"]} for i, l in enumerate(ls)]
        (d / "voiceover.json").write_text(json.dumps(js, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{m['id']}: {b - a:.2f} s, {len(ls)} lines")


def main():
    ap = argparse.ArgumentParser(description="batch voice-over for modules")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("script"); p.add_argument("ids", nargs="*"); p.add_argument("--kind", choices=["hook", "meat", "cta"])
    p.add_argument("--chunk", type=int, default=25, help="modules per TTS request (long scripts may be cut off)")
    p = sub.add_parser("split"); p.add_argument("wav")
    a = ap.parse_args()
    ws = W.find_ws()
    if a.cmd == "script":
        ids = list(a.ids)
        if a.kind:
            with (ws / "matrix.csv").open(encoding="utf-8", newline="") as f:
                ids += [r["id"] for r in csv.DictReader(f) if r["kind"] == a.kind and r["status"] in ("approved", "winner")
                        and r.get("source", "generate") != "user" and r["id"] not in ids]
        if not ids: sys.exit("No modules: give ids or --kind")
        script(ws, ids, a.chunk)
    else:
        split(ws, a.wav)


if __name__ == "__main__":
    main()
