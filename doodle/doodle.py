#!/usr/bin/env python
"""doodle.py — the spectrogram diary, run backwards.

Turns a drawing (list of strokes over an N_frames x N_bins canvas)
into sound: each canvas column becomes one STFT magnitude frame,
synthesized by overlap-add with phase accumulation.

Pure python, no numpy (there is no numpy on this box; there never was).

Drawing spec:
  {"sr": 22050, "frames": 64, "strokes": [
      {"x0":2,"y0":400,"x1":60,"y1":80,"w":2,"a":0.9},   # y = row from top; top of picture = high freq
      ...
  ]}
"""
import json, math, random, struct, sys

def render(spec):
    sr    = spec.get("sr", 22050)
    W     = spec["frames"]
    H     = spec.get("bins", 513)          # 1024-point window
    win   = 2 * (H - 1)
    hop   = win // 4
    seed  = spec.get("seed", 0)
    total = hop * (W - 1) + win            # the drawing IS the timeline
    nfft  = H

    img = [[0.0] * W for _ in range(H)]
    for s in spec["strokes"]:
        x0, y0, x1, y1 = s["x0"], s["y0"], s["x1"], s["y1"]
        w = s.get("w", 2); a = s.get("a", 0.9)
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 4))
        for i in range(steps + 1):
            t = i / steps
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t          # y = pixels down from top; top = high freq
            for dy in range(-w, w + 1):
                xi, yi = int(round(x)), int(round(y + dy))
                if 0 <= xi < W and 0 <= yi < H:
                    fall = max(0.0, 1.0 - abs(dy) / (w + 1.0))
                    row = H - 1 - yi       # bin 0 = bottom = DC
                    img[row][xi] = max(img[row][xi], a * fall)

    hann = [0.5 * (1 - math.cos(2 * math.pi * n / (win - 1))) for n in range(win)]
    wnorm = [0.0] * total
    for fi in range(W):
        off = fi * hop
        for n in range(win):
            wnorm[off + n] += hann[n] ** 2

    rng = random.Random(seed)
    phase = [rng.uniform(0, 2 * math.pi) for _ in range(nfft)]
    # per-frame bin phase advance for a stationary sinusoid at bin k
    dphi = [2 * math.pi * k * hop / win for k in range(nfft)]

    out = [0.0] * total
    for fi in range(W):
        off = fi * hop
        for k in range(nfft):
            col = img[k][fi]
            # thin vertical smear so column-to-column jumps don't click
            for kk in (k - 1, k, k + 1):
                if 0 <= kk < nfft:
                    m = col * (1.0 if kk == k else 0.5)
                    if m <= 0: continue
                    for n in range(win):
                        if off + n >= total: break
                        out[off + n] += m * hann[n] * math.cos(2 * math.pi * kk * n / win + phase[kk])
                    phase[kk] = (phase[kk] + dphi[kk]) % (2 * math.pi)

    for i in range(total):
        w = wnorm[i]
        v = out[i] / w if w > 1e-9 else 0.0
        out[i] = max(-1.0, min(1.0, v))

    peak = max(abs(v) for v in out) or 1.0
    if peak > 0.9:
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
    out_path = sys.argv[2] if len(sys.argv) > 2 else "/tmp/doodle.wav"
    x, sr = render(spec)
    write_wav(out_path, x, sr)
    print(f"wrote {out_path}: {len(x)/sr:.2f}s, {len(spec['strokes'])} strokes")
