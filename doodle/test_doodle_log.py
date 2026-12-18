#!/usr/bin/env python
"""test_doodle_log.py — controls-first regression tests for the log-axis engine.
Run: /usr/bin/python3 test_doodle_log.py   (pure python, no deps)
"""
import math, doodle_log as D

def mag(x, fq, sr=22050, N=8192):
    re = im = 0.0
    for i, s in enumerate(x[:N]):
        re += s * math.cos(-2 * math.pi * fq * i / sr)
        im += s * math.sin(-2 * math.pi * fq * i / sr)
    return math.hypot(re, im) / N * 2

ok = True
def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    ok = ok and cond

def stroke_at_row(r, a=0.9, w=1):
    y = 513 - 1 - r
    return {"frames": 64, "strokes": [{"x0": 4, "y0": y, "x1": 60, "y1": y, "w": w, "a": a}]}

for f in (110.0, 440.0, 2093.0):
    r = round(512 * math.log2(f / 55) / 7)
    x, sr = D.render(stroke_at_row(r))
    m_t, m_n = mag(x, f), mag(x, f * 1.06)
    check(f"row {r} -> {f:.0f} Hz (peak {m_t:.3f}, neighbour {m_n:.3f})",
          m_t > 10 * m_n and m_t > 0.1)

# edge check: row 0 = A1, row 512 = A7; halfway (row 256) = 3.5 octaves = 622 Hz
for r, f in ((0, 55.0), (256, 622.25), (512, 7040.0)):
    x, sr = D.render(stroke_at_row(r))
    check(f"edge row {r} = {f:.0f} Hz", mag(x, f) > 0.1)

# silence: empty drawing -> silent output
x, sr = D.render({"frames": 8, "strokes": []})
check("empty drawing is silent", max(abs(s) for s in x) < 1e-9)

print("ALL PASS" if ok else "SOME FAILED")
raise SystemExit(0 if ok else 1)
