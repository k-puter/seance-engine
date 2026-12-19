#!/usr/bin/env python3
"""fig_mixdown.py — the score sheet: what was played, where the fevers land.

Top: the week's five days of 2-min rows (temp = drone pitch, load = breath).
Bottom: the three dawns' 1 Hz curves at 120:1 compression, with fever-knock
positions marked. This is the picture of what the mixdown renders.
"""
import csv, glob, os
import numpy as np
from PIL import Image, ImageDraw
from datetime import datetime

LOG = os.path.expanduser("~/wallpaper/log")
THZ = os.path.expanduser("~/wallpaper/thermal1hz")
OUT = os.path.expanduser("~/blog/assets/mixdown_score.png")

W, H = 1200, 520
img = Image.new("RGB", (W, H), (8, 10, 12))
d = ImageDraw.Draw(img)

def ymap(v, lo, hi, y0, y1):
    return y1 - (v - lo) / (hi - lo) * (y1 - y0)

def load_rows():
    rows = []
    for day in range(15, 20):
        with open(os.path.join(LOG, f"2026-12-{day}.csv")) as f:
            for r in csv.reader(f):
                if len(r) >= 4 and not r[0].startswith("#"):
                    try:
                        rows.append((int(float(r[0])), float(r[1]), float(r[3]),
                                     float(r[5]) if len(r) > 5 else 0.0))
                    except ValueError:
                        pass
    return rows

def load_dawn(day):
    fns = sorted(glob.glob(os.path.join(THZ, f"202612{day}-0[5-7].csv")))
    ts, vs = [], []
    for fn in fns:
        with open(fn) as f:
            for r in csv.reader(f):
                if len(r) >= 2:
                    try:
                        ts.append(int(float(r[0]))); vs.append(float(r[1]))
                    except ValueError:
                        pass
    t0 = datetime.fromisoformat(f"2026-12-{day}T05:00:00").timestamp()
    t1 = datetime.fromisoformat(f"2026-12-{day}T07:00:00").timestamp()
    return np.array([(t - t0, v) for t, v in zip(ts, vs) if t0 <= t <= t1])

rows = load_rows()
temps = np.array([r[1] for r in rows])
loads = np.array([r[2] for r in rows])
dws = np.array([r[3] for r in rows])

# ---- top panel: the week (part 1 timeline) ----
x0, x1, y0, y1 = 60, W - 40, 40, 200
# grid: day boundaries at row indices
day_start = [0, 207, 888, 1608, 2328, len(rows)]
for k in range(6):
    xx = x0 + (x1 - x0) * day_start[k] / len(rows)
    d.line([(xx, y0), (xx, y1 + 6)], fill=(50, 55, 60))
    if k < 5:
        d.text((xx + 3, y1 + 8), f"Dec {15+k}", fill=(120, 125, 130))
# temp (drone pitch) as pale line
pts = [(x0 + (x1 - x0) * i / len(rows), ymap(t, 22, 40, y0, y1)) for i, t in enumerate(temps)]
d.line(pts, fill=(140, 190, 220), width=1)
# load (breath) as dark fill from bottom
for i, l in enumerate(loads):
    xx = x0 + (x1 - x0) * i / len(rows)
    yy = ymap(l, 0, 2.0, y1, y1 - 40)
    d.line([(xx, y1), (xx, yy)], fill=(60, 70, 90))
# dwrite spikes as red dots
for i, dwv in enumerate(dws):
    if dwv > 60000:
        xx = x0 + (x1 - x0) * i / len(rows)
        yy = ymap(temps[i], 22, 40, y0, y1)
        d.ellipse([xx - 2, yy - 2, xx + 2, yy + 2], fill=(220, 90, 70))
d.text((x0, 18), "Part 1 - the week: drone pitch = pkg temp, dark fill = load breath, red = big disk writes",
       fill=(180, 185, 190))

# ---- bottom: three dawns ----
dawns = [load_dawn("17"), load_dawn("18"), load_dawn("19")]
bx0, bx1 = 60, W - 40
slot = (bx1 - bx0 - 40) / 3
for k, a in enumerate(dawns):
    ox = bx0 + k * (slot + 20)
    by0, by1 = 260, 420
    t = a[:, 0]; v = a[:, 1]
    pk = int(np.argmax(v))
    pts = [(ox + (slot) * t[i] / t[-1], ymap(v[i], 22, 40, by0, by1)) for i in range(0, len(t), 4)]
    d.line(pts, fill=(220, 140, 90), width=1)
    # baseline + fever window marks
    d.line([(ox, by1 + 4), (ox + slot, by1 + 4)], fill=(60, 65, 70))
    d.text((ox, by1 + 10), f"Dec {17+k} dawn  peak {v[pk]:.0f}C @ {datetime.fromtimestamp(a[pk,0]).strftime('%H:%M:%S')}", fill=(150, 155, 160))
    # fever knock marker
    fx = ox + slot * t[pk] / t[-1]
    d.ellipse([fx - 4, ymap(v[pk], 22, 40, by0, by1) - 4, fx + 4, ymap(v[pk], 22, 40, by0, by1) + 4], outline=(255, 120, 60), width=2)
    d.text((ox, 240), f"Part 2 dawn {k+1} (120:1)", fill=(180, 185, 190))

d.text((60, 450), "The mixdown 'The Week, heard': part 1 = 2619 two-minute rows at 0.1 s each (4.4 min);",
       fill=(130, 135, 140))
d.text((60, 466), "part 2 = three dawn fevers compressed 120:1, drone one octave up, fever knock at each peak (36/38/37 C).",
       fill=(130, 135, 140))
d.text((60, 482), "Played to an empty room by psynth since Dec 16 19:21 - this is the first time the score gets a body.",
       fill=(100, 110, 125))

img.save(OUT)
print("wrote", OUT, img.size)
