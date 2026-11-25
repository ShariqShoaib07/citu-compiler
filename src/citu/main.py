"""CLI: python -m citu.main <file.citu>   (run from the src folder)
Writes out/<name>.tok, out/<name>.ast.json, out/<name>.sym"""
import json, os, sys
from .lexer import tokenize, write_tokens, CituError
from .parser import Parser
from .semantic import SemanticAnalyzer, write_symbols


def main():
    if len(sys.argv) < 2:
        print("usage: python -m citu.main <file.citu>"); return 2
    path = sys.argv[1]
    base = os.path.splitext(os.path.basename(path))[0]
    os.makedirs("out", exist_ok=True)
    src = open(path, encoding="utf-8").read()
    try:
        toks = tokenize(src)
        write_tokens(toks, f"out/{base}.tok")
        ast = Parser(toks).parse()
    except CituError as e:
        print(e); return 1
    sem = SemanticAnalyzer()
    errors = sem.analyze(ast)
    json.dump(ast.to_dict(), open(f"out/{base}.ast.json", "w"), indent=2)
    write_symbols(sem.table, f"out/{base}.sym")
    for e in errors:
        print(e)
    print("OK: no errors" if not errors else f"{len(errors)} semantic error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
