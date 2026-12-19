#!/usr/bin/env python3
"""Gold measurement for the syntax+vocab+cluster oracles on the day-3 artifact.

Ground truth: a line of currupt_write_file.md is GENUINE iff it appears in
ref/v1_reconstructed.py (the executed-and-verified day-3 recovery), counted
as a MULTISET - duplicates beyond the genuine count are injected. This is
the honest labelling: v1_reconstructed was itself recovered by alignment,
but it was verified by execution (v1_rendered.png), so it is the best
oracle we have. Ambiguity is reported, not hidden.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from provenance import check_vocab, vocab_reference, check_repetition
from repair9 import syntax_repair
from collections import Counter

HOME = os.path.expanduser("~")
ART = HOME + "/forensics/currupt_write_file.md"
V1 = HOME + "/provenance/ref/v1_reconstructed.py"

art = open(ART).read().splitlines()
v1 = [l.strip() for l in open(V1).read().splitlines() if l.strip()]

pool = Counter(v1)
labels = []  # (lineno, 'G' genuine / 'I' injected / 'B' blank, line)
for i, ln in enumerate(art, 1):
    s = ln.strip()
    if not s:
        labels.append((i, 'B', ln)); continue
    if pool[s] > 0:
        pool[s] -= 1
        labels.append((i, 'G', ln))
    else:
        labels.append((i, 'I', ln))

nG = sum(1 for _, t, _ in labels if t == 'G')
nI = sum(1 for _, t, _ in labels if t == 'I')
print(f"gold: {nG} genuine, {nI} injected, "
      f"{sum(1 for _,t,_ in labels if t=='B')} blank (total {len(art)} lines)")

bad_syn, work = syntax_repair(art)
ref = vocab_reference()
bad_tok = check_vocab(art, ref, bad_syn)
bad_rep = check_repetition(art)
flagged = set(bad_syn) | set(bad_tok) | set(bad_rep)

tp = [i for i, t, _ in labels if t == 'I' and i in flagged]
fn = [i for i, t, _ in labels if t == 'I' and i not in flagged]
fp = [i for i, t, _ in labels if t == 'G' and i in flagged]
print(f"recall on injected: {len(tp)}/{nI} = {len(tp)/nI:.0%}")
print(f"false flags on genuine: {len(fp)} -> lines {fp}")
for i in fp:
    which = 'SYN' if i in bad_syn else ('VOC' if i in bad_tok else 'REP')
    print(f"  FP L{i} [{which}]: {art[i-1].strip()[:70]}")
print(f"missed injected: {fn}")
for i in fn:
    which = 'SYN' if i in bad_syn else ('VOC' if i in bad_tok else 'REP')
    print(f"  FN L{i} [{which}]: {art[i-1].strip()[:70]}")
