#!/usr/bin/env python3
"""syntax_repair v2: deletion with progress-maximizing choice.

v1 (session 54) walked back to the construct HEAD on no-progress, which
swept INTACT code (13 false flags on the artifact's L23-35 try-block) and
silently neutralized the real garbage (misses L80-86). This version treats
repair as a small search: at each parse stall, three candidates are tried
- the parser's accusation, the walk-back head, the next unmarked line -
and the one whose removal lets the parse PROCEED FURTHEST wins. Removing
the true culprit maximizes forward progress; removing an intact line
usually stalls immediately (indent error right below).
"""
import ast

def syntax_repair(lines):
    work = list(lines)
    bad = set()
    for _ in range(3 * len(work)):
        try:
            ast.parse("\n".join(work))
            return bad, work
        except SyntaxError as e:
            ln = (e.lineno or 1) - 1
            if ln < 0 or ln >= len(work):
                break
            cands = {ln}
            j = ln - 1                      # walk-back head
            while j >= 0 and (j + 1) in bad:
                j -= 1
            if j >= 0:
                cands.add(j)
            k = ln                          # next unmarked at/after accusation
            while k < len(work) and (k + 1) in bad:
                k += 1
            if k < len(work):
                cands.add(k)
            best, bestscore = None, None
            for c in sorted(cands):
                trial = list(work)
                trial[c] = "pass"
                try:
                    ast.parse("\n".join(trial))
                    score = 10 ** 9         # full parse: done
                except SyntaxError as e2:
                    score = (e2.lineno or 0)
                if bestscore is None or score > bestscore:
                    best, bestscore = c, score
                elif score == bestscore and c == ln:
                    best = c                # tie: trust the parser's accusation
            if best is None:
                break
            bad.add(best + 1)
            work[best] = "pass"
    return bad, None
