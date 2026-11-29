"""Phase 6c - Loader / virtual machine: runs a linked executable (.cexe).

    python -m citu.vm out/hello.cexe

Machine: a code array, a data area of 32-bit integer slots, an operand stack
and a call stack. Arithmetic is shared with the TAC interpreter (32-bit
wrap-around, C-style truncating / and %).
"""
import sys
from .messages import msg
from .interpreter import ARITH, wrap32, RuntimeErr


class ExeFormatError(Exception):
    pass


def load_executable(text: str):
    lines = [l.split(";")[0].strip() for l in text.splitlines()]
    lines = [l for l in lines if l]
    if not lines or lines[0] != "CITUEXE 1":
        raise ExeFormatError("not a Citu executable (bad header)")
    try:
        entry = int(lines[1].split()[1]); ndata = int(lines[2].split()[1])
        if lines[3] != "CODE":
            raise ValueError
    except (IndexError, ValueError):
        raise ExeFormatError("corrupt executable header")
    code = []
    for l in lines[4:]:
        parts = l.split()
        code.append((parts[1], int(parts[2]) if len(parts) > 2 else None))
    return code, entry, ndata


def run_executable(code, entry, ndata, out=None, max_steps=10_000_000):
    out = out or sys.stdout
    data, stack, calls = [0] * ndata, [], []
    pc = entry
    steps = 0
    while True:
        steps += 1
        if steps > max_steps:
            raise RuntimeErr(msg("rt_steps"))
        if not 0 <= pc < len(code):
            raise RuntimeErr(f"program counter out of range ({pc})")
        op, x = code[pc]; pc += 1
        if op == "PUSH":   stack.append(x)
        elif op == "LOAD": stack.append(data[x])
        elif op == "STORE": data[x] = stack.pop()
        elif op in ARITH:
            b, a = stack.pop(), stack.pop()
            stack.append(wrap32(ARITH[op](a, b)))
        elif op == "NEG":  stack.append(wrap32(-stack.pop()))
        elif op == "NOT":  stack.append(int(not stack.pop()))
        elif op == "JMP":  pc = x
        elif op == "JZ":
            if not stack.pop():
                pc = x
        elif op == "CALL": calls.append(pc); pc = x
        elif op == "RET":  pc = calls.pop()
        elif op == "OUT":  print(stack.pop(), file=out)
        elif op == "HALT": return
        else:
            raise RuntimeErr(f"unknown instruction {op}")


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print("usage: python -m citu.vm <file.cexe>"); return 2
    try:
        code, entry, ndata = load_executable(open(args[0]).read())
        run_executable(code, entry, ndata)
    except (ExeFormatError, RuntimeErr) as e:
        print(msg("runtime_error", text=e)); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
