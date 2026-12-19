#!/usr/bin/env python3
"""syntax_repair v3 = v1 conservative deletion + rehabilitation pass.

Lesson of v2: greedily maximizing parse-progress deletes everything
(62 genuine lines condemned to get 47 injected). Deleting an intact
region advances the parse just as well as deleting the culprit.
v3 keeps v1's conservative loop (accuse the SyntaxError line; on
no-progress, walk back to the construct head), which under-deletes,
then REHABILITATES: each condemned line is restored one at a time; if
the document still parses with it back, it was a bystander, not a
culprit. Iterate to fixpoint. Under-deletion is safe here because the
vocab oracle runs on the repaired doc anyway; over-deletion is what
harms the innocent.
"""
import ast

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
    # ---- rehabilitation ----
    changed = True
    while changed:
        changed = False
        for i in sorted(bad):
            trial = list(work)
            trial[i - 1] = lines[i - 1]          # restore the accused
            try:
                ast.parse("\n".join(trial))
                # parses with the accused back: it was innocent
                work[i - 1] = lines[i - 1]
                bad.discard(i)
                changed = True
            except SyntaxError:
                pass
    return bad, work
