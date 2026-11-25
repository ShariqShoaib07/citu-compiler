"""AST node used by parser and semantic analyzer."""
from dataclasses import dataclass, field


@dataclass
class Node:
    kind: str            # Program Block VarDecl Assign If While Print ExprStmt
                         # BinaryOp UnaryOp Number Identifier
    value: str = ""
    children: list = field(default_factory=list)
    line: int = 0
    col: int = 0
    dtype: str = ""      # filled by semantic analyzer

    def to_dict(self):
        d = {"kind": self.kind, "value": self.value, "type": self.dtype, "line": self.line}
        d["children"] = [c.to_dict() for c in self.children]
        return d


ASTNode = Node  # alias so the phase-4 scaffold (codegen.py) keeps importing
