"""Phase 3 - Symbol table + semantic analyzer. Input: AST. Output: annotated AST,
symbol table dump (out/<name>.sym), list of error strings."""
from .lexer import TYPES
from .messages import msg, format_error

NUMERIC = set(TYPES)


class Symbol:
    def __init__(self, name, dtype, scope, line):
        self.name, self.dtype, self.scope, self.line = name, dtype, scope, line


class SymbolTable:
    def __init__(self):
        self.stack, self.all, self.level = [{}], [], 0

    def enter(self):
        self.stack.append({}); self.level += 1

    def exit(self):
        self.stack.pop(); self.level -= 1

    def declare(self, name, dtype, line):
        if name in self.stack[-1]:
            return False
        s = Symbol(name, dtype, self.level, line)
        self.stack[-1][name] = s
        self.all.append(s)
        return True

    def lookup(self, name):
        for scope in reversed(self.stack):
            if name in scope:
                return scope[name]
        return None


class ErrorText(str):
    """An error message (a plain string) that also remembers line and column."""
    def __new__(cls, text, line, col):
        self = super().__new__(cls, text)
        self.line, self.col = line, col
        return self


class SemanticAnalyzer:
    def __init__(self):
        self.table, self.errors = SymbolTable(), []

    def err(self, node, text):
        self.errors.append(ErrorText(format_error("Semantic", node.line, node.col, text),
                                     node.line, node.col))

    def analyze(self, root):
        for st in root.children:
            self.stmt(st)
        return self.errors

    def stmt(self, n):
        k = n.kind
        if k == "VarDecl":
            if n.children:
                t = self.expr(n.children[0])
                if t and t not in NUMERIC:
                    self.err(n, msg("sem_init", t1=n.dtype, name=n.value, t2=t))
            if not self.table.declare(n.value, n.dtype, n.line):
                self.err(n, msg("sem_redecl", name=n.value))
        elif k == "Assign":
            sym = self.table.lookup(n.value)
            t = self.expr(n.children[0])
            if sym is None:
                self.err(n, msg("sem_undecl", name=n.value))
            else:
                n.dtype = sym.dtype
                if t and t not in NUMERIC:
                    self.err(n, msg("sem_assign", t=t, dt=sym.dtype, name=n.value))
        elif k == "Block":
            self.table.enter()
            for c in n.children:
                self.stmt(c)
            self.table.exit()
        elif k in ("If", "While"):
            self.expr(n.children[0])          # numeric or bool both allowed as condition
            for c in n.children[1:]:
                self.stmt(c)
        elif k in ("Print", "ExprStmt"):
            self.expr(n.children[0])

    def expr(self, n):
        k = n.kind
        if k == "Number":
            n.dtype = "int32"
        elif k == "Identifier":
            sym = self.table.lookup(n.value)
            if sym is None:
                self.err(n, msg("sem_undecl", name=n.value))
                n.dtype = ""
            else:
                n.dtype = sym.dtype
        elif k == "UnaryOp":
            t = self.expr(n.children[0])
            if n.value == "-":
                if t and t not in NUMERIC:
                    self.err(n, msg("sem_neg"))
                n.dtype = t
            else:
                n.dtype = "bool"
        elif k == "BinaryOp":
            a, b = self.expr(n.children[0]), self.expr(n.children[1])
            op = n.value
            if op in ("+", "-", "*", "/", "%"):
                for t in (a, b):
                    if t and t not in NUMERIC:
                        self.err(n, msg("sem_op", op=op, t=t))
                if op in ("/", "%") and n.children[1].kind == "Number" and int(n.children[1].value) == 0:
                    self.err(n, msg("sem_div0"))
                n.dtype = a or b
            else:                                     # comparison / logical
                n.dtype = "bool"
        return n.dtype


def write_symbols(table, path):
    with open(path, "w") as f:
        f.write("SCOPE,NAME,TYPE,LINE\n")
        for s in table.all:
            f.write(f"{s.scope},{s.name},{s.dtype},{s.line}\n")
