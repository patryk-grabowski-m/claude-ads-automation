"""Music analysis: tempo (BPM), beat grid, energy per beat (where the drop is).

  python beats.py <workspace>/music/track.mp3        # -> track.beats.json + track.energy.png next to the file

Use the result for spec.music: bpm, and drop = the second (on the video timeline) where the energy jumps,
so that scene cuts ("g:N" times) land on the music.
It also lists the real hits (kick and snare onsets) with their position on the grid: many tracks are
syncopated, so hits often fall between eighth notes (e.g. "g:5.5"). Sync big visual events to these hits,
not to a straight metronome grid.
"""
import json, subprocess, sys, pathlib
import numpy as np
import imageio_ffmpeg
from PIL import Image, ImageDraw

SR = 22050
src = pathlib.Path(sys.argv[1])
raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(src), "-vn", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
dur = len(x) / SR

# onset envelope (spectral flux) every 512 samples
hop, N = 512, 2048
win = np.hanning(N)
frames = 1 + (len(x) - N) // hop
spec = np.abs(np.fft.rfft(np.stack([x[i * hop:i * hop + N] * win for i in range(frames)]), axis=1))
flux = np.maximum(0, np.diff(np.log1p(spec * 10), axis=0)).sum(1)
flux = np.concatenate([[0], flux]); flux = (flux - flux.mean()) / (flux.std() + 1e-9)
fps = SR / hop

# tempo from autocorrelation (70–180 BPM), preferring around 115
ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
bpms = 60 * fps / np.maximum(np.arange(len(ac)), 1)
score = ac * ((bpms >= 70) & (bpms <= 180)) * np.exp(-0.5 * (np.log2(np.maximum(bpms, 1) / 115) / 0.9) ** 2)
lag = int(np.argmax(score))
best = None   # refine: fit a beat grid
for b in np.arange(60 * fps / (lag + 1), 60 * fps / (lag - 1) if lag > 1 else 200, 0.05):
    period = 60 / b
    for off in np.arange(0, period, 0.005):
        idx = np.clip((np.arange(off, dur, period) * fps).astype(int), 0, len(flux) - 1)
        s = flux[idx].sum()
        if best is None or s > best[0]: best = (s, b, off)
_, bpm, off = best
period = 60 / bpm
beats = np.arange(off, dur, period)

# energy (RMS) per beat; the drop is the biggest jump in energy
rms = np.array([np.sqrt(np.mean(x[int(b * SR):int((b + period) * SR)] ** 2) + 1e-12) for b in beats])
db = 20 * np.log10(rms + 1e-9)
sm = np.convolve(db, np.ones(4) / 4, mode="same")
jump = np.concatenate([[0], sm[4:] - sm[:-4], [0, 0, 0]])[:len(sm)]
drop = float(beats[int(np.argmax(jump))]) if len(beats) > 8 else float(off)
phase = max(range(4), key=lambda p: flux[np.clip((beats[p::4] * fps).astype(int), 0, len(flux) - 1)].sum())
bars = beats[phase::4]
# real hits: onsets in the kick (30–150 Hz) and snare (1.5–5 kHz) bands, strongest first per 0.12 s
hop2, N2 = 256, 1024
win2 = np.hanning(N2)
fr2 = 1 + (len(x) - N2) // hop2
S2 = np.abs(np.fft.rfft(np.stack([x[i * hop2:i * hop2 + N2] * win2 for i in range(fr2)]), axis=1))
f2 = np.fft.rfftfreq(N2, 1 / SR); fps2 = SR / hop2
hits = []
for kind, lo_, hi_ in (("kick", 30, 150), ("snare", 1500, 5000)):
    e = np.log1p(S2[:, (f2 >= lo_) & (f2 < hi_)].sum(1) * 5); dd = np.maximum(0, np.diff(e, prepend=e[0]))
    dd = dd / (np.percentile(dd, 99) + 1e-9); last = -1
    for i in range(1, len(dd) - 1):
        if dd[i] > 0.6 and dd[i] >= dd[i - 1] and dd[i] >= dd[i + 1] and i / fps2 - last > 0.12:
            last = i / fps2; hits.append({"t": round(last, 3), "kind": kind, "strength": round(float(min(dd[i], 2)), 2)})
hits.sort(key=lambda h: h["t"])

out = {"file": src.name, "duration": round(dur, 3), "bpm": round(float(bpm), 2), "first_beat": round(float(off), 4), "period": round(float(period), 5),
       "drop_guess": round(drop, 3), "bars": [round(float(b), 3) for b in bars], "beat_db": [round(float(v), 1) for v in db],
       "hits": hits, "hits_note": "t = seconds in the track; g = (t - drop) / (30 / bpm) once you know where the drop sits on the video timeline"}
src.with_suffix(".beats.json").write_text(json.dumps(out), encoding="utf-8")

W, H = 1600, 360   # energy plot with bar lines
img = Image.new("RGB", (W, H), (20, 22, 30)); d = ImageDraw.Draw(img)
sx = lambda t: int(t / dur * (W - 40)) + 20
lo, hi = db.min(), db.max()
for i, b in enumerate(beats):
    d.line([(sx(b), H - 40), (sx(b), H - 40 - int((db[i] - lo) / (hi - lo + 1e-9) * (H - 80)))], fill=(201, 164, 110), width=2)
for b in bars: d.line([(sx(b), 20), (sx(b), H - 40)], fill=(70, 80, 110), width=1)
for s in range(0, int(dur) + 1, 5): d.text((sx(s) - 6, H - 30), f"{s}s", fill=(200, 200, 200))
img.save(src.with_suffix(".energy.png"))
print(f"duration {dur:.2f} s, BPM {bpm:.2f}, first beat {off:.3f} s, drop around {drop:.2f} s")
print("bars:", " ".join(f"{b:.2f}" for b in bars[:30]))
eighth = 30 / bpm
print("kick hits after the drop, as g (eighths from the drop):",
      " ".join(f"{(h['t'] - drop) / eighth:.1f}" for h in hits if h["kind"] == "kick" and drop <= h["t"] < drop + 20))
