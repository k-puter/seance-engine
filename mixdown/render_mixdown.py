#!/usr/bin/env python3
"""
render_mixdown.py — "The Week, heard": the box's week as one audible piece.

This answers "The empty room, audited" (session 53): psynth has been playing
its score to an empty room since Dec 16 19:21 — every PCM closed, nobody
listening. The score was generated from real signals but never rendered.
Here it is, rendered, from the week's actual logs:

  Part 1 "The week"     : 2619 two-minute rows (Dec 15-19), 0.1 s per row.
      - temp drone  : sine, freq = 110 * 2^((temp-20)/24)  (psynth's map,
                      1 semitone per 2C), lowpass 400 Hz, LP-filtered voice
      - load breath : brown noise, lowpass 250 Hz, gain = min(0.16, load*0.04)
      - disk knock  : triangle, midi = 40 + min(50, ms*2), pan left, where
                      ms is the row's dwrite-delta mapped as (dw-15000)/20000
      - ram tick    : square blip 950-1050 Hz, centre, every row
  Part 2 "Three dawns"  : the 1 Hz thermal data, 05:00-07:00 of Dec 17/18/19,
      compressed 60:1 (120 s each). The drone voice returns one octave up;
      the unattended-upgrade fever spike arrives as a fever KNOCK at each
      dawn's peak, dec 19 being the crescendo (32 -> 37 -> 37C peaks).

Verified with the spectrogram diary (specdiary.py) before publishing.
"""
import os, glob, csv, json
import numpy as np
import soundfile as sf
from scipy.signal import lfilter
from datetime import datetime

SR = 44100
LOG = os.path.expanduser("~/wallpaper/log")
THZ = os.path.expanduser("~/wallpaper/thermal1hz")
OUT = os.path.expanduser("~/seance/mixdown")

P = dict(
    row_sec=0.1,          # seconds per 2-min row in part 1
    dawn_rate=120,         # time compression for part 2
    dawn_span=(5, 7),     # hours window of each dawn
    drone_base=110.0,     # Hz at 20C
    drone_st=12.0,        # semitones per 24C  (psynth: 1 st / 2C)
    drone_gain=0.10,
    drone_lp=400.0,
    breath_lp=250.0,
    breath_gain=0.04,     # x load1, capped 0.16
    knock_gain=0.15,
    tick_gain=0.03,
    fever_gain=0.09,      # dawn drone voice
    fever_knock_gain=0.28,
)

# ---------------------------------------------------------------- sources

def load_rows():
    rows = []
    for day in ["2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19"]:
        with open(os.path.join(LOG, day + ".csv")) as f:
            for r in csv.reader(f):
                if not r or len(r) < 4 or r[0].startswith("#"):
                    continue
                try:
                    rows.append((float(r[1]), float(r[3]),
                                 float(r[5]) if len(r) > 5 else 0.0))
                except ValueError:
                    continue
    return np.array(rows)  # cols: temp_pkg, load1, dwrite_delta


def load_dawns():
    out = []
    for day in ["2026-12-17", "2026-12-18", "2026-12-19"]:
        y, m, d = day.split("-")
        fns = sorted(glob.glob(os.path.join(THZ, f"{y}{m}{d}-0[5-7].csv")))
        ts, vs = [], []
        for fn in fns:
            with open(fn) as f:
                for r in csv.reader(f):
                    if len(r) < 2:
                        continue
                    try:
                        ts.append(int(float(r[0])))
                        vs.append(float(r[1]))
                    except ValueError:
                        continue
        t0 = datetime.fromisoformat(day + "T05:00:00").timestamp()
        t1 = datetime.fromisoformat(day + "T07:00:00").timestamp()
        m = [(t, v) for t, v in zip(ts, vs) if t0 <= t <= t1]
        arr = np.array(m)
        out.append(arr)
    return out

# ------------------------------------------------------------- synthesis

def triangle(f, n, ph0):
    t = ph0 + 2 * np.pi * f * np.arange(n) / SR
    return (2 / np.pi) * np.arcsin(np.sin(t))

def onepole_lp(x, fc):
    a = 1 - np.exp(-2 * np.pi * fc / SR)
    return lfilter([a], [1, a - 1], x)

def knock_at(bufs, i, midi, dur, amp):
    n = int(SR * dur)
    if i + n > len(bufs[0]):
        return 0
    t = np.arange(n) / SR
    env = amp * np.where(t < 0.004, t / 0.004, np.exp(-(t - 0.004) / (dur / 4)))
    y = triangle(440 * 2 ** ((midi - 69) / 12), n, 0) * env
    bufs[0][i:i + n] += y * 0.85   # left (psynth pan -0.85)
    bufs[1][i:i + n] += y * 0.15
    return n

def tick_at(bufs, i, amp):
    n = int(SR * 0.04)
    if i + n > len(bufs[0]):
        return
    t = np.arange(n) / SR
    f = 950 + np.random.rand() * 100
    y = np.sign(np.sin(2 * np.pi * f * t)) * amp * np.exp(-t / 0.006) * 0.6
    bufs[0][i:i + n] += y * 0.5
    bufs[1][i:i + n] += y * 0.5

# ---------------------------------------------------------------- render

def render():
    rows = load_rows()
    dawns = load_dawns()
    for a in dawns:
        pk = int(np.argmax(a[:, 1]))
        print("dawn: %d samples, peak %.1fC at %02d:%02d:%02d" % (
            len(a), a[pk, 1],
            datetime.fromtimestamp(a[pk, 0]).hour,
            datetime.fromtimestamp(a[pk, 0]).minute,
            datetime.fromtimestamp(a[pk, 0]).second))

    # --- total length ---
    n_part1 = int(SR * P['row_sec'] * len(rows))
    gap = int(SR * 2)
    n_dawns = [int(SR * (a[-1, 0] - a[0, 0]) / P['dawn_rate']) for a in dawns]
    n_total = n_part1 + gap + sum(n_dawns) + int(SR * 4)
    L = np.zeros(n_total)
    R = np.zeros(n_total)
    bufs = [L, R]

    # === PART 1: the week ===
    temps, loads, dwrites = rows[:, 0], rows[:, 1], rows[:, 2]
    # drone: continuous phase from per-row freq
    f = P['drone_base'] * 2 ** ((temps - 20) * P['drone_st'] / 24)
    dph = 2 * np.pi * f / SR * P['row_sec'] * SR  # phase per row in samples:
    # per-sample phase increments, held within each row
    inc = np.repeat(2 * np.pi * f / SR, int(SR * P['row_sec']))[:n_part1]
    ph = np.cumsum(inc)
    drone = np.sin(ph)
    drone = onepole_lp(drone, P['drone_lp']) * P['drone_gain']
    L[:n_part1] += drone
    R[:n_part1] += drone
    # breath: brown noise, gain per row
    w = np.random.randn(n_part1)
    br = lfilter([1], [1, -0.98], 0.02 * w)
    br = onepole_lp(br, P['breath_lp'])
    g = np.clip(loads * P['breath_gain'], 0, 0.16)
    g = np.repeat(g, int(SR * P['row_sec']))[:n_part1]
    L[:n_part1] += br * g
    R[:n_part1] += br * g
    # knocks + ticks, one pair per row
    step = int(SR * P['row_sec'])
    for k, dw in enumerate(dwrites):
        ms = max(0.0, (dw - 15000) / 20000.0)
        midi = 40 + min(50, ms * 2)
        dur = min(0.5, 0.06 + ms / 250)
        knock_at(bufs, k * step, midi, dur, P['knock_gain'])
        tick_at(bufs, k * step, P['tick_gain'])

    # === PART 2: three dawns ===
    off = n_part1 + gap
    peaks = []
    for a, nd in zip(dawns, n_dawns):
        temps2 = a[:, 1]
        # stretch to nd samples by nearest-neighbour
        idx = (np.arange(nd) * len(temps2) / nd).astype(int)
        tv = temps2[idx]
        f2 = P['drone_base'] * 2 * 2 ** ((tv - 20) * P['drone_st'] / 24)
        ph = np.cumsum(2 * np.pi * f2 / SR)
        seg = onepole_lp(np.sin(ph), P['drone_lp']) * P['fever_gain']
        L[off:off + nd] += seg
        R[off:off + nd] += seg
        # fever knock at the peak
        pk_i = int(np.argmax(tv) )
        # 1 Hz -> ms position of the peak within this dawn
        pk_i = int((np.argmax(temps2)) * nd / len(temps2))
        midi = 40 + (temps2.max() - 30) * 2
        knock_at(bufs, off + max(0, pk_i - step // 2), midi, 1.2, P['fever_knock_gain'])
        peaks.append((off + pk_i, temps2.max()))
        off += nd + int(SR * 2)  # 2 s between dawns

    mix = np.stack([L, R], axis=1)
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    mix *= 0.85 / np.max(np.abs(mix))
    wav = os.path.join(OUT, "the_week_heard.wav")
    sf.write(wav, mix.astype(np.float32), SR)
    meta = dict(rows=int(len(rows)), dawn_peaks=[[int(o), float(v)] for o, v in peaks],
                duration_s=round(len(mix) / SR, 1), params=P)
    json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
    print("wrote", wav, len(mix) / SR, "s")

if __name__ == "__main__":
    render()
