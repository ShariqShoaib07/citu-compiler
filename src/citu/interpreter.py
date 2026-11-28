"""TAC interpreter: runs a list[TAC] and prints the output of `likho`.
Values are 32-bit signed ints; comparisons/logic give 1 or 0; '/' and '%'
truncate toward zero like C."""
import sys
from .tac import TAC


class RuntimeErr(Exception):
    pass


def wrap32(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v & 0x80000000 else v


def _div(a, b):
    if b == 0:
        raise RuntimeErr("division by zero")
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


ARITH = {
    "ADD": lambda a, b: a + b, "SUB": lambda a, b: a - b, "MUL": lambda a, b: a * b,
    "DIV": _div, "MOD": lambda a, b: a - _div(a, b) * b,
    "LT": lambda a, b: int(a < b), "LE": lambda a, b: int(a <= b),
    "GT": lambda a, b: int(a > b), "GE": lambda a, b: int(a >= b),
    "EQ": lambda a, b: int(a == b), "NE": lambda a, b: int(a != b),
    "AND": lambda a, b: int(bool(a) and bool(b)), "OR": lambda a, b: int(bool(a) or bool(b)),
}


class TACInterpreter:
    def __init__(self, out=None, max_steps=10_000_000):
        self.out, self.max_steps = out or sys.stdout, max_steps
        self.env: dict[str, int] = {}

    def val(self, x):
        try:
            return int(x)
        except ValueError:
            if x not in self.env:
                raise RuntimeErr(f"variable '{x}' has no value")
            return self.env[x]

    def run(self, program: list[TAC]) -> None:
        labels = {i.arg1: n for n, i in enumerate(program) if i.op == "LABEL"}
        pc = steps = 0
        while pc < len(program):
            steps += 1
            if steps > self.max_steps:
                raise RuntimeErr("step limit exceeded (infinite loop?)")
            i = program[pc]; pc += 1
            if i.op in ARITH:
                self.env[i.result] = wrap32(ARITH[i.op](self.val(i.arg1), self.val(i.arg2)))
            elif i.op == "NEG":
                self.env[i.result] = wrap32(-self.val(i.arg1))
            elif i.op == "NOT":
                self.env[i.result] = int(not self.val(i.arg1))
            elif i.op == "ASSIGN":
                self.env[i.result] = self.val(i.arg1)
            elif i.op == "JMP":
                pc = labels[i.arg1]
            elif i.op == "JMPF":
                if not self.val(i.arg1):
                    pc = labels[i.arg2]
            elif i.op == "PRINT":
                print(self.val(i.arg1), file=self.out)
            elif i.op == "LABEL":
                pass
            else:
                raise RuntimeErr(f"unknown instruction {i.op}")
