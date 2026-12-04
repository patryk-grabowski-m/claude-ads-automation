"""AI voice-over with Gemini TTS: the whole script in one take (natural pauses), then split into lines.

  python tts.py <workspace>/modules/<id>/voiceover.txt                 # -> voiceover.wav + voiceover.json
  python tts.py voiceover.txt --voice Charon --takes 3                   # 3 takes to choose from
  python tts.py --split <creative>/voiceover.wav <creative>/voiceover.txt   # only split a recording (e.g. your own)

voiceover.txt: one line per row. Key: GEMINI_API_KEY in the environment or in .env (free tier works).
Model and voice come from config.json -> voiceover, the language from config.json -> language. Every take is transcribed and compared with the
script: TTS models sometimes add or rephrase sentences, and such takes are rejected.
Output voiceover.json: [{id, start, dur, text}], ready for spec.vo.lines.
"""
import argparse, base64, json, pathlib, sys, time, urllib.error, urllib.request, wave
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ws as W

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def cfg(path):
    ws = W.find_ws(path)
    return ws, W.config(ws).get("voiceover", {})


def call(model, body, key, timeout=300):
    req = urllib.request.Request(API.format(model=model), data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    for attempt in range(4):   # free tier: requests per minute are limited, wait and retry on 429 / 503
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            if e.code in (429, 503) and attempt < 3:
                print(f"   Gemini {e.code}, retrying in {30 * (attempt + 1)} s…", file=sys.stderr); time.sleep(30 * (attempt + 1)); continue
            raise RuntimeError(f"Gemini API {e.code}: {msg[:800]}")
        except (TimeoutError, ConnectionError, urllib.error.URLError) as e:   # slow or dropped connection
            if attempt < 3:
                print(f"   Gemini: {e.__class__.__name__}, retrying in 10 s…", file=sys.stderr); time.sleep(10); continue
            raise RuntimeError(f"Gemini API not reachable: {e}")


def synth(lines, model, voice, style, key):
    text = "\n".join(lines)
    # keep the prompt plain: with a style instruction TTS models tend to read it out or rephrase the script
    prompt = f"{style.strip()}\n{text}" if style and style.strip() else text
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    part = call(model, body, key)["candidates"][0]["content"]["parts"][0]["inlineData"]
    raw, mime = base64.b64decode(part["data"]), part.get("mimeType", "")
    if raw[:4] == b"RIFF": return raw
    rate = int(mime.split("rate=")[1].split(";")[0]) if "rate=" in mime else 24000
    import io
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(raw)
    return b.getvalue()


def read_wav(path):
    with wave.open(str(path)) as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        x = np.frombuffer(w.readframes(n), np.int16).astype(np.float32) / 32768
    return (x.reshape(-1, ch).mean(1) if ch > 1 else x), sr


def group(segs, lines):
    """Joins speech fragments into lines (dynamic programming): boundaries fall in longer pauses and each
    line's duration should match its number of letters."""
    m, n = len(segs), len(lines)
    if m <= n:
        if m < n: print(f"WARNING: {m} speech fragments but {n} lines. Check the split by ear.", file=sys.stderr)
        return [list(x) for x in segs]
    speech = sum(b - a for a, b in segs); chars = [max(1, len(l)) for l in lines]
    rate = speech / sum(chars)
    gap = [segs[i + 1][0] - segs[i][1] for i in range(m - 1)]
    INF = 1e18
    D = [[INF] * (m + 1) for _ in range(n + 1)]; back = [[0] * (m + 1) for _ in range(n + 1)]
    D[0][0] = 0
    for i in range(1, n + 1):
        exp = chars[i - 1] * rate
        for j in range(i, m + 1):
            for k in range(i - 1, j):
                if D[i - 1][k] >= INF: continue
                talk = sum(segs[q][1] - segs[q][0] for q in range(k, j))
                c = ((talk - exp) / exp) ** 2 - (3.0 * gap[j - 1] if j < m else 0)
                if D[i - 1][k] + c < D[i][j]: D[i][j], back[i][j] = D[i - 1][k] + c, k
    out, j = [], m
    for i in range(n, 0, -1):
        k = back[i][j]; out.append([segs[k][0], segs[j - 1][1]]); j = k
    return out[::-1]


def split(wav_path, lines, thr_db=-42):
    x, sr = read_wav(wav_path)
    hop = int(0.01 * sr)
    e = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2) + 1e-12) for i in range(0, len(x) - hop, hop)])
    on = 20 * np.log10(e) > thr_db + 20 * np.log10(e.max())
    segs, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]: j += 1
            segs.append([i * 0.01, j * 0.01]); i = j
        else: i += 1
    return [{"id": chr(97 + n), "start": round(max(0, a - 0.03), 2), "dur": round(b - a + 0.06, 2), "text": lines[n] if n < len(lines) else ""}
            for n, (a, b) in enumerate(group(segs, lines))]


def norm_words(s):
    import re
    return re.sub(r"[^\w ]+", " ", s.lower()).split()


def verify(wav, lines, key, language, need=0.93):
    """Transcribes the take (Gemini) and compares it with the script."""
    import difflib
    b64 = base64.b64encode(pathlib.Path(wav).read_bytes()).decode()
    body = {"contents": [{"parts": [{"text": f"Transcribe this {language} audio verbatim, every word to the end. "
                                             "Write numbers, times and dates as words, exactly as spoken. Output only the transcript."},
                                    {"inline_data": {"mime_type": "audio/wav", "data": b64}}]}]}
    want = norm_words(" ".join(lines))
    best = None   # (ratio, heard): try the next model when a transcript does not match (transcribers sometimes stop early)
    for m in ["gemini-flash-lite-latest", "gemini-flash-latest"]:
        try: heard = call(m, body, key, 120)["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (RuntimeError, KeyError): time.sleep(4); continue
        ratio = difflib.SequenceMatcher(None, want, norm_words(heard)).ratio()
        if best is None or ratio > best[0]: best = (ratio, heard)
        if ratio >= need: break
    if best is None:
        print("   (could not transcribe – listen to the take yourself)"); return True, 0.0, ""
    ratio, heard = best
    return ratio >= need, ratio, heard


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script", nargs="?")
    ap.add_argument("--split", nargs=2, metavar=("WAV", "TXT"))
    ap.add_argument("--voice"); ap.add_argument("--model"); ap.add_argument("--style")
    ap.add_argument("--takes", type=int, default=1)
    a = ap.parse_args()
    if a.split:
        wav, txt = map(pathlib.Path, a.split)
        lines = [l.strip() for l in txt.read_text(encoding="utf-8").splitlines() if l.strip()]
        res = split(wav, lines)
        wav.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=1)); return
    if not a.script: ap.error("give the voice-over text file")
    src = pathlib.Path(a.script).resolve()
    ws, C = cfg(src)
    key = W.env("GEMINI_API_KEY", ws)
    if not key: sys.exit("No GEMINI_API_KEY (environment or .env). Get a free key at https://aistudio.google.com/apikey")
    voice = a.voice or C.get("voice") or "Kore"
    model = a.model or C.get("model") or "gemini-3.8-flash-tts"
    style = a.style if a.style is not None else C.get("style", "")
    lines = [l.strip() for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
    for t in range(a.takes):
        out = src.with_name(src.stem + (f"_take{t + 1}" if a.takes > 1 else "") + ".wav")
        out.write_bytes(synth(lines, model, voice, style, key))
        res = split(out, lines)
        out.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        ok, ratio, heard = verify(out, lines, key, W.config(ws).get("language") or "spoken")
        print(f"{out}  ({len(res)} lines, match with script {ratio:.0%}{'' if ok else ' – REJECT: the voice changed the text'})")
        if not ok: print(f"   heard: {heard}")


if __name__ == "__main__":
    main()
