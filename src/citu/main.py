"""CLI (phase 2): python -m citu.main <file.citu>   (run with PYTHONPATH=src)
Writes out/<name>.tok and out/<name>.ast.json"""
import json, os, sys
from .lexer import tokenize, write_tokens, CituError
from .parser import Parser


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
    json.dump(ast.to_dict(), open(f"out/{base}.ast.json", "w"), indent=2)
    print("OK: lexing and parsing succeeded")
    return 0


if __name__ == "__main__":
    sys.exit(main())
