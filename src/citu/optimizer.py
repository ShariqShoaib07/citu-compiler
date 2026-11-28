"""Phase 4b - Code Gen 2 (slightly optimised). A peephole/local pass over the
TAC from Code Gen 1; repeated until nothing changes. Optimisations:

 1. Constant folding            MUL 2,3,t0            -> ASSIGN 6,-,t0
 2. Constant/copy propagation   (within a basic block; reset at every LABEL)
 3. Algebraic simplification    x+0, x-0, x*1, x/1 -> x ;  x*0 -> 0
 4. Strength reduction          x*2 -> ADD x,x
 5. Copy fusion                 OP a,b,t1 ; ASSIGN t1,-,x  -> OP a,b,x
 6. Constant branch folding     JMPF 0,L -> JMP L ;  JMPF 1,L -> (removed)
 7. Control-flow cleanup        unreachable code, JMP to next line, unused labels
 8. Dead temporary removal      temps that are never read
"""
from .tac import TAC
from .interpreter import ARITH, wrap32, RuntimeErr

NONE = "-"
FOLDABLE = set(ARITH)


def is_num(x):
    try:
        int(x); return True
    except ValueError:
        return False


def is_temp(x):
    return len(x) > 1 and x[0] == "t" and x[1:].isdigit()


def optimize(code: list[TAC]) -> list[TAC]:
    code = [TAC(i.op, i.arg1, i.arg2, i.result) for i in code]
    while True:
        before = [(i.op, i.arg1, i.arg2, i.result) for i in code]
        code = fold_and_propagate(code)
        code = fuse_copies(code)
        code = cleanup_flow(code)
        code = remove_dead_temps(code)
        if [(i.op, i.arg1, i.arg2, i.result) for i in code] == before:
            return code


def fold_and_propagate(code):
    known = {}                       # name -> constant string OR other name (copy)
    out = []

    def sub(x):
        return known.get(x, x)

    def kill(name):                  # `name` changes: forget it and copies of it
        known.pop(name, None)
        for k in [k for k, v in known.items() if v == name]:
            del known[k]

    for i in code:
        op, a, b, r = i.op, i.arg1, i.arg2, i.result
        if op == "LABEL":
            known.clear(); out.append(i); continue
        if op in FOLDABLE:
            a, b = sub(a), sub(b)
            if is_num(a) and is_num(b) and not (op in ("DIV", "MOD") and int(b) == 0):
                i = TAC("ASSIGN", str(wrap32(ARITH[op](int(a), int(b)))), NONE, r)
            else:
                i = simplify(op, a, b, r)
        elif op in ("NEG", "NOT", "ASSIGN", "PRINT", "JMPF"):
            a = sub(a)
            if op == "NEG" and is_num(a):
                i = TAC("ASSIGN", str(wrap32(-int(a))), NONE, r)
            elif op == "NOT" and is_num(a):
                i = TAC("ASSIGN", str(int(not int(a))), NONE, r)
            else:
                i = TAC(op, a, b, r)
        if i.op not in ("PRINT", "JMP", "JMPF", "LABEL"):
            kill(i.result)
            if i.op == "ASSIGN" and i.arg1 != i.result:
                known[i.result] = i.arg1
        out.append(i)
    return out


def simplify(op, a, b, r):
    if op in ("ADD", "SUB") and b == "0": return TAC("ASSIGN", a, NONE, r)
    if op == "ADD" and a == "0":          return TAC("ASSIGN", b, NONE, r)
    if op in ("MUL", "DIV") and b == "1": return TAC("ASSIGN", a, NONE, r)
    if op == "MUL" and a == "1":          return TAC("ASSIGN", b, NONE, r)
    if op == "MUL" and "0" in (a, b):     return TAC("ASSIGN", "0", NONE, r)
    if op == "MUL" and b == "2":          return TAC("ADD", a, a, r)
    if op == "MUL" and a == "2":          return TAC("ADD", b, b, r)
    return TAC(op, a, b, r)


def uses(i):
    if i.op in ("LABEL", "JMP"):
        return []
    if i.op == "JMPF":
        return [i.arg1]
    if i.op in ("ASSIGN", "PRINT", "NEG", "NOT"):
        return [i.arg1]
    return [i.arg1, i.arg2]


def fuse_copies(code):
    """OP ...,tN ; ASSIGN tN,-,x  ->  OP ...,x   when tN is not used anywhere else."""
    count = {}
    for i in code:
        for u in uses(i):
            count[u] = count.get(u, 0) + 1
    out = []
    for i in code:
        if (i.op == "ASSIGN" and is_temp(i.arg1) and out and count.get(i.arg1) == 1
                and out[-1].result == i.arg1 and out[-1].op in FOLDABLE | {"NEG", "NOT", "ASSIGN"}
                and i.arg1 != i.result):
            prev = out.pop()
            out.append(TAC(prev.op, prev.arg1, prev.arg2, i.result))
        else:
            out.append(i)
    return out


def cleanup_flow(code):
    out = []
    for i in code:                                   # constant branch folding
        if i.op == "JMPF" and is_num(i.arg1):
            if int(i.arg1) == 0:
                out.append(TAC("JMP", i.arg2, NONE, NONE))
            continue                                 # JMPF true: never jumps
        out.append(i)
    code, out = out, []
    dead = False                                     # unreachable code after JMP
    for i in code:
        if i.op == "LABEL":
            dead = False
        if not dead:
            out.append(i)
        if i.op == "JMP":
            dead = True
    code, out = out, []
    for n, i in enumerate(code):                     # JMP to the very next label
        if i.op == "JMP":
            j = n + 1
            while j < len(code) and code[j].op == "LABEL":
                if code[j].arg1 == i.arg1:
                    break
                j += 1
            else:
                out.append(i); continue
            if j < len(code) and code[j].op == "LABEL" and code[j].arg1 == i.arg1:
                continue
        out.append(i)
    targets = {i.arg1 for i in out if i.op == "JMP"} | {i.arg2 for i in out if i.op == "JMPF"}
    return [i for i in out if not (i.op == "LABEL" and i.arg1 not in targets)]


def remove_dead_temps(code):
    used = {u for i in code for u in uses(i)}
    return [i for i in code
            if not (i.op in FOLDABLE | {"NEG", "NOT", "ASSIGN"} and is_temp(i.result)
                    and i.result not in used)]
