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
Source (.citu) -> Lexer -> Parser -> Semantic Analyzer -> (Phase 4: Code Gen)
```

Phases 2 (lexer + parser) and 3 (semantic analyzer) are implemented.
Code generation (`codegen.py`, `tac.py`, `interpreter.py`) is still a scaffold.

## Usage

```powershell
$env:PYTHONPATH = "src"
python -m citu.main examples\good.citu
```

Output goes to `out/`: `<name>.tok`, `<name>.ast.json`, `<name>.sym`.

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
|       |-- interpreter.py
|       `-- main.py
|-- tests/
`-- out/
```

## Implementation status

- [ ] Lexer
- [ ] Parser
- [ ] Semantic analyzer
- [ ] TAC generator
- [ ] TAC interpreter

Authored by Shariq (BSCS23180), ITU.
