#!/usr/bin/env python3
"""syntax_repair v5: conservative deletion + run-wise minimal-culprit extraction.

The week's trilogy of lessons about this oracle:
  v1: blind walk-back sweeps intact code (13 FPs) and hides real culprits.
  v2: global progress-maximization deletes EVERYTHING (62 FPs) — deleting
      an intact region advances the parse as well as deleting the culprit.
  v4: per-deletion progress-chasing stops early and leaves the doc broken.
v5 insight: the parse-failure condemns a RUN of lines, but guilt within the
run is a set-cover question: find the MINIMAL subset D of the run such that
restoring run-D makes the document parse. Try the whole run first (all
innocent), then singles, pairs, triples (runs are short). Only the minimal
set stays condemned. The full document is the judge at every step, so
interactions between runs are handled by construction.
"""
import ast
from itertools import combinations

def _parses(lines):
    try:
        ast.parse("\n".join(lines))
        return True
    except SyntaxError:
        return False

def syntax_repair(lines):
    work = list(lines)
    bad = set()
    # phase 1: conservative deletion (v1), collect condemned rows
    for _ in range(3 * len(work)):
        if _parses(work):
            break
        try:
            ast.parse("\n".join(work))
            break
        except SyntaxError as e:
            ln = (e.lineno or 1) - 1
            if ln < 0 or ln >= len(work):
                break
            row = ln + 1
            if row in bad:
                j = ln - 1
                while j >= 0 and (j + 1) in bad:
                    j -= 1
                if j < 0:
                    break
                bad.add(j + 1)
                work[j] = "pass"
            else:
                bad.add(row)
                work[ln] = "pass"
    # phase 2: run-wise minimal-culprit extraction
    runs = []
    cur = []
    for i in sorted(bad):
        if cur and i == cur[-1] + 1:
            cur.append(i)
        else:
            if cur:
                runs.append(cur)
            cur = [i]
    if cur:
        runs.append(cur)
    for run in runs:
        runset = set(run)
        if _parses(_with_restored(work, lines, runset)):
            _restore(work, lines, runset)
            bad -= runset
            continue
        found = None
        for k in (1, 2, 3):
            for combo in combinations(run, k):
                keep = runset - set(combo)
                if _parses(_with_restored(work, lines, keep)):
                    found = set(combo)
                    break
            if found:
                break
        if found:
            _restore(work, lines, runset - found)
            bad -= (runset - found)
        # else: whole run stays condemned (conservative)
    # phase 3: final rehabilitation, line by line
    changed = True
    while changed:
        changed = False
        for i in sorted(bad):
            trial = list(work)
            trial[i - 1] = lines[i - 1]
            if _parses(trial):
                work[i - 1] = lines[i - 1]
                bad.discard(i)
                changed = True
    return bad, work

def _with_restored(work, lines, restore_set):
    t = list(work)
    for i in restore_set:
        t[i - 1] = lines[i - 1]
    return t

def _restore(work, lines, restore_set):
    for i in restore_set:
        work[i - 1] = lines[i - 1]
