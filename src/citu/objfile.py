"""Object-file model shared by the executable generator and the linker.

Text format of an object file (<name>.obj):

    CITUOBJ 1
    MODULE hello
    EXPORT main            (symbols other modules may use)
    EXTERN __print         (symbols defined in another module)
    DATA a b t0            (variable slots owned by this module)
    TEXT
    main:                  (a label)
      PUSH 10              (an instruction: OP [operand])
      STORE a
      ...

Instruction set (stack machine): PUSH n, LOAD v, STORE v, ADD SUB MUL DIV MOD
LT LE GT GE EQ NE AND OR, NEG, NOT, JMP L, JZ L, CALL L, RET, OUT, HALT.
Operands of LOAD/STORE are variable names; operands of JMP/JZ/CALL are labels.
The linker replaces all names by numeric addresses.
"""
from dataclasses import dataclass, field

MAGIC = "CITUOBJ 1"
WITH_OPERAND = {"PUSH", "LOAD", "STORE", "JMP", "JZ", "CALL"}
NO_OPERAND = {"ADD", "SUB", "MUL", "DIV", "MOD", "LT", "LE", "GT", "GE", "EQ", "NE",
              "AND", "OR", "NEG", "NOT", "RET", "OUT", "HALT"}


@dataclass
class ObjectFile:
    module: str
    exports: list = field(default_factory=list)
    externs: list = field(default_factory=list)
    data: list = field(default_factory=list)
    text: list = field(default_factory=list)   # ("label", name) | ("op", OP, operand|None)


class ObjectFormatError(Exception):
    pass


def dump_object(obj: ObjectFile) -> str:
    lines = [MAGIC, f"MODULE {obj.module}"]
    lines += [f"EXPORT {s}" for s in obj.exports]
    lines += [f"EXTERN {s}" for s in obj.externs]
    lines.append("DATA " + " ".join(obj.data))
    lines.append("TEXT")
    for item in obj.text:
        if item[0] == "label":
            lines.append(f"{item[1]}:")
        else:
            lines.append(f"  {item[1]}" + (f" {item[2]}" if item[2] is not None else ""))
    return "\n".join(lines) + "\n"


def load_object(text: str) -> ObjectFile:
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    if not lines or lines[0] != MAGIC:
        raise ObjectFormatError("not a Citu object file (bad header)")
    obj, in_text = ObjectFile(""), False
    for l in lines[1:]:
        if in_text:
            if l.endswith(":"):
                obj.text.append(("label", l[:-1]))
            else:
                parts = l.split()
                op = parts[0]
                if op in WITH_OPERAND and len(parts) == 2:
                    obj.text.append(("op", op, parts[1]))
                elif op in NO_OPERAND and len(parts) == 1:
                    obj.text.append(("op", op, None))
                else:
                    raise ObjectFormatError(f"bad instruction: {l.strip()!r}")
        elif l == "TEXT":
            in_text = True
        else:
            key, _, rest = l.partition(" ")
            if key == "MODULE": obj.module = rest
            elif key == "EXPORT": obj.exports.append(rest)
            elif key == "EXTERN": obj.externs.append(rest)
            elif key == "DATA": obj.data = rest.split()
            else:
                raise ObjectFormatError(f"unknown directive {key!r}")
    return obj
