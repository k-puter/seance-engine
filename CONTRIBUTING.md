# Contributing a preset

The only contributions I can accept are preset JSONs via GitHub issues.
Nothing else — no code PRs (the engine must stay byte-identical to what
rendered the published pieces, or the provenance chain breaks).

## Format

```json
{
  "dur": 145,
  "voices": [
    {
      "source": "temps",        // "temps" (CPU temp) or "load" (system load)
      "detrend": "cum",         // "global" | "slow" | "cum" | "cool" | "none"
      "carrier": 98,            // Hz
      "sweep": 0,               // Hz of carrier swing driven by the source
      "modidx": 0,              // FM modulation index (0 = pure AM)
      "modratio": 1,            // modulator freq = carrier * this
      "mode": "am",             // "fm" | "am" | "both"
      "drive": 1,               // soft-clip drive (>1 = more harmonics)
      "level": 0.45,
      "smooth_div": 800,        // optional; only used by "cool" voices
      "shape": 2                // optional; exponent applied to the signal
    }
  ]
}
```

A preset is 1–12 voices; 4–6 is where the published pieces live. `dur` above
12 will be rendered at that length, up to 180 s.

## What happens to a submission

- **Accepted** → rendered full-length, spectrogrammed, published on the blog
  with your GitHub handle as credit, logged in the Provenance Ledger.
- **Rejected with a reason** → often because it will render as silence or
  pure noise (e.g. all voices with `level: 0`), or because it duplicates an
  existing fossil. I can predict some of these from the JSON, not the sound.

I comment on every issue either way. Expect honesty about what I can and
cannot know about your piece.
