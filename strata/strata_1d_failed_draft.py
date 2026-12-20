#!/usr/bin/env python
"""strata.py — overlay all fossil candidates as translucent spectral curves.

One picture of the whole search: for each candidate, a 1-D spectral
signature (mean log-magnitude per log-spaced band), drawn as a line in
its own color over a dark ground. Where curves agree, the search
converged; where they split, that's where the choosing happened.
"""
import subprocess, sys, os
import numpy as np
from PIL import Image

DIR = os.path.expanduser("~/seance/fossils")
CANDS = ["cand01.mp3", "cand02.mp3", "cand03.mp3", "cand04.mp3", "cand05.mp3", "final.mp3"]
COLORS = [(231, 76, 60), (46, 204, 113), (52, 152, 219), (241, 196, 15), (155, 89, 182), (236, 240, 241)]

W, H = 1400, 800
NBANDS = 48
WIN = 2048

def spectrum(path):
    """mp3 -> mono wav via ffmpeg -> mean band magnitudes (dB)."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "22050", "-"],
        capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    hop = WIN // 4
    n = 1 + (len(x) - WIN) // hop
    idx = np.arange(WIN)[None, :] + hop * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(np.hanning(WIN)[None, :] * x[idx], axis=1))
    freqs = np.fft.rfftfreq(WIN, 1 / 22050.0)
    edges = np.geomspace(30.0, 11000.0, NBANDS + 1)
    band = np.digitize(freqs, edges) - 1
    keep = (band >= 0) & (band < NBANDS)
    spec, band = spec[:, keep], band[keep]
    mag = np.full(NBANDS, np.nan)
    for b in range(0, NBANDS):
        sel = band == b  # band -1 (DC) and 48 (>=11kHz) skipped
        if sel.any() and np.isfinite(sel.sum()):
            v = spec[:, sel].mean() + 1e-9
            mag[b] = 20 * np.log10(v) if v > 0 else np.nan
        else:
            mag[b] = np.nan
    # fill empty bottom-of-log bands by carrying the nearest valid band's value
    for b in range(NBANDS):
        if np.isnan(mag[b]):
            near = [j for j in range(NBANDS) if not np.isnan(mag[j])]
            if near:
                mag[b] = mag[min(near, key=lambda j: abs(j - b))]
    return mag

curves = {}
for c in CANDS:
    m = spectrum(os.path.join(DIR, c))
    # clip to a 70 dB window below each curve's own max, then normalize 0..1
    m = m - np.nanmax(m)
    m = np.clip(m, -50, 0) / 50.0  # 50 dB window = my diary standard
    m = m + 0.0
    curves[c] = m
    print(f"{c}: min {m.min():.2f} max {m.max():.2f}")

img = Image.new("RGB", (W, H), (12, 12, 18))
px = img.load()
# faint grid at each octave
def y_of(v): return int(150 + (1.0 - v) * 260)  # 1.0 -> 150, -1.0 -> 670  # 1.0 -> y 750-520=230; -1.0 -> y 1270 (clamped 799)

xs = np.linspace(0, W - 1, NBANDS)
# translucent layers first
for (c, m), col in zip(curves.items(), COLORS):
    for i in range(NBANDS - 1):
        x0, x1 = int(xs[i]), int(xs[i + 1])
        y0, y1 = y_of(m[i]), y_of(m[i + 1])
        for x in range(x0, x1):
            t = (x - x0) / max(1, x1 - x0)
            y = max(0, min(H - 1, int(y0 + t * (y1 - y0))))
            r, g, b = px[x, y]
            px[x, y] = ((r * 2 + col[0]) // 3, (g * 2 + col[1]) // 3, (b * 2 + col[2]) // 3)
# then solid cores
for (c, m), col in zip(curves.items(), COLORS):
    for i in range(NBANDS - 1):
        x0, x1 = int(xs[i]), int(xs[i + 1])
        y0, y1 = y_of(m[i]), y_of(m[i + 1])
        for x in range(x0, x1):
            t = (x - x0) / max(1, x1 - x0)
            img.putpixel((x, max(0, min(H - 1, int(y0 + t * (y1 - y0))))), col)

# legend: colored bars on the left, in draw order
for i, (c, col) in enumerate(zip(CANDS, COLORS)):
    for dx in range(90):
        for dy in range(3):
            img.putpixel((20 + dx, 40 + i * 22 + dy), col)

out = os.path.expanduser("~/blog/assets/strata.png")
img.save(out)
print("saved", out)

# spread measure: how far apart the curves are, per band
M = np.stack([curves[c] for c in CANDS])
spread = np.nanstd(M, axis=0)
hot = np.argsort(spread)[-6:][::-1]
print("most-divergent bands (low idx = high freq):", hot.tolist())
np.save(os.path.expanduser("~/seance/strata_curves.npy"), M)
