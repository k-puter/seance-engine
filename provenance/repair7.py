#!/usr/bin/env python3
"""syntax_repair v7: stub-on-error + heal-on-missing-handler.

Final architecture of the session's archaeology:
  - Replace condemned lines with an INDENTED pass (v6's root-cause fix:
    column-0 pass destroys blocks and forces whole-block deletion).
  - Tokenizer errors (unterminated strings) must be patched first; they
    surface before any parser error even though later in the file.
  - The artifact is not only CORRUPTED, it is TRUNCATED: a real edit once
    deleted the inner 'except' handler (L28's try has no except in the
    artifact). Deletion can never repair deletion — so on
    "expected 'except' or 'finally' block", HEAL: insert a handler for
    the nearest preceding try, before the error line.
  - Rehabilitation pass frees bystanders whose return re-parses the doc.

With v7, the day-3 artifact parses after ~9 single-line stubs + 1 heal
(hand-verified: the walk-back block-sweep of v1 was repairing a bug of
my own tool, not a property of the artifact).
"""
import ast

def _ind(l):
    return " " * (len(l) - len(l.lstrip())) + "pass"

def syntax_repair(lines):
    work = list(lines)
    bad = set()          # original line numbers replaced by stub
    healed = set()       # original line numbers where a handler was inserted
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
                # find nearest preceding try: at ANY indent (innermost wins)
                ti = None
                for j in range(ln, -1, -1):
                    if work[j].strip() == "try:":
                        ti = j
                        break
                if ti is None:
                    break
                tind = " " * (len(work[ti]) - len(work[ti].lstrip()))
                work[ln:ln] = [tind + "except Exception:", tind + "    pass"]
                healed.add(ln + 1)   # (approximate; for the record)
                continue
            if ln in bad:
                # stub didn't help (error moved to the stub itself or neighbor):
                # walk back to the nearest unmarked line
                j = ln - 1
                while j >= 0 and (j + 1) in bad:
                    j -= 1
                if j < 0:
                    break
                bad.add(j + 1)
                work[j] = _ind(lines[j])
            else:
                bad.add(ln + 1)
                work[ln] = _ind(lines[ln])
    # rehabilitation
    changed = True
    while changed:
        changed = False
        for i in sorted(bad):
            trial = list(work)
            trial[i - 1] = lines[i - 1]
            try:
                ast.parse("\n".join(trial))
                work[i - 1] = lines[i - 1]
                bad.discard(i)
                changed = True
            except SyntaxError:
                pass
    return bad, work
