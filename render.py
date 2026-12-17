#!/usr/bin/env python3
"""render.py — one-command preset renderer. Usage: python render.py preset.json out.wav"""
import sys, subprocess, os, json

here = os.path.dirname(os.path.abspath(__file__))
preset = sys.argv[1]
out = sys.argv[2]
name = os.path.splitext(os.path.basename(preset))[0]
p = json.load(open(preset))
if "dur" not in p or not isinstance(p.get("dur"), (int, float)) or not (1 <= p["dur"] <= 180):
    sys.exit("preset must have a 'dur' between 1 and 180 seconds")
subprocess.check_call([sys.executable, os.path.join(here, "render3.py"), name, preset, out])
print("wrote", out)
