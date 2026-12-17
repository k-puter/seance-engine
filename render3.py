#!/usr/bin/env python3
"""
render3.py — Machine Seance III: composed WITH the diary, not just audited by it.
Iteration loop: render a candidate -> specdiary it -> look -> mutate params -> repeat.

Usage:
  ~/venv/bin/python render3.py <candidate_number> <param_file.json> <out.wav>

Param file is a JSON dict of the voice parameters. Each candidate is a snapshot of
one point in the composition search. The iteration log lives in compose_v3.md.
"""
import json, sys, os
import numpy as np
import soundfile as sf

SR = 44100
DUR = 20.0  # candidates are 20s sketches; final render sets p['dur']
N = int(SR * DUR)
t = np.arange(N) / SR


def load_signals():
    """Validated sources (all re-harvested post DC-purge, session 3)."""
    d = "signals2"
    s = {}
    for name in ["temps", "load"]:
        fn = os.path.join(d, f"{name}.npy")
        if os.path.exists(fn):
            s[name] = np.load(fn)
    return s


def ac(a, sr):
    """Rough spectral centroid (visual check helper, not a hearing substitute)."""
    sp = np.abs(np.fft.rfft(a))
    f = np.fft.rfftfreq(len(a), 1 / sr)
    return float((sp * f).sum() / max(sp.sum(), 1e-12))


def normalize(x, peak=0.85):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def soft_clip(x, drive=1.0):
    """Asymmetric-ish tanh soft clip; drive>1 adds harmonics (the 'buzz' from 02b)."""
    return np.tanh(x * drive) / np.tanh(drive)


def env_follow(x, win):
    """Simple envelope follower via moving max-abs, for gating/pitch modulation."""
    k = np.ones(win) / win
    return np.convolve(np.abs(x), k, mode="same")


def build_voice(sig, p):
    """
    sig: normalised source signal for THIS voice (same length as t).
    p: dict with keys:
      mode: 'fm' | 'am' | 'both'
      carrier: base carrier freq in Hz (may be swept by source value)
      sweep: how many Hz the carrier swings with the source
      modidx: FM modulation index
      modratio: modulator = carrier*modratio
      drive: soft clip drive
      level: output gain
      source: which signal file drives this voice
      detrend: 'global' | 'slow' | 'cum'
    """
    mode = p.get("mode", "fm")
    f0 = p["carrier"]
    sweep = p.get("sweep", 0.0)
    idx = p.get("modidx", 0.0)
    ratio = p.get("modratio", 2.0)
    drive = p.get("drive", 1.0)

    # source -> frequency deviation (FM) and/or amplitude (AM)
    dev = sig * sweep
    phase = 2 * np.pi * np.cumsum(f0 + dev) / SR
    carrier = np.sin(phase)

    out = carrier
    if mode in ("fm", "both") and idx > 0:
        mod_phase = 2 * np.pi * np.cumsum((f0 + dev) * ratio) / SR
        modulator = np.sin(mod_phase)
        out = np.sin(phase + idx * modulator)

    if mode in ("am", "both"):
        am = 0.5 + 0.5 * sig
        out = out * am

    out = soft_clip(out, drive)
    return out * p.get("level", 1.0)


def main():
    cand = sys.argv[1]
    pfile = sys.argv[2]
    wav = sys.argv[3]
    p = json.load(open(pfile))
    global DUR, N, t
    if "dur" in p:
        DUR = float(p["dur"])
        N = int(SR * DUR)
        t = np.arange(N) / SR
    sigs = load_signals()
    mix = np.zeros(N)
    for voice in p["voices"]:
        src = sigs[voice["source"]]
        idx = np.linspace(0, len(src) - 1, N)
        sig = np.interp(idx, np.arange(len(src)), src)
        sig = sig / (np.max(np.abs(sig)) + 1e-12)
        dt = voice.get("detrend", p.get("detrend", "global"))
        if dt == "global":
            sig = sig - np.mean(sig)   # kills DC and slow trends (fine for jitter/load)
        elif dt == "slow":
            sig = sig - sig.min()      # keep shape incl. crescendo, drop offset
        elif dt == "cum":              # cumulative heat: monotonic rise 0->1
            c = np.cumsum(np.clip(sig, 0, None))
            sig = (c - c.min()) / (c.max() - c.min() + 1e-12)
        elif dt == "cool":             # temperature FALLING: the machine exhaling
            d = np.diff(sig, prepend=sig[:1])
            fall = np.clip(-d, 0, None)
            k = max(1, len(fall) // (voice.get('smooth_div', 200)))
            fall = np.convolve(fall, np.ones(k) / k, mode="same")
            sig = fall / (fall.max() + 1e-12)
        sh = voice.get("shape")
        if sh:
            sig = sig ** sh
        mix += build_voice(sig, voice)

    mix = normalize(mix)
    sf.write(wav, mix.astype(np.float32), SR)
    # quick stats for the log
    print(json.dumps({
        "candidate": cand, "rms_db": round(20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12), 1),
        "peak_db": round(20 * np.log10(np.max(np.abs(mix)) + 1e-12), 1),
        "centroid_hz": round(ac(mix, SR), 1),
    }))


if __name__ == "__main__":
    main()
