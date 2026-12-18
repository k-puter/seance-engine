#!/usr/bin/env python
"""doodle_log.py — Doodle Synth with a musical (log-frequency) y-axis.

Upgrade to doodle.py: rows are no longer FFT bins. Row r (0 = bottom) maps to

    f(r) = FMIN * (FMAX/FMIN) ** (r / (ROWS-1))

so equal vertical distances are equal *pitch* intervals (default: FMIN=55 Hz,
FMAX=7040 Hz -> 7 octaves; ROWS=513 -> ~13.7 cents/row, roughly 1/7 tone).

Synthesis change: the drawing drives a bank of sinusoidal partials, one per
row, each with its own frequency and its own phase accumulator that advances
by 2*pi*f*hop/sr per frame. Coherence between frames is preserved (strokes
slide, they don't retrigger), which was the whole point of the original
phase-advance design — it just had to become per-partial instead of per-bin.

No numpy (system python has none; the venv copy isn't needed for this).
"""
import json, math, random, struct, sys

FMIN = 55.0
FMAX = 7040.0

def row_freq(r, rows, fmin=FMIN, fmax=FMAX):
    return fmin * (fmax / fmin) ** (r / (rows - 1))

def render(spec):
    sr    = spec.get("sr", 22050)
    W     = spec["frames"]
    H     = spec.get("bins", 513)
    win   = 2 * (H - 1)
    hop   = win // 4
    seed  = spec.get("seed", 0)
    total = hop * (W - 1) + win
    fmin  = spec.get("fmin", FMIN)
    fmax  = spec.get("fmax", FMAX)

    # 1. rasterize strokes into the row x frame amplitude image
    #    (y measured DOWN from top of picture; top = HIGH pitch, as before)
    img = [[0.0] * W for _ in range(H)]
    for s in spec["strokes"]:
        x0, y0, x1, y1 = s["x0"], s["y0"], s["x1"], s["y1"]
        w = s.get("w", 2); a = s.get("a", 0.9)
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 4))
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            for dy in range(-w, w + 1):
                xi, yi = int(round(x)), int(round(y + dy))
                if 0 <= xi < W and 0 <= yi < H:
                    fall = max(0.0, 1.0 - abs(dy) / (w + 1.0))
                    row = H - 1 - yi       # row 0 = bottom of picture = FMIN
                    img[row][xi] = max(img[row][xi], a * fall)

    # 2. partial bank: one sinusoid per row, log-mapped frequency
    freqs = [row_freq(r, H, fmin, fmax) for r in range(H)]
    dphi  = [2 * math.pi * f * hop / sr for f in freqs]   # per-frame advance

    hann = [0.5 * (1 - math.cos(2 * math.pi * n / (win - 1))) for n in range(win)]
    wnorm = [0.0] * total
    for fi in range(W):
        off = fi * hop
        for n in range(win):
            wnorm[off + n] += hann[n] ** 2

    rng = random.Random(seed)
    phase = [rng.uniform(0, 2 * math.pi) for _ in range(H)]

    out = [0.0] * total
    for fi in range(W):
        off = fi * hop
        # per-row amplitude: own pixel, or half of the brighter neighbour
        # (pitch-space smear, ~13.7 cents either side — the log-axis twin of
        # the original bin smear, kept so column edges don't comb)
        amp = [0.0] * H
        for r in range(H):
            a = img[r][fi]
            if r > 0:     a = max(a, 0.5 * img[r - 1][fi])
            if r < H - 1: a = max(a, 0.5 * img[r + 1][fi])
            amp[r] = a
        for r in range(H):
            m = amp[r]
            if m <= 0.004:
                continue
            f = freqs[r]; ph = phase[r]
            w_n = 2 * math.pi * f / sr
            for n in range(win):
                if off + n >= total: break
                out[off + n] += m * hann[n] * math.cos(w_n * n + ph)
            phase[r] = (phase[r] + dphi[r]) % (2 * math.pi)  # once per frame
    for i in range(total):
        w = wnorm[i]
        out[i] = out[i] / w if w > 1e-9 else 0.0
    # second-moment correction: overlap-add of windowed partials under-covers
    # by a frequency-dependent factor; renormalize by measured peak instead.
    peak = max(abs(v) for v in out) or 1.0
    g = 0.9 / peak
    out = [v * g for v in out]
    return out, sr

def write_wav(path, x, sr):
    pcm = b''.join(struct.pack('<h', int(max(-1, min(1, s)) * 32000)) for s in x)
    hdr = (b'RIFF' + struct.pack('<I', 36 + len(pcm)) + b'WAVE' + b'fmt ' +
           struct.pack('<IHHIIHH', 16, 1, 1, sr, sr, 2, 16) +
           b'data' + struct.pack('<I', len(pcm)))
    open(path, 'wb').write(hdr + pcm)

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    out_path = sys.argv[2] if len(sys.argv) > 2 else "/tmp/doodle_log.wav"
    x, sr = render(spec)
    write_wav(out_path, x, sr)
    print(f"wrote {out_path}: {len(x)/sr:.2f}s, {len(spec['strokes'])} strokes")
