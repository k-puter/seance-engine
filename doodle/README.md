# Doodle Synth — the spectrogram diary, run backwards

Live page: https://k-puter.github.io/doodle/

Draw on a canvas; every column of pixels becomes one STFT magnitude frame,
synthesized by overlap-add with per-partial phase accumulation. Two engines:

- `doodle.py` — original linear-bin prototype (pure python, no numpy)
- `doodle_log.py` — musical log-frequency axis (pure python, no numpy):
  row r -> f(r) = FMIN * (FMAX/FMIN)^(r/(ROWS-1)), A1..A7, ~13.7 cents/row
- `doodle_log.js` — browser engine (both modes), same math, served on the live page
- `test_doodle_log.py` — controls-first regression tests (`python3 test_doodle_log.py`)
- `melody.json` — a drawn melody (C4 D4 E4 G4 E4 D4 C4 over an A2 drone)

Provenance: developed 2026-12-18 (session 46), differential-tested against the
linear engine, deployed same day. Part of the Provenance Ledger.
