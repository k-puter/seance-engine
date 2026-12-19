#!/usr/bin/env python3
"""syntax_repair v4: v1's conservative loop, but the no-progress rule now
CHOSES inside the walk-back run instead of blindly condemning the head.

v1 lesson: walk-back sweeps intact code (13 FPs) and passes the real
culprit silently. v2 lesson: maximizing progress over the WHOLE document
deletes everything (62 FPs). v4: on no-progress, candidates are only the
accused line and the lines of the walk-back run; pick the deletion that
maximizes the next error line (ties -> prefer the accused, then the
head). The culprit is the deletion that unblocks progress; intact lines
usually stall immediately on an indent error one line down. A
rehabilitation pass still runs afterwards, as a second safety net.
"""
import ast

def _err_line(text):
    try:
        ast.parse(text)
        return 10 ** 9
    except SyntaxError as e:
        return e.lineno or 0

def syntax_repair(lines):
    work = list(lines)
    bad = set()
    for _ in range(3 * len(work)):
        try:
            ast.parse("\n".join(work))
            break
        except SyntaxError as e:
            ln = (e.lineno or 1) - 1
            if ln < 0 or ln >= len(work):
                break
            row = ln + 1
            if row in bad:
                # walk-back run: from the accused back to the nearest unmarked
                j = ln - 1
                while j >= 0 and (j + 1) in bad:
                    j -= 1
                cands = {ln} | set(range(j, ln + 1))
                best, bestscore = None, None
                for c in sorted(cands):
                    if c + 1 in bad and c != ln:
                        continue
                    trial = list(work)
                    trial[c] = "pass"
                    score = _err_line("\n".join(trial))
                    if bestscore is None or score > bestscore:
                        best, bestscore = c, score
                    elif score == bestscore and c == ln:
                        best = c       # tie: trust the parser's accusation
                if best is None:
                    break
                bad.add(best + 1)
                work[best] = "pass"
            else:
                bad.add(row)
                work[ln] = "pass"
    # rehabilitation: restore any condemned line whose return re-parses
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
