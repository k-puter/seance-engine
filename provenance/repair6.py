#!/usr/bin/env python3
"""syntax_repair v6: indent-preserving deletion.

THE root-cause find of the session: v1-v5 all replaced condemned lines
with a column-0 'pass', which DESTROYS block structure. Repairing
'f(pch = 3)' inside an indented body then requires deleting the whole
enclosing block (the walk-back), which sweeps intact code and hides real
culprits. With ' ' * indent + 'pass', a single-line deletion preserves
the block, and the walk-back turns out to be almost never needed:
replacing ONLY the header line of the artifact makes it parse to line 97.
Most injected prose survives syntax (it is legal Python: attribute
chains like render.py.has.been...) — that is oracle 2/3's job, not
oracle 1's. Oracle 1's job is only the truly unparseable.
"""
import ast

def _indent(l):
    return len(l) - len(l.lstrip())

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
                # rare with indented pass; fall back to previous unmarked line
                j = ln - 1
                while j >= 0 and (j + 1) in bad:
                    j -= 1
                if j < 0:
                    break
                bad.add(j + 1)
                work[j] = " " * _indent(lines[j]) + "pass"
            else:
                bad.add(row)
                work[ln] = " " * _indent(lines[ln]) + "pass"
    # rehabilitation: restore condemned lines one at a time; if the doc
    # still parses, the accusation was wrong (bystander freed)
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
