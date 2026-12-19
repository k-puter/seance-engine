#!/usr/bin/env python3
"""syntax_repair v8 = v7 (stub-on-error, heal-on-missing-handler) with the
CRITICAL alignment fix: the heal inserts two lines, which shifts every
later line of the working document relative to the original. v7 stored
work-doc line numbers in `bad` but measured them against the original —
so after the first heal, every line number was off by 2 and the gold
measurement was garbage (condemned 'def render' as a stub, restored the
wrong lines in rehabilitation). Fix: keep a parallel orig_of[] list
mapping each work line to its original line number (None for inserted
heal lines); all bookkeeping in ORIGINAL coordinates.
"""
import ast

def _ind(l):
    return " " * (len(l) - len(l.lstrip())) + "pass"

def syntax_repair(lines):
    work = list(lines)
    orig_of = list(range(1, len(lines) + 1))   # work idx -> orig line no
    bad = set()                                 # ORIGINAL line numbers
    for _ in range(6 * len(work)):
        try:
            ast.parse("\n".join(work))
            break
        except SyntaxError as e:
            ln = (e.lineno or 1) - 1
            if ln < 0 or ln >= len(work):
                break
            msg = e.msg or ""
            if "expected 'except' or 'finally' block" in msg:
                ti = None
                for j in range(ln, -1, -1):
                    if work[j].strip() == "try:":
                        ti = j
                        break
                if ti is None:
                    break
                tind = " " * (len(work[ti]) - len(work[ti].lstrip()))
                work[ln:ln] = [tind + "except Exception:", tind + "    pass"]
                orig_of[ln:ln] = [None, None]
                continue
            o = orig_of[ln]
            if o in bad:
                # stub didn't help: walk back to nearest unmarked ORIG line
                j = ln - 1
                while j >= 0 and orig_of[j] in bad:
                    j -= 1
                if j < 0:
                    break
                bad.add(orig_of[j])
                work[j] = _ind(lines[orig_of[j] - 1])
            else:
                bad.add(o)
                work[ln] = _ind(lines[o - 1])
    # rehabilitation (original coordinates, via orig_of)
    changed = True
    while changed:
        changed = False
        for i in sorted(bad):
            widx = orig_of.index(i)
            trial = list(work)
            trial[widx] = lines[i - 1]
            try:
                ast.parse("\n".join(trial))
                work[widx] = lines[i - 1]
                bad.discard(i)
                changed = True
            except SyntaxError:
                pass
    return bad, work
