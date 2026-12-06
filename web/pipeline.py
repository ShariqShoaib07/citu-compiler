"""Bridge between the web interface and the REAL Citu compiler.

Nothing here is simulated: every stage calls the same functions that
`python -m citu.main` uses (lexer, parser, semantic analyzer, TAC generator,
the three optimisers, Exe Gen, Linker, VM). This module only runs them
in-process, times them, and packages each stage's result as JSON.

Safety: source size is capped, the VM / TAC interpreter have hard step limits
(an infinite loop becomes a normal runtime error), the output is capped, and
recursion errors are caught.
"""
import difflib
import io
import re
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from citu.lexer import tokenize, CituError            # noqa: E402
from citu.parser import Parser                         # noqa: E402
from citu.semantic import SemanticAnalyzer             # noqa: E402
from citu.codegen import TACGenerator                  # noqa: E402
from citu.optimizer import optimize, FOLDABLE, is_num, is_temp  # noqa: E402
from citu.optimizer1 import optimize1                  # noqa: E402
from citu.optimizer2 import optimize2                  # noqa: E402
from citu.objfile import dump_object                   # noqa: E402
from citu.exegen import generate_object                # noqa: E402
from citu.runtime import runtime_object                # noqa: E402
from citu.linker import link, dump_executable, LinkError  # noqa: E402
from citu.vm import load_executable, run_executable    # noqa: E402
from citu.interpreter import TACInterpreter, RuntimeErr, ARITH, wrap32  # noqa: E402
from citu.messages import MESSAGES, set_lang, msg, snippet  # noqa: E402

MAX_SOURCE = 20_000          # characters
MAX_STEPS = 200_000          # VM / interpreter step limit (infinite-loop guard)
MAX_OUTPUT_LINES = 500
MAX_TRACE_STEPS = 4_000

STAGE_IDS = ["lexer", "parser", "semantic", "codegen1", "codegen2",
             "opt1", "opt2", "exegen", "linker", "vm"]

_LOCK = threading.Lock()     # the language setting is global state


# ---------------------------------------------------------------- error keys
def _templates():
    out = []
    for key, texts in MESSAGES.items():
        for text in texts.values():
            pat = re.escape(text)
            pat = re.sub(r"\\\{(\w+)\\\}", r"(?P<\1>.+?)", pat)
            out.append((key, re.compile("^" + pat + "$")))
    return out


_TEMPLATES = _templates()
_PREFIX = re.compile(r"^.*?(?:\(line \d+, column \d+\)|at \d+:\d+): (.*)$", re.S)


def classify(text: str) -> str:
    """Which compiler message (key in messages.MESSAGES) is this text?"""
    for key, rx in _TEMPLATES:
        if rx.match(text):
            return key
    return "unknown"


def _error(stage, phase, line, col, text, source):
    return {"stage": stage, "phase": phase, "line": line, "col": col,
            "text": text, "key": classify(text),
            "snippet": snippet(source, line, col)}


# ----------------------------------------------------------------- TAC diffs
def _hint_removed(i):
    if i[0] in ("LABEL", "JMP", "JMPF"):
        return "control-flow cleanup"
    if is_temp(i[3]):
        return "dead / merged temporary"
    return "dead or redundant assignment"


def _hint_changed(old, new):
    if old[0] == "JMPF" and new[0] == "JMP":
        return "constant branch folded"
    if new[0] == "ASSIGN" and is_num(new[1]) and old[0] in FOLDABLE | {"NEG", "NOT"}:
        return "constant folding"
    if old[0] == "MUL" and new[0] == "ADD":
        return "strength reduction (x*2 -> x+x)"
    if new[0] == "ASSIGN" and old[0] in FOLDABLE:
        return "algebraic simplification"
    if old[3] != new[3]:
        return "copy fusion"
    if new[0] == "ASSIGN" and old[0] == "ASSIGN":
        return "copy propagation"
    return "constant / copy propagation"


def diff_tac(before, after):
    A, B = [tuple(i) for i in before], [tuple(i) for i in after]
    brows, arows = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if tag == "equal":
            brows += [{"t": list(x), "s": "keep"} for x in A[i1:i2]]
            arows += [{"t": list(x), "s": "keep"} for x in B[j1:j2]]
        elif tag == "delete":
            brows += [{"t": list(x), "s": "removed", "hint": _hint_removed(x)} for x in A[i1:i2]]
        elif tag == "insert":
            arows += [{"t": list(x), "s": "new", "hint": "rewritten"} for x in B[j1:j2]]
        else:
            if i2 - i1 == j2 - j1:
                for x, y in zip(A[i1:i2], B[j1:j2]):
                    h = _hint_changed(x, y)
                    brows.append({"t": list(x), "s": "changed", "hint": h})
                    arows.append({"t": list(y), "s": "new", "hint": h})
            else:
                brows += [{"t": list(x), "s": "removed", "hint": _hint_removed(x)} for x in A[i1:i2]]
                arows += [{"t": list(y), "s": "new", "hint": "rewritten"} for y in B[j1:j2]]
    return brows, arows


def _tac_list(code):
    return [[i.op, i.arg1, i.arg2, i.result] for i in code]


# --------------------------------------------------------------- stepping VM
class StepVM:
    """Executes a linked program one instruction at a time (for the debugger).
    Uses exactly the same arithmetic as citu.vm.run_executable."""

    def __init__(self, code, entry, ndata):
        self.code, self.pc = code, entry
        self.data, self.stack, self.calls, self.out = [0] * ndata, [], [], []
        self.halted, self.error, self.steps = False, None, 0

    def step(self):
        if self.halted:
            return
        self.steps += 1
        if self.steps > MAX_STEPS:
            self.halted, self.error = True, ("rt_steps", msg("rt_steps")); return
        if not 0 <= self.pc < len(self.code):
            self.halted, self.error = True, ("pc", f"program counter out of range ({self.pc})"); return
        op, x = self.code[self.pc]
        self.pc += 1
        try:
            if op == "PUSH": self.stack.append(x)
            elif op == "LOAD": self.stack.append(self.data[x])
            elif op == "STORE": self.data[x] = self.stack.pop()
            elif op in ARITH:
                b, a = self.stack.pop(), self.stack.pop()
                self.stack.append(wrap32(ARITH[op](a, b)))
            elif op == "NEG": self.stack.append(wrap32(-self.stack.pop()))
            elif op == "NOT": self.stack.append(int(not self.stack.pop()))
            elif op == "JMP": self.pc = x
            elif op == "JZ":
                if not self.stack.pop():
                    self.pc = x
            elif op == "CALL": self.calls.append(self.pc); self.pc = x
            elif op == "RET": self.pc = self.calls.pop()
            elif op == "OUT": self.out.append(self.stack.pop())
            elif op == "HALT": self.halted = True
        except RuntimeErr as e:
            self.halted, self.error = True, (classify(str(e)), str(e))
        except IndexError:
            self.halted, self.error = True, ("stack", "stack underflow")

    def snapshot(self, pc, op, x):
        return {"pc": pc, "op": op, "x": x, "stack": list(self.stack),
                "data": list(self.data), "calls": list(self.calls),
                "out": len(self.out)}


# ------------------------------------------------------------------ pipeline
def _ast_size(d):
    return 1 + sum(_ast_size(c) for c in d["children"])


def _new_stage(sid):
    return {"id": sid, "status": "skip", "ms": 0, "data": {}}


def _run(source: str):
    stages = {sid: _new_stage(sid) for sid in STAGE_IDS}
    errors = []
    result = {"ok": False, "stages": stages, "errors": errors,
              "output": [], "run": None, "optimizer": None, "verify": None}

    def done(sid, t0, **data):
        s = stages[sid]
        s["status"], s["ms"], s["data"] = "pass", round((time.perf_counter() - t0) * 1000, 2), data

    def fail(sid, t0, errs):
        stages[sid]["status"] = "fail"
        stages[sid]["ms"] = round((time.perf_counter() - t0) * 1000, 2)
        errors.extend(errs)
        return result

    if len(source) > MAX_SOURCE:
        t0 = time.perf_counter()
        return fail("lexer", t0, [{"stage": "lexer", "phase": "Lexical", "line": 1, "col": 1,
                                   "text": f"source too long (max {MAX_SOURCE} characters)",
                                   "key": "too_long", "snippet": ""}])

    # 1 lexer
    t0 = time.perf_counter()
    try:
        tokens = tokenize(source)
    except CituError as e:
        return fail("lexer", t0, [_error("lexer", "Lexical", e.line, e.col, e.msg, source)])
    done("lexer", t0, tokens=[{"t": t.type, "x": t.lexeme, "l": t.line, "c": t.col} for t in tokens],
         count=len(tokens))

    # 2 parser
    t0 = time.perf_counter()
    try:
        ast = Parser(tokens).parse()
    except CituError as e:
        return fail("parser", t0, [_error("parser", "Syntax", e.line, e.col, e.msg, source)])
    except RecursionError:
        return fail("parser", t0, [{"stage": "parser", "phase": "Syntax", "line": 1, "col": 1,
                                    "text": "program is nested too deeply", "key": "too_deep",
                                    "snippet": ""}])
    tree = ast.to_dict()
    done("parser", t0, ast=tree, nodes=_ast_size(tree))

    # 3 semantic analyzer
    t0 = time.perf_counter()
    sem = SemanticAnalyzer()
    sem_errors = sem.analyze(ast)
    if sem_errors:
        errs = []
        for e in sem_errors:
            m = _PREFIX.match(str(e))
            errs.append(_error("semantic", "Semantic", e.line, e.col, m.group(1) if m else str(e), source))
        stages["semantic"]["data"] = {"symbols": [{"scope": s.scope, "name": s.name, "type": s.dtype,
                                                    "line": s.line} for s in sem.table.all]}
        return fail("semantic", t0, errs)
    done("semantic", t0, ast=ast.to_dict(),
         symbols=[{"scope": s.scope, "name": s.name, "type": s.dtype, "line": s.line}
                  for s in sem.table.all])

    # 4 code gen 1
    t0 = time.perf_counter()
    tac1 = TACGenerator().generate(ast)
    done("codegen1", t0, tac=_tac_list(tac1), count=len(tac1))

    # 5-7 the three optimisers, chained exactly like `--opt --opt1 --opt2`
    chain, prev = [("codegen2", optimize), ("opt1", optimize1), ("opt2", optimize2)], tac1
    levels = [{"id": "codegen1", "name": "Original TAC", "count": len(tac1)}]
    for sid, fn in chain:
        t0 = time.perf_counter()
        cur = fn(prev)
        before, after = diff_tac(_tac_list(prev), _tac_list(cur))
        done(sid, t0, tac=_tac_list(cur), count=len(cur), before_count=len(prev),
             before_rows=before, after_rows=after)
        levels.append({"id": sid, "count": len(cur)})
        prev = cur
    final = prev
    orig = len(tac1)
    for lv in levels:
        lv["reduction"] = round(100 * (orig - lv["count"]) / orig, 1) if orig else 0.0
    result["optimizer"] = {"levels": levels}

    # 8 exe gen
    t0 = time.perf_counter()
    obj = generate_object(final, "program")
    rt = runtime_object()
    done("exegen", t0, obj=dump_object(obj), runtime=dump_object(rt),
         instructions=sum(1 for i in obj.text if i[0] == "op"), data=list(obj.data))

    # 9 linker
    t0 = time.perf_counter()
    try:
        image = link([rt, obj])
    except LinkError as e:
        return fail("linker", t0, [{"stage": "linker", "phase": "Link", "line": 1, "col": 1,
                                    "text": str(e), "key": "link", "snippet": ""}])
    rt_len = sum(1 for i in rt.text if i[0] == "op")
    rows = [{"addr": n, "op": op, "x": x, "note": note,
             "module": "runtime" if n < rt_len else "program"}
            for n, (op, x, note) in enumerate(image.code)]
    exe_text = dump_executable(image)
    done("linker", t0, exe=exe_text, entry=image.entry, ndata=image.ndata, rows=rows,
         symbols=image.symbols, data_names=image.data_names, runtime_size=rt_len)

    # 10 VM (the same load/run functions the CLI uses) + cross-check
    t0 = time.perf_counter()
    out = io.StringIO()
    run = {"status": "ok", "kind": None, "message": ""}
    try:
        code, entry, ndata = load_executable(exe_text)
        run_executable(code, entry, ndata, out=out, max_steps=MAX_STEPS)
    except RuntimeErr as e:
        run = {"status": "error", "kind": classify(str(e)), "message": str(e)}
    lines = out.getvalue().split("\n")[:-1]
    # how many instructions did it take? (separate stepping run, same semantics)
    vm = StepVM(code, entry, ndata)
    while not vm.halted:
        vm.step()
    tac_out = io.StringIO()
    try:
        TACInterpreter(tac_out, max_steps=MAX_STEPS).run(final)
        tac_status = "ok"
    except RuntimeErr:
        tac_status = "error"
    tac_lines = tac_out.getvalue().split("\n")[:-1]
    verify = {"tac_matches_vm": tac_lines == lines and tac_status == run["status"],
              "stepper_matches_vm": [str(v) for v in vm.out] == lines}
    truncated = len(lines) > MAX_OUTPUT_LINES
    result["output"] = lines[:MAX_OUTPUT_LINES]
    result["run"] = {**run, "steps": vm.steps, "truncated": truncated, "lines": len(lines)}
    result["verify"] = verify
    t = stages["vm"]
    t["ms"] = round((time.perf_counter() - t0) * 1000, 2)
    t["status"] = "pass" if run["status"] == "ok" else "fail"
    t["data"] = {"output": result["output"], "steps": vm.steps, "entry": entry, "ndata": ndata}
    if run["status"] != "ok":
        errors.append({"stage": "vm", "phase": "Runtime", "line": 0, "col": 0,
                       "text": run["message"], "key": run["kind"], "snippet": ""})
    result["ok"] = run["status"] == "ok"
    return result


def run_pipeline(source: str, lang: str = "ur") -> dict:
    """Compile and run `source`; returns every stage's real output as JSON-able data."""
    if lang not in ("ur", "en"):
        lang = "ur"
    with _LOCK:
        set_lang(lang)
        try:
            res = _run(source)
        finally:
            set_lang("ur")
    res["stages"] = [res["stages"][sid] for sid in STAGE_IDS]
    res["lang"] = lang
    return res


def trace_program(source: str, lang: str = "ur") -> dict:
    """Instruction-by-instruction execution trace of the linked executable."""
    res = run_pipeline(source, lang)
    link_stage = next(s for s in res["stages"] if s["id"] == "linker")
    if link_stage["status"] != "pass":
        return {"ok": False, "errors": res["errors"]}
    exe_text = link_stage["data"]["exe"]
    code, entry, ndata = load_executable(exe_text)
    vm = StepVM(code, entry, ndata)
    steps = []
    while not vm.halted and len(steps) < MAX_TRACE_STEPS:
        pc = vm.pc
        op, x = code[pc] if 0 <= pc < len(code) else ("?", None)
        vm.step()
        steps.append(vm.snapshot(pc, op, x))
    return {"ok": True, "steps": steps, "truncated": not vm.halted,
            "error": vm.error[1] if vm.error else None,
            "error_key": vm.error[0] if vm.error else None,
            "output": [str(v) for v in vm.out[:MAX_OUTPUT_LINES]],
            "data_names": link_stage["data"]["data_names"], "rows": link_stage["data"]["rows"]}
