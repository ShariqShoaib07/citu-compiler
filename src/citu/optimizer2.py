"""Phase 5b - Optimizer 2: GLOBAL optimisations (across basic blocks, using a
control-flow graph and data-flow analysis). Passes (repeated to a fixed point):

  1. Global constant propagation + folding
        forward data-flow over the CFG; a variable is a known constant at a
        block entry only if EVERY path into the block agrees on its value.
  2. Jump threading             JMP L1 ... L1: JMP L2   ->   JMP L2
  3. Control-flow cleanup       constant branches, unreachable code,
        jump-to-next-line, unused labels   (shared with Code Gen 2)
  4. Dead-store elimination     backward LIVENESS analysis; an assignment to a
        variable that is never read afterwards is removed. Only `likho`
        output is observable, so this also removes dead user variables.
"""
from .tac import TAC
from .optimizer import FOLDABLE, NONE, cleanup_flow, is_num, uses
from .interpreter import ARITH, wrap32

DEFS = FOLDABLE | {"NEG", "NOT", "ASSIGN"}


# ---------------------------------------------------------------- CFG
def build_cfg(code):
    """Return (blocks, succs, preds); blocks are lists of instructions."""
    blocks, cur = [], []
    for i in code:
        if i.op == "LABEL" and cur:
            blocks.append(cur); cur = []
        cur.append(i)
        if i.op in ("JMP", "JMPF"):
            blocks.append(cur); cur = []
    if cur:
        blocks.append(cur)
    at = {b[0].arg1: n for n, b in enumerate(blocks) if b[0].op == "LABEL"}
    succs = []
    for n, b in enumerate(blocks):
        last, s = b[-1], []
        if last.op == "JMP":
            s = [at[last.arg1]]
        elif last.op == "JMPF":
            s = [at[last.arg2]] + ([n + 1] if n + 1 < len(blocks) else [])
        elif n + 1 < len(blocks):
            s = [n + 1]
        succs.append(s)
    preds = [[] for _ in blocks]
    for n, s in enumerate(succs):
        for m in s:
            preds[m].append(n)
    return blocks, succs, preds


# ------------------------------------------------ 1. global constant propagation
def transfer(i, state):
    """Rewrite one instruction using constants in `state`, then update `state`."""
    op, a, b, r = i.op, i.arg1, i.arg2, i.result
    if op in FOLDABLE:
        a, b = state.get(a, a), state.get(b, b)
        if is_num(a) and is_num(b) and not (op in ("DIV", "MOD") and int(b) == 0):
            i = TAC("ASSIGN", str(wrap32(ARITH[op](int(a), int(b)))), NONE, r)
        else:
            i = TAC(op, a, b, r)
    elif op in ("NEG", "NOT", "ASSIGN", "PRINT", "JMPF"):
        a = state.get(a, a)
        if op == "NEG" and is_num(a):
            i = TAC("ASSIGN", str(wrap32(-int(a))), NONE, r)
        elif op == "NOT" and is_num(a):
            i = TAC("ASSIGN", str(int(not int(a))), NONE, r)
        else:
            i = TAC(op, a, b, r)
    if i.op in DEFS:
        if i.op == "ASSIGN" and is_num(i.arg1):
            state[i.result] = i.arg1
        else:
            state.pop(i.result, None)
    return i


def global_const_prop(code):
    blocks, succs, preds = build_cfg(code)
    if not blocks:
        return code
    out_state = [None] * len(blocks)          # None = not visited yet (TOP)
    in_state = [None] * len(blocks)
    changed = True
    while changed:
        changed = False
        for n, b in enumerate(blocks):
            ins = [out_state[p] for p in preds[n] if out_state[p] is not None]
            if n == 0:
                ins.append({})                # program entry: nothing known
            if not ins:
                continue
            state = dict(ins[0])
            for o in ins[1:]:                 # meet = keep only agreeing constants
                state = {k: v for k, v in state.items() if o.get(k) == v}
            in_state[n] = dict(state)
            for i in b:
                transfer(i, state)
            if state != out_state[n]:
                out_state[n] = state; changed = True
    result = []
    for n, b in enumerate(blocks):
        if in_state[n] is None:               # unreachable: leave for cleanup
            result.extend(b); continue
        state = dict(in_state[n])
        result.extend(transfer(i, state) for i in b)
    return result


# ------------------------------------------------------- 2. jump threading
def thread_jumps(code):
    jump_to = {}
    for n, i in enumerate(code):
        if i.op == "LABEL":
            j = n + 1
            while j < len(code) and code[j].op == "LABEL":
                j += 1
            if j < len(code) and code[j].op == "JMP":
                jump_to[i.arg1] = code[j].arg1

    def final(l):
        seen = set()
        while l in jump_to and l not in seen:
            seen.add(l); l = jump_to[l]
        return l

    out = []
    for i in code:
        if i.op == "JMP":
            i = TAC("JMP", final(i.arg1), NONE, NONE)
        elif i.op == "JMPF":
            i = TAC("JMPF", i.arg1, final(i.arg2), NONE)
        out.append(i)
    return out


# ------------------------------------------------ 4. dead-store elimination
def _removable(i):
    if i.op not in DEFS:
        return False
    if i.op in ("DIV", "MOD"):               # keep: may raise division by zero
        return is_num(i.arg2) and int(i.arg2) != 0
    return True


def dead_store_elimination(code):
    blocks, succs, _ = build_cfg(code)
    live_in = [set() for _ in blocks]
    live_out = [set() for _ in blocks]

    def step(i, live):                        # backward transfer of one instruction
        if i.op in DEFS:
            live = live - {i.result}
        return live | {u for u in uses(i) if not is_num(u)}

    changed = True
    while changed:
        changed = False
        for n in range(len(blocks) - 1, -1, -1):
            out = set().union(*(live_in[s] for s in succs[n])) if succs[n] else set()
            live = set(out)
            for i in reversed(blocks[n]):
                live = step(i, live)
            if out != live_out[n] or live != live_in[n]:
                live_out[n], live_in[n], changed = out, live, True
    result = []
    for n, b in enumerate(blocks):
        live, kept = set(live_out[n]), []
        for i in reversed(b):
            if i.op in DEFS and i.result not in live and _removable(i):
                continue
            live = step(i, live)
            kept.append(i)
        result.extend(reversed(kept))
    return result


def optimize2(code: list[TAC]) -> list[TAC]:
    code = [TAC(i.op, i.arg1, i.arg2, i.result) for i in code]
    while True:
        before = [(i.op, i.arg1, i.arg2, i.result) for i in code]
        code = global_const_prop(code)
        code = thread_jumps(code)
        code = cleanup_flow(code)
        code = dead_store_elimination(code)
        if [(i.op, i.arg1, i.arg2, i.result) for i in code] == before:
            return code
