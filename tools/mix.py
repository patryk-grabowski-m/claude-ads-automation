"""Soundtrack: voice-over + music, no sound effects.
- Voice-over lines are cut from the recording, de-essed, loudness-matched (K-weighted, gated) and placed on the timeline.
- Music (spec.music.file, relative to the workspace) is ducked under the voice and faded in/out.
- Without a music file a quiet generated pad is used (placeholder, royalty-free, good for drafts).
Called by render.py: build(meta, out_wav, base=<workspace>)."""
import subprocess, wave, pathlib
import numpy as np
import imageio_ffmpeg

SR = 48000
FF = imageio_ffmpeg.get_ffmpeg_exe()
RNG = np.random.default_rng(5)


def n_(d): return max(1, int(round(d * SR)))
def tt(d): return np.arange(n_(d)) / SR
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)


def filt(x, lo=None, hi=None, order=2):
    N = 1 << int(np.ceil(np.log2(len(x) + 64)))
    X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR); H = np.ones_like(f)
    if hi: H *= 1 / np.sqrt(1 + (f / hi) ** (2 * order))
    if lo: H *= 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    return np.fft.irfft(X * H, N)[:len(x)]


def deess(x, max_gr=9.0, slope=0.8, thr_rel=10.0, eq=True):
    """De-esser for sibilants (s, sh, ch) + gentle EQ.
    21 ms STFT: when energy above 2 kHz exceeds the low band (a voiceless sibilant) and is loud, the top band
    (from ~2 kHz) is turned down dynamically, max max_gr dB. Static EQ: -1.5 dB around 3.5 kHz, -2 dB above 7 kHz."""
    N, hop = 1024, 256
    if len(x) < N * 2: return x
    w = np.hanning(N)
    pad = np.concatenate([np.zeros(N), x, np.zeros(N)])
    nf = (len(pad) - N) // hop + 1
    idx = np.arange(N)[None, :] + hop * np.arange(nf)[:, None]
    X = np.fft.rfft(pad[idx] * w, axis=1)
    f = np.fft.rfftfreq(N, 1 / SR)
    P = np.abs(X) ** 2
    hiB, loB = f >= 2000, (f >= 80) & (f < 1000)
    eh = 10 * np.log10(P[:, hiB].sum(1) + 1e-12); el = 10 * np.log10(P[:, loB].sum(1) + 1e-12)
    et = 10 * np.log10(P.sum(1) + 1e-12)
    ref = np.percentile(et[et > et.max() - 40], 90)            # speech level of this line
    fric = np.clip((eh - el + 3) / 6, 0, 1)                     # 0 = vowel, 1 = sibilant
    gr = np.clip(slope * (eh - (ref - thr_rel)), 0, max_gr) * fric
    gr = np.maximum.reduce([np.roll(gr, k) for k in (-2, -1, 0, 1, 2)])   # hold ±10 ms
    a = np.zeros_like(gr); r = 0.0                              # smoothing: fast attack, slower release
    for i, g in enumerate(gr): r = g if g > r else r + (g - r) * 0.35; a[i] = r
    band = np.clip((f - 1500) / 700, 0, 1)                      # soft band edge 1.5–2.2 kHz
    G = 10 ** (-(a[:, None] * band[None, :]) / 20)
    if eq:
        stat = -1.5 * np.exp(-0.5 * ((np.log2(np.maximum(f, 1) / 3500)) / 0.45) ** 2) - 2.0 / (1 + np.exp(-(f - 7000) / 600))
        G = G * (10 ** (stat / 20))[None, :]
    Y = np.fft.irfft(X * G, N, axis=1) * w
    out = np.zeros(len(pad)); nrm = np.zeros(len(pad))
    np.add.at(out, idx, Y); np.add.at(nrm, idx, np.broadcast_to(w ** 2, Y.shape))
    return (out / np.maximum(nrm, 1e-6))[N:N + len(x)]


def speech_loud(x):
    """Speech loudness like LUFS (simplified K-weighting + gating), in dB."""
    N = 1 << int(np.ceil(np.log2(len(x) + 64)))
    X = np.fft.rfft(x, N); f = np.fft.rfftfreq(N, 1 / SR)
    H = 1 / np.sqrt(1 + (60 / np.maximum(f, 1e-3)) ** 4) * 10 ** ((4.0 * f ** 2 / (f ** 2 + 1681.0 ** 2)) / 20)
    y = np.fft.irfft(X * H, N)[:len(x)]
    h, hop = int(0.4 * SR), int(0.1 * SR)
    bl = np.array([np.mean(y[i:i + h] ** 2) for i in range(0, max(1, len(y) - h), hop)])
    db = 10 * np.log10(bl + 1e-12)
    return 10 * np.log10(bl[db > db.max() - 20].mean() + 1e-12)


def decode(path, ch=1):
    raw = subprocess.run([FF, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    return a.reshape(-1, ch) if ch > 1 else a


def add(buf, y, at, g=1.0):
    i = n_(at) if at > 0 else 0
    if i >= len(buf): return
    y = y[:len(buf) - i]; buf[i:i + len(y)] += y * g


def reverb(x, secs=2.6, seed=0):
    r = np.random.default_rng(seed); t = tt(secs)
    ir = filt(r.standard_normal(len(t)), hi=4500) * np.exp(-t * 2.2); ir /= np.sqrt(np.sum(ir ** 2))
    N = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]


def saw(f, t, ph=0.0): return 2 * ((t * f + ph) % 1.0) - 1


def pad(freqs, d):
    t = tt(d); L = np.zeros_like(t); R = np.zeros_like(t)
    for j, f in enumerate(freqs):
        for k, c in enumerate((-7, -2, 3, 8)):
            v = saw(f * 2 ** (c / 1200), t, ph=(j * 0.31 + k * 0.17) % 1)
            (L if k % 2 == 0 else R)[:] += v
    env = np.minimum(1, t / 1.6) * np.clip((d - t) / 1.8, 0, 1)
    return filt(L, hi=900) * env, filt(R, hi=900) * env


def keys(f, d=3.0):
    """soft electric piano"""
    t = tt(d)
    y = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 2.5) + 0.06 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 4))
    return y * np.exp(-t * 1.1) * np.minimum(1, t / 0.008)


# Dmaj9 – Bm7 – Gmaj7 – A6/9: calm and warm, one chord every 4 s
PROG = [(38, [62, 66, 69, 73, 76]), (35, [59, 62, 66, 69, 73]), (31, [55, 59, 62, 66, 71]), (33, [57, 61, 64, 66, 71])]


def calm_bed(total, D):
    bar = 4.0
    padL = np.zeros(total); padR = np.zeros(total); kb = np.zeros(total); sub = np.zeros(total)
    for b in range(int(np.ceil(D / bar)) + 1):
        tb = b * bar; root, ch = PROG[b % 4]
        L, R = pad([hz(m) for m in ch[:4]], bar + 1.8)
        add(padL, L, tb); add(padR, R, tb)
        add(sub, np.sin(2 * np.pi * hz(root + 12) * tt(bar + 0.5)) * np.minimum(1, tt(bar + 0.5) / 1.0) * np.clip((bar + 0.5 - tt(bar + 0.5)) / 1.0, 0, 1), tb)
        notes = [ch[1] + 12, ch[3], ch[2] + 12, ch[4]]
        for i, m in enumerate(notes):  # gentle arpeggio: one note per second
            add(kb, keys(hz(m)), tb + i * 1.0, 0.55 if i == 0 else 0.4)
    rv = reverb(kb * 0.6 + (padL + padR) * 0.15, seed=1)
    L = padL * 0.05 + kb * 0.05 + sub * 0.05 + rv * 0.05
    R = padR * 0.05 + kb * 0.045 + sub * 0.05 + reverb(kb * 0.6 + (padL + padR) * 0.15, seed=2) * 0.05
    return L, R


def build(meta, out_path, music=None, base=None):
    base = pathlib.Path(base or ".")
    D = meta["duration"]; total = n_(D)
    # --- voice-over
    vo = np.zeros(total); env = np.zeros(total)
    mmv = meta.get("music") or {}
    segs = []
    for v in meta.get("vo", []):
        x = decode(base / v["file"])
        a, d = n_(v["start"]), n_(v["dur"])
        seg = filt(x[max(0, a - n_(0.04)): a + d + n_(0.12)], lo=70)
        if mmv.get("deess"): seg = deess(seg)
        segs.append(seg)
    if mmv.get("voNorm") == "lufs":
        # match perceived loudness (K-weighted, speech only); voNormAmt < 1 keeps part of the natural
        # dynamics (a softly spoken line is not pushed all the way up to the others)
        Ls = [speech_loud(sg) for sg in segs]; Lm = float(np.mean(Ls)); k = float(mmv.get("voNormAmt", 1.0))
        gains = [10 ** ((-18.6 - (Lm + k * (L - Lm))) / 20) for L in Ls]
    else:
        gains = [0.11 / np.sqrt(np.mean(sg ** 2) + 1e-12) for sg in segs]  # match line loudness (RMS)
    for v, seg, g in zip(meta.get("vo", []), segs, gains):
        seg = seg * g * float(mmv.get("voGain", 1.0)) * 10 ** (float((mmv.get("voGainDb") or {}).get(v.get("id"), 0)) / 20)
        add(vo, seg, v["t"] - 0.04)
        i0 = n_(v["t"] - 0.15); i1 = n_(v["t"] + v["dur"] + 0.25)
        env[max(0, i0):min(total, i1)] = 1
    # smoothed envelope for ducking the music under the voice
    k = n_(0.35)  # moving average via cumulative sum (np.convolve is very slow at this length)
    c = np.concatenate([[0.0], np.cumsum(env)])
    lo = np.clip(np.arange(total) - k // 2, 0, total); hi = np.clip(lo + k, 0, total)
    env = (c[hi] - c[lo]) / k
    duck = 1 - 0.6 * env
    # --- music: --music file or meta.music.file; otherwise the generated placeholder pad
    mus = music or (meta.get("music") or {}).get("file")
    if mus:
        mp = pathlib.Path(mus); mp = mp if mp.is_absolute() else base / mp
        m = decode(mp, 2); mL = np.zeros(total); mR = np.zeros(total); off = n_((meta.get("music") or {}).get("offset", 0) or 0)
        m = m[off:]
        edit = (meta.get("music") or {}).get("edit")
        if edit:  # bar edit: [from, to] (s) slices joined in order with a short equal-power crossfade
            xf = n_(0.012); fade = np.linspace(0, 1, xf)[:, None]; out = None
            for a, b in edit:
                seg = m[n_(a): (n_(b) if b is not None else len(m)) + xf]
                if out is None: out = seg.copy(); continue
                join = out[-xf:] * np.cos(fade * np.pi / 2) + seg[:xf] * np.sin(fade * np.pi / 2)
                out = np.concatenate([out[:-xf], join, seg[xf:]])
            m = out
        c = min(total, len(m))
        mL[:c] = m[:c, 0]; mR[:c] = m[:c, 1]
        mL *= 0.45; mR *= 0.45
        duck = 1 - float((meta.get("music") or {}).get("duck", 0.5)) * env  # about 6 dB under the voice by default
    else:
        mL, mR = calm_bed(total, D)
        mL *= 0.55; mR *= 0.55  # placeholder pad well under the voice
    mm = meta.get("music") or {}
    fade = np.ones(total); fi = max(1, n_(mm.get("fadeIn", 1.2))); fo = max(1, n_(mm.get("fadeOut", 2.0)))
    fade[:fi] = np.linspace(0, 1, fi) ** 2; fade[-fo:] = np.linspace(1, 0, fo) ** 1.5
    mL *= duck * fade; mR *= duck * fade
    L = vo + mL; R = vo + mR
    st = np.stack([L, R], 1)
    pk = np.max(np.abs(st)) or 1
    st = st / pk * 1.2
    st = np.tanh(st) / np.tanh(1.2) * 0.89
    mf = n_(float((meta.get("music") or {}).get("masterFadeIn", 0)))
    if mf > 1:  # soft fade-in of the whole mix (voice + music)
        st[:mf] *= (np.sin(np.linspace(0, np.pi / 2, mf)) ** 2)[:, None]
    pcm = (np.clip(st, -1, 1) * 32767).astype("<i2")
    pathlib.Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return out_path


