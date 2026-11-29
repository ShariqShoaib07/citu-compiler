"""CLI: python -m citu.main <file.citu> [--opt] [--opt1] [--opt2] [--run] [--exe] [--run-exe]   (PYTHONPATH=src)
Writes out/<name>.tok, .ast.json, .sym, .tac (and .opt.tac with --opt).
--opt1 = local optimiser, --opt2 = global optimiser (both can be combined:
opt1 runs first, then opt2). --run executes the final TAC.
--exe = Exe Gen + Linker: out/<name>.obj, out/runtime.obj, out/<name>.cexe;
--run-exe = --exe and then run the executable on the virtual machine.
--lang ur|en = language of error messages (default ur = Roman Urdu)."""
import json, os, sys
from .lexer import tokenize, write_tokens, CituError
from .parser import Parser
from .semantic import SemanticAnalyzer, write_symbols
from .codegen import TACGenerator
from .optimizer import optimize
from .optimizer1 import optimize1
from .optimizer2 import optimize2
from .interpreter import TACInterpreter, RuntimeErr
from .objfile import dump_object
from .exegen import generate_object
from .runtime import runtime_object
from .linker import link, dump_executable, LinkError
from .messages import set_lang, msg, snippet
from .vm import load_executable, run_executable


def write_tac(code, path):
    with open(path, "w") as f:
        for i in code:
            f.write(f"{i.op}, {i.arg1}, {i.arg2}, {i.result}\n")


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    lang = "ur"                                  # Roman Urdu is the default
    for a in list(args):
        if a.startswith("--lang="):
            lang = a.split("=", 1)[1]; args.remove(a)
    if "--lang" in args:
        k = args.index("--lang")
        lang = args[k + 1] if k + 1 < len(args) else ""
        del args[k:k + 2]
    try:
        set_lang(lang)
    except ValueError:
        print("--lang must be 'ur' (Roman Urdu) or 'en' (English)"); return 2
    run, opt = "--run" in args, "--opt" in args
    opt1, opt2 = "--opt1" in args, "--opt2" in args
    run_exe = "--run-exe" in args
    exe = "--exe" in args or run_exe
    files = [a for a in args if not a.startswith("--")]
    if not files:
        print("usage: python -m citu.main <file.citu> [--opt] [--opt1] [--opt2] [--run] [--exe] [--run-exe] [--lang ur|en]"); return 2
    path = files[0]
    base = os.path.splitext(os.path.basename(path))[0]
    os.makedirs("out", exist_ok=True)
    src = open(path, encoding="utf-8").read()
    try:
        toks = tokenize(src)
        write_tokens(toks, f"out/{base}.tok")
        ast = Parser(toks).parse()
    except CituError as e:
        print(e)
        if snippet(src, e.line, e.col):
            print(snippet(src, e.line, e.col))
        return 1
    sem = SemanticAnalyzer()
    errors = sem.analyze(ast)
    json.dump(ast.to_dict(), open(f"out/{base}.ast.json", "w"), indent=2)
    write_symbols(sem.table, f"out/{base}.sym")
    if errors:
        for e in errors:
            print(e)
            if snippet(src, e.line, e.col):
                print(snippet(src, e.line, e.col))
        print(msg("n_sem_errors", n=len(errors)))
        return 1
    code = TACGenerator().generate(ast)
    write_tac(code, f"out/{base}.tac")
    print(f"OK: {len(code)} TAC instructions -> out/{base}.tac")
    if opt:
        code = optimize(code)
        write_tac(code, f"out/{base}.opt.tac")
        print(f"OK: optimised to {len(code)} instructions -> out/{base}.opt.tac")
    if opt1:
        code = optimize1(code)
        write_tac(code, f"out/{base}.opt1.tac")
        print(f"OK: optimizer 1 (local) -> {len(code)} instructions -> out/{base}.opt1.tac")
    if opt2:
        code = optimize2(code)
        write_tac(code, f"out/{base}.opt2.tac")
        print(f"OK: optimizer 2 (global) -> {len(code)} instructions -> out/{base}.opt2.tac")
    if exe:
        obj, rt = generate_object(code, base), runtime_object()
        open(f"out/{base}.obj", "w").write(dump_object(obj))
        open("out/runtime.obj", "w").write(dump_object(rt))
        try:
            image = link([rt, obj])
        except LinkError as e:
            print(f"Link error: {e}"); return 1
        open(f"out/{base}.cexe", "w").write(dump_executable(image))
        print(f"OK: exe gen + link -> out/{base}.obj, out/{base}.cexe ({len(image.code)} instructions)")
    if run:
        try:
            TACInterpreter().run(code)
        except RuntimeErr as e:
            print(msg("runtime_error", text=e)); return 1
    if run_exe:
        try:
            run_executable(*load_executable(open(f"out/{base}.cexe").read()))
        except RuntimeErr as e:
            print(msg("runtime_error", text=e)); return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
