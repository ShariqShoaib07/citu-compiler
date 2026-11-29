"""Phase 6b - Linker: combine object files into one executable (<name>.cexe).

Steps
  1. lay the modules' code out one after another (each instruction = 1 address)
  2. give every module's variables a slot in one shared data area
  3. build the global symbol table from all EXPORTs (duplicate = error)
  4. resolve every label/variable name to a number; a name that is neither local
     nor exported is an 'undefined reference' error
  5. write the executable: header, entry address, data size, numbered code

Executable format:
    CITUEXE 1
    ENTRY <address of _start>
    DATA <number of variable slots>
    CODE
    <addr> OP [operand]   ; optional comment
"""
from .objfile import ObjectFile, WITH_OPERAND


class LinkError(Exception):
    pass


class Executable:
    def __init__(self, code, entry, ndata, symbols, data_names):
        self.code, self.entry, self.ndata = code, entry, ndata
        self.symbols, self.data_names = symbols, data_names


def link(objects: list[ObjectFile], entry: str = "_start") -> Executable:
    # 1. code layout and local label addresses
    base, addr = {}, 0
    local = {}                                     # (module, label) -> address
    for o in objects:
        base[o.module] = addr
        for item in o.text:
            if item[0] == "label":
                local[(o.module, item[1])] = addr
            else:
                addr += 1
    # 2. data layout
    slot, data_names = {}, []
    for o in objects:
        for v in o.data:
            slot[(o.module, v)] = len(data_names)
            data_names.append(f"{o.module}.{v}")
    # 3. global symbols
    glob = {}
    for o in objects:
        for s in o.exports:
            if (o.module, s) not in local:
                raise LinkError(f"module '{o.module}' exports '{s}' but does not define it")
            if s in glob:
                raise LinkError(f"duplicate symbol '{s}' (defined in more than one module)")
            glob[s] = local[(o.module, s)]
    if entry not in glob:
        raise LinkError(f"entry point '{entry}' is not defined")
    # 4. resolve and emit
    code = []
    for o in objects:
        for item in o.text:
            if item[0] == "label":
                continue
            _, op, operand = item
            if op in ("LOAD", "STORE"):
                if (o.module, operand) not in slot:
                    raise LinkError(f"undefined variable '{operand}' in module '{o.module}'")
                code.append((op, slot[(o.module, operand)], operand))
            elif op in ("JMP", "JZ", "CALL"):
                if (o.module, operand) in local:
                    code.append((op, local[(o.module, operand)], operand))
                elif operand in glob:
                    code.append((op, glob[operand], operand))
                else:
                    raise LinkError(
                        f"undefined reference to '{operand}' in module '{o.module}'")
            elif op == "PUSH":
                code.append((op, int(operand), None))
            else:
                code.append((op, operand, None))
    return Executable(code, glob[entry], len(data_names), glob, data_names)


def dump_executable(exe: Executable) -> str:
    lines = ["CITUEXE 1", f"ENTRY {exe.entry}", f"DATA {exe.ndata}", "CODE"]
    for n, (op, operand, note) in enumerate(exe.code):
        text = f"{n:04d} {op}" + (f" {operand}" if operand is not None else "")
        if note is not None:
            text += f"    ; {note}"
        lines.append(text)
    return "\n".join(lines) + "\n"
