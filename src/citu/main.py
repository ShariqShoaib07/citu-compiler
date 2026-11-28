"""CLI: python -m citu.main <file.citu> [--opt] [--run]   (PYTHONPATH=src)
Writes out/<name>.tok, .ast.json, .sym, .tac (and .opt.tac with --opt).
--run executes the TAC (the optimised one if --opt is given)."""
import json, os, sys
from .lexer import tokenize, write_tokens, CituError
from .parser import Parser
from .semantic import SemanticAnalyzer, write_symbols
from .codegen import TACGenerator
from .optimizer import optimize
from .interpreter import TACInterpreter, RuntimeErr


def write_tac(code, path):
    with open(path, "w") as f:
        for i in code:
            f.write(f"{i.op}, {i.arg1}, {i.arg2}, {i.result}\n")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    run, opt = "--run" in args, "--opt" in args
    files = [a for a in args if not a.startswith("--")]
    if not files:
        print("usage: python -m citu.main <file.citu> [--opt] [--run]"); return 2
    path = files[0]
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
    if errors:
        for e in errors:
            print(e)
        print(f"{len(errors)} semantic error(s)")
        return 1
    code = TACGenerator().generate(ast)
    write_tac(code, f"out/{base}.tac")
    print(f"OK: {len(code)} TAC instructions -> out/{base}.tac")
    if opt:
        code = optimize(code)
        write_tac(code, f"out/{base}.opt.tac")
        print(f"OK: optimised to {len(code)} instructions -> out/{base}.opt.tac")
    if run:
        try:
            TACInterpreter().run(code)
        except RuntimeErr as e:
            print(f"Runtime error: {e}"); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
