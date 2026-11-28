"""Phase 4a - Code Gen 1: straightforward 1-to-1 translation of the AST into
three-address code (TAC). No optimisation. See doc/design.md sections 3.4, 4.4.

Each AST construct maps directly to a fixed instruction pattern:
  VarDecl x [medalo e]  -> <e>; ASSIGN e,-,x   (uninitialised -> ASSIGN 0,-,x)
  Assign                -> <e>; ASSIGN e,-,x
  BinaryOp              -> OP a,b,tN            (+ - * / %  < <= > >= == !=  && ||)
  UnaryOp               -> NEG a,-,tN | NOT a,-,tN
  If                    -> JMPF cond,Lelse ... JMP Lend ... LABEL
  While                 -> LABEL Ltop; cond; JMPF cond,Lend; body; JMP Ltop; LABEL Lend
  Print (likho)         -> PRINT e,-,-
Variables declared in an inner block get a unique TAC name (x, x_1, x_2 ...)
so shadowing in nested shuro..khatam blocks stays correct.
"""
from .ast_nodes import Node
from .tac import TAC

BINOPS = {
    "+": "ADD", "-": "SUB", "*": "MUL", "/": "DIV", "%": "MOD",
    "<": "LT", "<=": "LE", ">": "GT", ">=": "GE", "==": "EQ", "!=": "NE",
    "&&": "AND", "||": "OR",
}
NONE = "-"


class TACGenerator:
    def __init__(self):
        self.code: list[TAC] = []
        self.ntemp = 0
        self.nlabel = 0
        self.scopes: list[dict] = [{}]
        self.used_names: dict[str, int] = {}

    # ---- helpers
    def emit(self, op, a=NONE, b=NONE, r=NONE):
        self.code.append(TAC(op, str(a), str(b), str(r)))

    def temp(self):
        t = f"t{self.ntemp}"; self.ntemp += 1; return t

    def label(self):
        l = f"L{self.nlabel}"; self.nlabel += 1; return l

    def declare(self, name):
        n = self.used_names.get(name, 0)
        self.used_names[name] = n + 1
        unique = name if n == 0 else f"{name}_{n}"
        self.scopes[-1][name] = unique
        return unique

    def resolve(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name

    # ---- entry point
    def generate(self, program: Node) -> list[TAC]:
        for st in program.children:
            self.stmt(st)
        return self.code

    # ---- statements
    def stmt(self, n):
        k = n.kind
        if k == "VarDecl":
            value = self.expr(n.children[0]) if n.children else "0"
            self.emit("ASSIGN", value, NONE, self.declare(n.value))
        elif k == "Assign":
            value = self.expr(n.children[0])
            self.emit("ASSIGN", value, NONE, self.resolve(n.value))
        elif k == "ExprStmt":
            self.expr(n.children[0])
        elif k == "Print":
            self.emit("PRINT", self.expr(n.children[0]))
        elif k == "Block":
            self.scopes.append({})
            for c in n.children:
                self.stmt(c)
            self.scopes.pop()
        elif k == "If":
            self.if_stmt(n)
        elif k == "While":
            self.while_stmt(n)

    def if_stmt(self, n):
        cond = self.expr(n.children[0])
        has_else = len(n.children) == 3
        l_else, l_end = self.label(), (self.label() if has_else else None)
        self.emit("JMPF", cond, l_else)
        self.stmt(n.children[1])
        if has_else:
            self.emit("JMP", l_end)
        self.emit("LABEL", l_else)
        if has_else:
            self.stmt(n.children[2])
            self.emit("LABEL", l_end)

    def while_stmt(self, n):
        l_top, l_end = self.label(), self.label()
        self.emit("LABEL", l_top)
        cond = self.expr(n.children[0])
        self.emit("JMPF", cond, l_end)
        self.stmt(n.children[1])
        self.emit("JMP", l_top)
        self.emit("LABEL", l_end)

    # ---- expressions: return the name/constant holding the value
    def expr(self, n):
        k = n.kind
        if k == "Number":
            return n.value
        if k == "Identifier":
            return self.resolve(n.value)
        if k == "UnaryOp":
            a = self.expr(n.children[0])
            t = self.temp()
            self.emit("NEG" if n.value == "-" else "NOT", a, NONE, t)
            return t
        if k == "BinaryOp":
            a = self.expr(n.children[0])
            b = self.expr(n.children[1])
            t = self.temp()
            self.emit(BINOPS[n.value], a, b, t)
            return t
        raise ValueError(f"cannot generate code for {k}")
