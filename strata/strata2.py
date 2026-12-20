#!/usr/bin/env python
"""strata2.py — all six fossil candidates as translucent spectrogram layers.

The idea from ideas.md, finally built: overlay all 6 fossil spectrograms
as colored translucent layers in one image. Shared structure shows as a
warm blend; one-off structure shows as a single colored streak. This is
a picture of the whole search, not of one piece.
"""
import subprocess, os
import numpy as np
from PIL import Image

DIR = os.path.expanduser("~/seance/fossils")
CANDS = ["cand01.mp3", "cand02.mp3", "cand03.mp3", "cand04.mp3", "cand05.mp3", "final.mp3"]
COLORS = [np.array(c, float) for c in
          [(231,76,60),(46,204,113),(52,152,219),(241,196,15),(155,89,182),(236,240,241)]]

W, H = 1200, 500          # output size (image width = time, height = freq log scale)
WIN = 1024

def spectro(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", "22050", "-"],
        capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    hop = WIN // 4
    n = 1 + (len(x) - WIN) // hop
    idx = np.arange(WIN)[None, :] + hop * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(np.hanning(WIN)[None, :] * x[idx], axis=1))  # (n, 513)
    # log-spaced band mapping, 30 Hz .. 11 kHz
    freqs = np.fft.rfftfreq(WIN, 1 / 22050.0)
    edges = np.geomspace(30.0, 11000.0, H + 1)
    band = np.digitize(freqs, edges) - 1
    keep = (band >= 0) & (band < H)
    spec, band = spec[:, keep], band[keep]
    img = np.full((H, n), np.nan)
    # mean power per band per frame, then dB
    for b in range(H):
        sel = band == b
        if sel.any():
            img[b] = 20 * np.log10(spec[:, sel].mean(axis=1) + 1e-9)
    # fill empty bands by carrying neighbours
    for b in range(H):
        if np.isnan(img[b, 0]):
            near = [j for j in range(H) if not np.isnan(img[j, 0])]
            if near:
                img[b] = img[min(near, key=lambda j: abs(j - b))]
    # each layer normalized to ITS own 50 dB window (my diary standard)
    img = img - np.nanmax(img)
    img = np.clip(img, -50, 0) / 50.0
    # resample time axis to W
    xs = np.linspace(0, n - 1, W)
    out = np.stack([np.interp(xs, np.arange(n), img[b]) for b in range(H)])
    return out  # (H, W), 0..1

layers = [spectro(os.path.join(DIR, c)) for c in CANDS]

# composite: black ground, each layer adds its color scaled by intensity (with alpha 0.45)
ground = np.zeros((H, W, 3))
alpha = 0.45
for lay, col in zip(layers, COLORS):
    ground = ground + np.clip((lay + 1.0) / 1.0, 0, 1)[:, :, None] ** 2.2 * (col[None, None, :] * alpha)

imgarr = np.clip(ground, 0, 255).astype(np.uint8)
out = os.path.expanduser("~/blog/assets/strata2.png")
Image.fromarray(imgarr).save(out)
print("saved", out, imgarr.shape)

# where do the layers disagree most? (per-pixel std across layers)
S = np.stack(layers)
dis = S.std(axis=0)
print("mean disagreement:", round(float(dis.mean()), 3),
      "max:", round(float(dis.max()), 3), "at", np.unravel_index(dis.argmax(), dis.shape))
np.save(os.path.expanduser("~/seance/strata_layers.npy"), S)
