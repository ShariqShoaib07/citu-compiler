"""Phase 2b - Recursive-descent parser. Input: list[Token]. Output: AST (Node)."""
from .lexer import CituError
from .ast_nodes import Node


class Parser:
    def __init__(self, tokens):
        self.toks, self.pos = tokens, 0

    # ---- helpers
    def peek(self, k=0):
        return self.toks[min(self.pos + k, len(self.toks) - 1)]

    def advance(self):
        t = self.peek(); self.pos += 1; return t

    def is_(self, lexeme, k=0):
        t = self.peek(k)
        return t.lexeme == lexeme and t.type != "EOF"

    def error(self, msg, tok=None):
        t = tok or self.peek()
        raise CituError("Syntax", t.line, t.col, msg)

    def expect(self, lexeme, what=None):
        if not self.is_(lexeme):
            t = self.peek()
            found = "end of file" if t.type == "EOF" else repr(t.lexeme)
            self.error(f"expected {what or repr(lexeme)}, found {found}")
        return self.advance()

    def end_stmt(self):          # ';' is optional so both styles work
        if self.is_(";"):
            self.advance()

    # ---- grammar
    def parse(self):
        prog = Node("Program", line=1)
        while self.peek().type != "EOF":
            prog.children.append(self.statement())
        return prog

    def statement(self):
        t = self.peek()
        if t.type == "TYPE":
            return self.declaration()
        if self.is_("agar"):
            return self.if_stmt()
        if self.is_("jabtak"):
            return self.while_stmt()
        if self.is_("likho"):
            return self.print_stmt()
        if self.is_("shuro"):
            return self.block()
        if self.is_("khatam"):
            self.error("'khatam' without matching 'shuro'")
        if self.is_("magar"):
            self.error("'magar' without matching 'agar'")
        if t.type == "IDENT" and self.is_("medalo", 1):
            return self.assignment()
        return self.expr_stmt()

    def declaration(self):             # int32 x;   |   int32 x medalo 5;
        ty = self.advance()
        name = self.peek()
        if name.type != "IDENT":
            self.error("expected variable name after type")
        self.advance()
        node = Node("VarDecl", name.lexeme, line=name.line, col=name.col, dtype=ty.lexeme)
        if self.is_("medalo"):
            self.advance()
            node.children.append(self.expression())
        self.end_stmt()
        return node

    def assignment(self):              # x medalo expr;
        name = self.advance(); self.advance()
        node = Node("Assign", name.lexeme, [self.expression()], name.line, name.col)
        self.end_stmt()
        return node

    def expr_stmt(self):               # x > 10;
        e = self.expression()
        self.end_stmt()
        return Node("ExprStmt", "", [e], e.line, e.col)

    def condition(self):
        self.expect("(")
        e = self.expression()
        self.expect(")")
        return e

    def block(self):                   # shuro ... khatam
        start = self.expect("shuro")
        node = Node("Block", line=start.line, col=start.col)
        while not self.is_("khatam"):
            if self.peek().type == "EOF":
                self.error("missing 'khatam' to close block opened at line %d" % start.line)
            node.children.append(self.statement())
        self.advance()
        return node

    def body(self):                    # block, or single statement
        return self.block() if self.is_("shuro") else self.statement()

    def if_stmt(self):                 # agar (c) shuro..khatam [magar ...]
        t = self.advance()
        node = Node("If", line=t.line, col=t.col)
        node.children.append(self.condition())
        node.children.append(self.block())
        if self.is_("magar"):
            self.advance()
            node.children.append(self.if_stmt() if self.is_("agar") else self.body())
        return node

    def while_stmt(self):
        t = self.advance()
        node = Node("While", line=t.line, col=t.col)
        node.children.append(self.condition())
        node.children.append(self.block())
        return node

    def print_stmt(self):              # likho(x)
        t = self.advance()
        self.expect("(")
        e = self.expression()
        self.expect(")")
        self.end_stmt()
        return Node("Print", "", [e], t.line, t.col)

    # ---- expressions (lowest to highest precedence)
    def binary(self, sub, ops):
        left = sub()
        while self.peek().type == "OP" and self.peek().lexeme in ops:
            op = self.advance()
            left = Node("BinaryOp", op.lexeme, [left, sub()], op.line, op.col)
        return left

    def expression(self): return self.binary(self.logic_and, {"||"})
    def logic_and(self):  return self.binary(self.equality, {"&&"})
    def equality(self):   return self.binary(self.comparison, {"==", "!="})
    def comparison(self): return self.binary(self.term, {"<", "<=", ">", ">="})
    def term(self):       return self.binary(self.factor, {"+", "-"})
    def factor(self):     return self.binary(self.unary, {"*", "/", "%"})

    def unary(self):
        t = self.peek()
        if t.type == "OP" and t.lexeme in ("-", "!"):
            self.advance()
            return Node("UnaryOp", t.lexeme, [self.unary()], t.line, t.col)
        return self.primary()

    def primary(self):
        t = self.peek()
        if t.type == "NUMBER":
            self.advance(); return Node("Number", t.lexeme, line=t.line, col=t.col)
        if t.type == "IDENT":
            self.advance(); return Node("Identifier", t.lexeme, line=t.line, col=t.col)
        if self.is_("("):
            self.advance(); e = self.expression(); self.expect(")"); return e
        found = "end of file" if t.type == "EOF" else repr(t.lexeme)
        self.error(f"unexpected {found} in expression")
