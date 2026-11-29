# Citu Compiler

Citu is a small, statically typed, C-like teaching language. This repository
contains the initial scaffolding for a compiler pipeline; compiler stages are
placeholders and are not implemented yet.

## Language

Citu is a small C-like language with Roman-Urdu keywords:

| Construct | Syntax |
| --- | --- |
| Declaration | `int32 x;` or `int32 x medalo 5;` |
| Assignment | `x medalo a + 5 * b;` |
| Comparison | `x > 10;` |
| If / else | `agar (x > 10) shuro ... khatam magar shuro ... khatam` |
| While | `jabtak (x > 10) shuro ... khatam` |
| Print | `likho(x);` |

## Pipeline

```text
Source (.citu) -> Lexer -> Parser -> Semantic Analyzer -> Code Gen 1 (TAC) -> Optimizer 1 (local) -> Optimizer 2 (global) -> Exe Gen -> Linker -> VM (run the .cexe)
```

All phases are implemented: lexer/parser (2), semantic analyzer (3),
Code Gen 1 = direct 1-to-1 TAC (`codegen.py`), Code Gen 2 = slightly optimised
TAC (`optimizer.py`), Optimizer 1 = local and Optimizer 2 = global (phase 5),
a TAC interpreter (`interpreter.py`), and phase 6: Exe Gen (`exegen.py`),
Linker (`linker.py`) and a loader/VM (`vm.py`). See `doc/design.md`.

## Usage

```powershell
$env:PYTHONPATH = "src"
python -m citu.main examples\good.citu
```

Add `--run` to execute the program. Optimisers: `--opt` (Code Gen 2),
`--opt1` (Optimizer 1: local - folding, propagation, CSE) and `--opt2`
(Optimizer 2: global - CFG constant propagation, jump threading, liveness-based
dead-store elimination). `--opt1 --opt2` runs 1 then 2.

```powershell
python -m citu.main examples\factorial_loop.citu --opt --run
```

`--exe` runs Exe Gen + Linker (`out/<name>.obj`, `out/runtime.obj`,
`out/<name>.cexe`); `--run-exe` also runs the executable. An executable can be run
later with `python -m citu.vm out\\good.cexe`.

Error messages are in **Roman Urdu** by default and show the offending source
line with a `^` under the position; `--lang en` switches to English.

Output goes to `out/`: `<name>.tok`, `.ast.json`, `.sym`, `.tac`, `.opt.tac`, `.opt1.tac`, `.opt2.tac`.

```powershell
python -m pip install -r requirements.txt
python -m pytest
```

## Project layout

```text
.
|-- doc/
|   `-- design.md
|-- examples/
|   |-- hello.citu
|   |-- factorial_loop.citu
|   |-- good.citu
|   `-- bad.citu
|-- src/
|   `-- citu/
|       |-- __init__.py
|       |-- lexer.py
|       |-- ast_nodes.py
|       |-- parser.py
|       |-- semantic.py
|       |-- tac.py
|       |-- codegen.py
|       |-- optimizer.py      (Code Gen 2)
|       |-- optimizer1.py     (local)
|       |-- optimizer2.py     (global)
|       |-- messages.py      (Roman Urdu / English error messages)
|       |-- interpreter.py
|       |-- objfile.py       (object-file format)
|       |-- exegen.py        (Exe Gen)
|       |-- runtime.py       (start-up code + print routine)
|       |-- linker.py        (Linker)
|       |-- vm.py            (loader / virtual machine)
|       `-- main.py
|-- tests/
`-- out/
```

## Implementation status

- [x] Lexer
- [x] Parser
- [x] Semantic analyzer
- [x] TAC generator
- [x] TAC interpreter
- [x] Optimizers (Code Gen 2, Optimizer 1, Optimizer 2)
- [x] Exe Gen + Linker + VM

Authored by Shariq (BSCS23180), ITU.
