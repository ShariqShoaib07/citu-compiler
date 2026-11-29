"""Phase 6a - Exe Gen: translate TAC into an object file for the Citu stack machine.

Every TAC instruction becomes a short, fixed sequence of stack-machine code:

    ASSIGN a,-,r     LOAD/PUSH a ; STORE r
    ADD a,b,r        LOAD/PUSH a ; LOAD/PUSH b ; ADD ; STORE r      (same for all binary ops)
    NEG / NOT a,-,r  LOAD/PUSH a ; NEG ; STORE r
    LABEL L          L:
    JMP L            JMP L
    JMPF c,L         LOAD/PUSH c ; JZ L
    PRINT a          LOAD/PUSH a ; CALL __print        (__print lives in the runtime)

The program body is exported as `main`; `__print` is an external symbol that the
linker resolves against the runtime object (runtime.py).
"""
from .objfile import ObjectFile
from .tac import TAC

BINARY = {"ADD", "SUB", "MUL", "DIV", "MOD", "LT", "LE", "GT", "GE", "EQ", "NE", "AND", "OR"}


def _is_num(x):
    try:
        int(x); return True
    except ValueError:
        return False


def generate_object(code: list[TAC], module: str = "program") -> ObjectFile:
    obj = ObjectFile(module, exports=["main"], externs=[])
    data, text = [], [("label", "main")]

    def var(name):
        if name not in data:
            data.append(name)
        return name

    def push(x):                                   # constant -> PUSH, name -> LOAD
        text.append(("op", "PUSH", x) if _is_num(x) else ("op", "LOAD", var(x)))

    def op(name, operand=None):
        text.append(("op", name, operand))

    for i in code:
        if i.op in BINARY:
            push(i.arg1); push(i.arg2); op(i.op); op("STORE", var(i.result))
        elif i.op in ("NEG", "NOT"):
            push(i.arg1); op(i.op); op("STORE", var(i.result))
        elif i.op == "ASSIGN":
            push(i.arg1); op("STORE", var(i.result))
        elif i.op == "LABEL":
            text.append(("label", i.arg1))
        elif i.op == "JMP":
            op("JMP", i.arg1)
        elif i.op == "JMPF":
            push(i.arg1); op("JZ", i.arg2)
        elif i.op == "PRINT":
            push(i.arg1); op("CALL", "__print")
        else:
            raise ValueError(f"exegen: unknown TAC op {i.op}")
    op("RET")
    obj.data, obj.text = data, text
    obj.externs = ["__print"]
    return obj
