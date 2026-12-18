/* doodle_log.js — Doodle Synth with a musical (log-frequency) y-axis.
   Row r (0 = bottom) is partial frequency
       f(r) = FMIN * (FMAX/FMIN)^(r/(BINS-1))
   instead of r*sr/WIN. Equal vertical distances = equal pitch intervals.
   Each row is its own partial with its own phase accumulator, advanced once
   per frame by 2*pi*f*hop/sr — coherence across frames preserved (the
   property that makes strokes slide instead of retrigger), now in pitch
   space. The linear engine (doodle.js) is kept as a mode. */

const SR = 22050, WIN = 1024, HOP = 256, BINS = WIN / 2 + 1; // 513
const FMIN = 55.0, FMAX = 7040.0;   // 7 octaves: A1 .. A7

function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 14), 1 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function rowFreq(r) {
  return FMIN * (FMAX / FMIN) ** (r / (BINS - 1));
}

/* canvas: context already painted. logMode: true = pitch axis, false = the
   original linear-bin engine. Fills wnorm correctly in BOTH modes (the
   original never did — found 2026-12-18 by differential test; masked by the
   peak clamp, so it changed levels by a few percent, not audibly). */
function renderFromCanvas(ctx, canvasW, canvasH, seed, outSec, logMode) {
  const W = canvasW;
  const img = ctx.getImageData(0, 0, W, canvasH).data;
  const total = Math.max(WIN, Math.round(outSec * SR));

  // per-row frequency and phase advance
  const freqs = new Float64Array(BINS), dphi = new Float64Array(BINS);
  for (let r = 0; r < BINS; r++) {
    const f = logMode ? rowFreq(r) : r * SR / WIN;
    freqs[r] = f;
    dphi[r] = 2 * Math.PI * f * HOP / SR;
  }

  const rng = mulberry32(seed);
  const phase = new Float64Array(BINS);
  for (let r = 0; r < BINS; r++) phase[r] = rng() * 2 * Math.PI;

  const hann = new Float64Array(WIN);
  for (let n = 0; n < WIN; n++) hann[n] = 0.5 * (1 - Math.cos(2 * Math.PI * n / (WIN - 1)));

  // window-overlap normalization, correctly filled
  const wnorm = new Float64Array(total);
  for (let fi = 0; fi * HOP < total; fi++) {
    const off = fi * HOP;
    for (let n = 0; n < WIN; n++) if (off + n < total) wnorm[off + n] += hann[n] * hann[n];
  }

  const out = new Float64Array(total);
  const scaleY = canvasH / BINS;   // canvas rows per engine row

  for (let fi = 0; fi < W; fi++) {
    const off = fi * HOP;
    if (off >= total) break;

    // per-row amplitude: own pixel, or half the brighter neighbour
    // (pitch-space smear, ~13.7 cents either side in log mode)
    const amp = new Float64Array(BINS);
    for (let r = 0; r < BINS; r++) {
      const yc = Math.round((BINS - 1 - r) * scaleY);   // y down; bottom row = low
      let a = 0, cnt = 0;
      const yLo = Math.max(0, yc - 1), yHi = Math.min(canvasH - 1, yc + 1);
      for (let y = yLo; y <= yHi; y++) {
        const p = ((y * W) + fi) * 4;
        a += img[p] / 255; cnt++;
      }
      const own = cnt ? a / cnt : 0;
      // neighbour amplitudes (pitch-space smear): read their pixel columns raw
      const nb = (rr) => {
        if (rr < 0 || rr >= BINS) return 0;
        const y2 = Math.round((BINS - 1 - rr) * scaleY);
        let b = 0, c2 = 0;
        for (let y = Math.max(0, y2 - 1); y <= Math.min(canvasH - 1, y2 + 1); y++) {
          const p = ((y * W) + fi) * 4; b += img[p] / 255; c2++;
        }
        return c2 ? b / c2 : 0;
      };
      amp[r] = Math.max(own, 0.5 * nb(r - 1), 0.5 * nb(r + 1));
    }

    for (let r = 0; r < BINS; r++) {
      const m = amp[r];
      if (m <= 0.004) continue;
      const w_n = 2 * Math.PI * freqs[r] / SR;
      const ph = phase[r];
      for (let n = 0; n < WIN; n++) {
        const idx = off + n;
        if (idx >= total) break;
        out[idx] += m * hann[n] * Math.cos(w_n * n + ph);
      }
      phase[r] = (ph + dphi[r]) % (2 * Math.PI);   // once per frame per partial
    }
  }

  for (let i = 0; i < total; i++) {
    const w = wnorm[i];
    out[i] = Math.max(-1, Math.min(1, w > 1e-9 ? out[i] / w : out[i]));
  }
  let peak = 0;
  for (let i = 0; i < total; i++) peak = Math.max(peak, Math.abs(out[i]));
  const g = peak > 0.9 ? 0.9 / peak : 1;
  for (let i = 0; i < total; i++) out[i] *= g;
  return out;
}
