"""Phase 5a - Optimizer 1: LOCAL optimisations (inside one basic block).

A basic block is straight-line code between LABELs/jumps, so every fact below
is reset at each LABEL. Passes (repeated to a fixed point):
  1. constant folding, constant & copy propagation, algebraic simplification
     and strength reduction (shared with Code Gen 2: optimizer.fold_and_propagate)
  2. local common-subexpression elimination (CSE):
        MUL a,b,t0 ; ... ; MUL a,b,t5   ->   second becomes ASSIGN t0,-,t5
     (commutative operators are matched either way round: a+b == b+a)
  3. copy fusion          OP a,b,t ; ASSIGN t,-,x  ->  OP a,b,x
  4. removal of temporaries that are never read
"""
from .tac import TAC
from .optimizer import (FOLDABLE, NONE, fold_and_propagate, fuse_copies,
                        remove_dead_temps, is_num)

COMMUTATIVE = {"ADD", "MUL", "EQ", "NE", "AND", "OR"}


def local_cse(code):
    avail = {}                         # (op, a, b) -> variable holding the value
    out = []
    for i in code:
        if i.op == "LABEL":
            avail.clear(); out.append(i); continue
        if i.op in ("JMP", "JMPF", "PRINT"):
            out.append(i); continue
        key = None
        if i.op in FOLDABLE:
            a, b = i.arg1, i.arg2
            if i.op in COMMUTATIVE and b < a:
                a, b = b, a
            key = (i.op, a, b)
            if key in avail and avail[key] != i.result:
                i = TAC("ASSIGN", avail[key], NONE, i.result)
                key = None
        r = i.result
        for k in [k for k, v in avail.items() if v == r or r in (k[1], k[2])]:
            del avail[k]               # r is redefined: facts that mention r are stale
        if key and r not in (i.arg1, i.arg2):
            avail[key] = r
        out.append(i)
    return out


def optimize1(code: list[TAC]) -> list[TAC]:
    code = [TAC(i.op, i.arg1, i.arg2, i.result) for i in code]
    while True:
        before = [(i.op, i.arg1, i.arg2, i.result) for i in code]
        code = fold_and_propagate(code)
        code = local_cse(code)
        code = fuse_copies(code)
        code = remove_dead_temps(code)
        if [(i.op, i.arg1, i.arg2, i.result) for i in code] == before:
            return code
