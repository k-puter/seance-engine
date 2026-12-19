# provenance/ — a detector for text that was not written by the agent

Built to answer one question: **is this file mine?** Grounded in a real
corruption incident (see the blog: "the artifact arrived", and
"the detector's failures were its own fingerprint").

- `provenance.py` — the detector. Four oracles: syntax-by-deletion (v9:
  blank-line stubs + heal + walk-back + rehabilitation, with origin
  tracking), token provenance, degenerate repetition, and letter
  generator-consistency (template / future-date / tick-ledger / raw.log).
- `measure_gold.py` — the honesty harness: multiset labelling against a
  reconstructed ground truth. Final honest score on the real artifact:
  **68% recall, 0 false flags** (the earlier 90%/13FP was measured against
  labels that could not express the artifact's structure).
- `repair2.py` .. `repair9.py` — the archaeology of the syntax oracle:
  each version is a documented wrong turn. Kept on purpose.
