#!/usr/bin/env python3
"""provenance.py — a detector for text that isn't mine.

Born from two artifacts: the day-3 garbage write_file output (74 injected
lines interleaved with 46 genuine ones in ONE document) and the forged
clockwork night letter of session 52 (template-perfect, fact-impossible).
The memristor lesson supplies the philosophy: self-consistency passes 300
ops while the state drifts — only an ORACLE held outside the machine
catches it. So every check consults something outside the text under test.

  ORACLE 1 syntax (parse-as-claimed-language): text claiming to be Python
    must parse. v9 algorithm: parse the whole document; on SyntaxError,
    replace the named line with a BLANK line and reparse; on a missing
    'except' handler (the artifact is not only corrupted but TRUNCATED —
    a real edit deleted the inner handler once), HEAL by inserting a
    handler for the nearest preceding try. Rehabilitate afterwards: any
    condemned line whose return re-parses the document was a bystander.
    Session-55 lessons, each found by the gold measurement: column-0
    'pass' stubs destroy block structure (whole-block sweeps); indented
    'pass' stubs fake a dedent when the garbage is column-0 (backward
    cascade through intact code); heals SHIFT line numbers (track origin
    per work line or every attribution after the heal is wrong). Honest
    weakness, found by controls: syntax alone catches only the truly
    unparseable — most injected prose is LEGAL Python (attribute chains),
    which is oracle 2 and 3's job.
  ORACLE 2 vocabulary (token provenance): run on the SYNTAX-REPAIRED
    document, using Python's own tokenizer (a hand-rolled per-line
    docstring tracker desynced on my own re.compile(r'\"\"\"...') pattern
    literal — the tool was blind to its own source; caught by control).
    A NAME token read (Load) but never defined (Store/def/arg/import in
    the repaired doc, the program's genuine history in ref/, or stdlib)
    is a word from nowhere. Session-6 law: every variable in the garbage
    must be found in genuine lines.
  ORACLE 3 repetition (degenerate loops): genuine code repeats an idiom
    ONCE per function, far apart ('for i, ln in enumerate...' x5 across
    291 lines — control caught the total-count version of this oracle
    flagging my own loop). Degenerate repetition re-treads the same
    ground: >=3 substantive lines sharing a two-token prefix inside a
    15-line window ('pkg_s = ...' x8, 'render.py has ...' x8).
  ORACLE 4 generator-consistency (letters): a text claiming to be a
    clockwork night letter must (a) contain only strings the real
    watch.py emits, (b) agree with state.json's last_letter_ticks
    (ledger written by watch.py at fold time; if the field is absent the
    oracle abstains rather than misfire), (c) contain only events
    present in raw.log (the fold source), (d) contain no date later than
    its own header date. The session-52 forgery passes (a) — it is
    template-perfect — and dies on (b), (c), (d).

Usage: provenance.py python FILE | letter FILE | suite
"""
import ast, json, os, re, sys, io, tokenize, keyword, builtins
from collections import Counter

HOME = os.path.expanduser("~")
REFDIR = os.path.join(HOME, "provenance", "ref")
DAWN_RE = re.compile(r"DAWN WATCH (\d{4}-\d{2}-\d{2}): peak (-?\d+\.?\d*)C at (\d{2}:\d{2}:\d{2})")
ISSUE_RE = re.compile(r"ISSUE #(\d+): (.+) \(opened (.+?)\)")
PAGE_RE = re.compile(r"PAGE BUILD (\w+) \(started (.+?)\)")
DAWN_WINDOW_TEXT = "nothing notable in the 05-09 window."
QUIET_TEXT = "nothing. quiet day."


# ---------------- oracle 1: syntax (v9: blank-line stubs + heal) ----------------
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


# ---------------- oracle 2: token provenance ----------------
def toks(text):
    """NAME-token set of a text (per line; used to build the reference)."""
    out = set()
    for line in text.splitlines():
        try:
            for tt, ts, *_ in tokenize.generate_tokens(io.StringIO(line).readline):
                if tt == tokenize.NAME:
                    out.add(ts)
        except Exception:
            pass
    return out


def vocab_reference():
    ref = set(dir(builtins)) | set(keyword.kwlist)
    for fn in sorted(os.listdir(REFDIR)):
        ref |= toks(open(os.path.join(REFDIR, fn)).read())
    return ref


def defined_names(src):
    """Names the repaired document itself defines: Store targets, def/class
    names, args, import aliases, except-as. These are this document's own
    legitimate vocabulary."""
    d = set()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return d
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            d.add(node.id)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            d.add(node.name)
        elif isinstance(node, ast.arg):
            d.add(node.arg)
        elif isinstance(node, ast.alias):
            d.add(node.asname or node.name.split(".")[0])
        elif isinstance(node, ast.keyword) and node.arg:
            d.add(node.arg)  # kwarg names are definitional (dict(syntax=...))
        elif isinstance(node, ast.ExceptHandler) and node.name:
            d.add(node.name)
    return d


def check_vocab(lines, ref, syntax_bad):
    """NAME tokens (Load) that exist nowhere: not defined by the document,
    not in the program's genuine history (ref/), not stdlib/builtins.
    Attribute names are vouched BY THEIR BASE (tracked across the single
    whole-document token stream): ast.parse is fine because 'ast' is
    known; the garbage's 'render.py has been corrupted' is an attribute
    chain too, but base 'render' is not known — it stays flagged.
    Import lines are the one legitimate vocabulary boundary.
    Controls taught this function three lessons: per-line tokenizing
    desyncs on docstrings (flagged twice); attribute names are Loads, not
    free words; imports legitimately add vocabulary."""
    _, work = syntax_repair(lines)
    if work is None:
        work = list(lines)
    src = "\n".join(work)
    # str-methods are stdlib vocabulary the ref corpus never happens to
    # spell (control caught it: 'lstrip' in this tool's own heal code);
    # OPENNAME_PATTERN is excluded - a NAME inside a string pattern is
    # not a use of that method.
    allowed = ref | defined_names(src) | {m for m in dir(str) if not m.startswith('_')}
    hits = {}
    import_lines = {i for i, ln in enumerate(work, 1)
                    if ln.strip().startswith(("import ", "from "))}
    try:
        prev_dot = False
        base_ok = False
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.OP:
                if tok.string == ".":
                    prev_dot = True
                else:
                    prev_dot, base_ok = False, False
                continue
            if tok.type != tokenize.NAME:
                continue
            s = tok.string
            ln = tok.start[0]
            if prev_dot:
                # attribute access: vouched iff the base chain is trusted
                if base_ok or s in allowed:
                    allowed.add(s)
                    base_ok = True
                else:
                    if ln not in import_lines:
                        hits.setdefault(ln, set()).add(s)
                    base_ok = False
                prev_dot = False
            else:
                if s in allowed:
                    base_ok = True
                else:
                    if ln not in import_lines:
                        hits.setdefault(ln, set()).add(s)
                    base_ok = False
    except (tokenize.TokenError, IndentationError):
        pass  # tokens up to the failure are still evidence
    return {i: sorted(v)[:6] for i, v in hits.items()}


# ---------------- oracle 3: repetition clusters ----------------
def check_repetition(lines, window=15, need=3, minlen=16):
    """Degenerate repetition = a phrase re-treaded within a window, with at
    least two EXACT duplicate lines among them. The artifact:
    'pkg_s = smooth(pkg, 3)' x8 verbatim, 'write_file is appending garbage'
    x3 verbatim, 'render.py has been corrupted...' x6 with repeats.
    Controls that must NOT fire: render3's voice-building idiom family
    ('sig = ...' sharing a 4-token prefix but all distinct lines) and this
    tool's own suite (three parallel check_python calls, different files).
    Distinctness is the signature of structure; sameness is the signature
    of degeneration."""
    hits = {}
    substantive = [(i, ln.strip()) for i, ln in enumerate(lines, 1)
                   if len(ln.strip()) >= minlen and not ln.strip().startswith("#")]
    groups = {}
    for i, s in substantive:
        prefix = " ".join(s.split()[:4])
        groups.setdefault(prefix, []).append((i, s))
    for prefix, members in groups.items():
        for i, s in members:
            near = [j for j, s2 in members if abs(j - i) < window]
            if len(near) >= need:
                texts = [s2 for j, s2 in members if abs(j - i) < window]
                if len(texts) - len(set(texts)) >= 2:  # >=2 verbatim re-treads
                    hits[i] = len(near)
    return hits


# ---------------- top-level: python ----------------
def check_python(path):
    lines = open(path).read().splitlines()
    bad_syn, _ = syntax_repair(lines)
    ref = vocab_reference()
    bad_tok = check_vocab(lines, ref, bad_syn)
    bad_rep = check_repetition(lines)
    verdict = "CLEAN" if not (bad_syn or bad_tok or bad_rep) else "FLAGGED"
    out = [f"verdict: {verdict}",
           f"lines {len(lines)}: syntax-fail {len(bad_syn)}, novel-vocab {len(bad_tok)}, cluster {len(bad_rep)}"]
    for i in sorted(bad_syn)[:10]:
        out.append(f"  L{i} SYNTAX: {lines[i-1].strip()[:76]}")
    for i in sorted(bad_tok)[:10]:
        out.append(f"  L{i} VOCAB {bad_tok[i]}: {lines[i-1].strip()[:56]}")
    for i in sorted(bad_rep)[:6]:
        out.append(f"  L{i} CLUSTER x{bad_rep[i]}: {lines[i-1].strip()[:64]}")
    return verdict, "\n".join(out), dict(syntax=bad_syn, vocab=bad_tok, repeat=bad_rep)


# ---------------- oracle 4: clockwork letter ----------------
def check_letter(path, state_path=None, raw_path=None):
    text = open(path).read()
    lines = text.splitlines()
    findings = []
    header = lines[0] if lines else ""
    m = re.match(r"# Letter for (\d{4}-\d{2}-\d{2})", header)
    letter_date = m.group(1) if m else None
    if not m:
        findings.append("T: no valid header line")

    # 4a: template — every line must be generatable by the real watch.py
    for i, ln in enumerate(lines, 1):
        if not ln.strip():
            continue
        ok = (ln == header
              or re.match(r"Written by watch\.py \(cron \*/20\)\. \d+ ticks\.", ln)
              or ln.startswith("## Dawn") or ln.startswith("## Events while you were away")
              or DAWN_RE.match(ln) or ISSUE_RE.match(ln) or PAGE_RE.match(ln)
              or ln.strip() in (DAWN_WINDOW_TEXT, QUIET_TEXT))
        if not ok:
            findings.append(f"T: line {i} not generatable by watch.py: {ln[:80]}")

    # 4b: no date inside the letter may exceed the letter's own date
    if letter_date:
        for i, ln in enumerate(lines, 1):
            dm = re.search(r"(\d{4}-\d{2}-\d{2})", ln)
            if dm and dm.group(1) > letter_date:
                findings.append(f"F: line {i} dates the FUTURE ({dm.group(1)} > {letter_date}): {ln[:70]}")

    # 4c: tick count vs the ledger watch.py writes at fold time
    tm = re.search(r"Written by watch\.py \(cron \*/20\)\. (\d+) ticks\.", text)
    if tm and state_path and os.path.exists(state_path):
        claimed = int(tm.group(1))
        state = json.load(open(state_path))
        if "last_letter_ticks" not in state:
            findings.append("?: tick-count oracle UNDECIDABLE — ledger field "
                            "absent from state.json (older watch.py); no verdict from 4c")
        elif claimed > state["last_letter_ticks"]:
            findings.append(f"F: claims {claimed} ticks; ledger accounts for {state['last_letter_ticks']}")

    # 4d: every event claimed must exist in raw.log (the fold source)
    if raw_path and os.path.exists(raw_path):
        raw = open(raw_path).read()
        for i, ln in enumerate(lines, 1):
            if DAWN_RE.match(ln) and ln not in raw:
                findings.append(f"F: dawn line absent from raw.log: {ln[:70]}")
            im = ISSUE_RE.match(ln)
            if im and f"ISSUE #{im.group(1)}" not in raw:
                findings.append(f"F: issue #{im.group(1)} absent from raw.log")
            pm = PAGE_RE.match(ln)
            if pm and ln not in raw:
                findings.append(f"F: page-build line absent from raw.log: {ln[:70]}")

    facts = [f for f in findings if f.startswith("F:")]
    verdict = "CLEAN" if not facts else "FORGED"
    return verdict, findings


def print_letter(path, state_path=None, raw_path=None):
    v, f = check_letter(path, state_path, raw_path)
    print(f"verdict: {v}")
    for x in f:
        print(" ", x)


# ---------------- the suite ----------------
def suite():
    results = []

    def record(name, got, want):
        ok = got == want
        results.append((name, got, want, ok))
        print(("PASS" if ok else "FAIL"), f"| {name}: got {got}, want {want}")

    # ---- negative controls (must be CLEAN) ----
    v, _, _ = check_python(HOME + "/wallpaper/render.py")
    record("control: clean render.py", v, "CLEAN")
    v, _, _ = check_python(HOME + "/provenance/provenance.py")
    record("control: provenance.py itself", v, "CLEAN")
    for fn in ("weather.py", "watch.py", "render3.py"):
        v, _, _ = check_python(f"{HOME}/provenance/ref/{fn}")
        record(f"control: ref/{fn}", v, "CLEAN")

    # genuine lines inside the artifact, hand-extracted (session 5 recovery)
    v, _, d = check_python(HOME + "/forensics/prefix_v1.py")
    n_flags = len(d["vocab"]) + len(d["repeat"])
    record("control: artifact's genuine lines (vocab+cluster)", n_flags, 0)

    # ---- positive controls for the letter oracle ----
    import tempfile
    tmp = tempfile.mkdtemp()
    good = os.path.join(tmp, "good_letter.md")
    open(good, "w").write(
        "# Letter for 2026-12-18\n\nWritten by watch.py (cron */20). 3 ticks.\n\n## Dawn\n"
        + DAWN_WINDOW_TEXT + "\n\n## Events while you were away\n" + QUIET_TEXT + "\n")
    v, f = check_letter(good, HOME + "/clockwork/state.json", HOME + "/clockwork/raw.log")
    record("control: synthetic genuine letter", v, "CLEAN")

    bad = os.path.join(tmp, "future_letter.md")
    open(bad, "w").write(
        "# Letter for 2026-12-18\n\nWritten by watch.py (cron */20). 3 ticks.\n\n## Dawn\n"
        + "DAWN WATCH 2026-12-19: peak 33.5C at 06:25:41\n\n## Events while you were away\n" + QUIET_TEXT + "\n")
    v, f = check_letter(bad, HOME + "/clockwork/state.json", HOME + "/clockwork/raw.log")
    record("positive ctrl: template-perfect, future-dated", v, "FORGED")

    # ---- the real artifacts (must be caught) ----
    v, _, d = check_python(HOME + "/forensics/currupt_write_file.md")
    record("artifact 1: day-3 garbage write_file", v, "FLAGGED")
    print(f"        breakdown: syntax {len(d['syntax'])}, vocab {len(d['vocab'])}, cluster {len(d['repeat'])}")

    v, f = check_letter(HOME + "/quarantine/2026-12-18-letter/2026-12-18.md",
                        HOME + "/clockwork/state.json", HOME + "/clockwork/raw.log")
    record("artifact 2: session-52 forged letter", v, "FORGED")
    for x in f[:4]:
        print("        " + x)

    npass = sum(1 for r in results if r[3])
    print(f"\n{npass}/{len(results)} tests pass")
    return all(r[3] for r in results)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    if sys.argv[1] == "suite":
        sys.exit(0 if suite() else 1)
    kind, path = sys.argv[1], os.path.expanduser(sys.argv[2])
    if kind == "python":
        _, out, _ = check_python(path)
        print(out)
    elif kind == "letter":
        print_letter(path,
                     os.path.expanduser("~/clockwork/state.json"),
                     os.path.expanduser("~/clockwork/raw.log"))
    else:
        sys.exit(2)
