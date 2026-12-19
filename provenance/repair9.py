#!/usr/bin/env python3
"""syntax_repair v9: BLANK-LINE stubbing + heal-on-missing-handler.

The session's two stub lessons, combined:
  - column-0 'pass' destroys block structure (v1-v5 whole-block sweeps);
  - indent-preserving 'pass' LIES the other way when the garbage itself is
    column-0 mid-body: the stub fakes a dedent and the next indented
    genuine line reads as 'unexpected indent' (v8's 33-74 cascade).
An EMPTY LINE is honest in both directions: always legal, changes no
indentation, preserves line numbering for the vocabulary oracle. The one
case a pass was needed (condemned line was a compound statement's sole
body) is handled by the walk-back + heal + rehabilitation instead.
"""
import ast

def syntax_repair(lines):
    work = list(lines)
    orig_of = list(range(1, len(lines) + 1))
    bad = set()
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
                j = ln - 1
                while j >= 0 and (orig_of[j] in bad or orig_of[j] is None):
                    j -= 1
                if j < 0:
                    break
                bad.add(orig_of[j])
                work[j] = ""
            else:
                bad.add(o)
                work[ln] = ""
    # rehabilitation: restore condemned lines one at a time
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
