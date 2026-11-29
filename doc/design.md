# Citu Compiler: Design Document

**Student:** Shariq (BSCS23180) | **Course:** Compiler Construction | **Repo:** `<https://github.com/ShariqShoaib07/citu-compiler.git>` | **Phase 1 commit:** `<d99f70c4d7e64bf794f49c0941a77899246fceeb>`

*Revision note: this document was updated after the instructor's language change (Roman-Urdu keywords) to describe the language and compiler exactly as implemented in phases 2-5.*

Citu is a small, statically typed, C-like teaching language whose keywords are Roman Urdu. The compiler pipeline is:

**Source (.citu) → Lexer → Parser → Semantic Analyzer → Code Gen 1 (TAC) → Optimizer 1 (local) → Optimizer 2 (global) → Exe Gen → Linker → executable (.cexe) run on the VM**

Each stage writes an intermediate file (Section 4) so stages can be tested independently.

## 1. Example Programs

### Program 1: Variables, arithmetic, output (`examples/hello.citu`)

```
int32 a medalo 10;
int32 b medalo 3;
int32 sum medalo a + b * 2;
likho(sum);
```

Expected output: `16`. Demonstrates declaration with initialiser, `medalo` (assignment), operator precedence and print.

### Program 2: Control flow (`examples/factorial_loop.citu`)

```
int32 n medalo 5;
int32 result medalo 1;
jabtak (n > 1) shuro
    result medalo result * n;
    n medalo n - 1;
khatam
agar (result == 120) shuro
    likho(1);
khatam
magar
shuro
    likho(0);
khatam
```

Expected output: `1`. Demonstrates the while loop, if/else, comparison and assignment.

### Program 3: Everything together (`examples/good.citu`)

Declarations with and without initialiser, assignment, a bare comparison statement (`x > 10;`), if/else, a while loop with a variable declared in the inner block, and a missing `;` before `khatam`. Expected output: `19`, `14`, `9`.

### Program 4: Error detection (`examples/bad.citu`)

Redeclaration, use before declaration and division by constant zero; the semantic analyzer reports 4 errors.

## 2. Citu Language Grammar

### 2.1 Lexical rules (tokens)

| Token type | Pattern / lexeme |
| --- | --- |
| TYPE | `int32` |
| KEYWORD | `agar magar jabtak shuro khatam likho medalo` |
| IDENT | `[A-Za-z_][A-Za-z0-9_]*` (not a TYPE or KEYWORD) |
| NUMBER | `[0-9]+` |
| OP | `+ - * / % < <= > >= == != && \|\| !` |
| PUNCT | `( ) { } ; ,` |
| Whitespace | space, tab, newline (ignored) |
| Comment | `//` to end of line (ignored) |
| EOF | end of input |

Meaning of the keywords: `medalo` = assignment (`=`), `agar` = if, `magar` = else, `jabtak` = while, `shuro` = begin block (`{`), `khatam` = end block (`}`), `likho` = print.

Rules: the lexer uses longest match (`<=` before `<`). Identifiers are checked against the type/keyword sets after matching. A plain `=` is a lexical error ("assignment uses `medalo`"), as is any other unknown character; errors carry line and column.

### 2.2 Syntax rules (EBNF)

```
program     = { statement } EOF ;

statement   = varDecl | assignment | ifStmt | whileStmt
            | printStmt | block | exprStmt ;
varDecl     = TYPE IDENTIFIER [ "medalo" expression ] [ ";" ] ;
assignment  = IDENTIFIER "medalo" expression [ ";" ] ;
exprStmt    = expression [ ";" ] ;
printStmt   = "likho" "(" expression ")" [ ";" ] ;
ifStmt      = "agar" "(" expression ")" block
              [ "magar" ( ifStmt | block | statement ) ] ;
whileStmt   = "jabtak" "(" expression ")" block ;
block       = "shuro" { statement } "khatam" ;

expression  = logicOr ;
logicOr     = logicAnd { "||" logicAnd } ;
logicAnd    = equality { "&&" equality } ;
equality    = comparison { ( "==" | "!=" ) comparison } ;
comparison  = term { ( "<" | "<=" | ">" | ">=" ) term } ;
term        = factor { ( "+" | "-" ) factor } ;
factor      = unary { ( "*" | "/" | "%" ) unary } ;
unary       = ( "!" | "-" ) unary | primary ;
primary     = NUMBER | IDENTIFIER | "(" expression ")" ;
```

The terminating `;` is optional (so `likho(t)` directly before `khatam` is valid). `magar agar (...)` chains as else-if. A stray `khatam` or `magar` and a block that is never closed are reported as syntax errors with the position.

**Precedence (high to low):** unary, `* / %`, `+ -`, comparison, equality, `&&`, `||`. All binary operators are left-associative. Assignment is a statement, not an expression.

**Semantic rules (checked by the semantic analyzer):**
- a variable must be declared before use;
- no redeclaration in the same scope; an inner `shuro ... khatam` block opens a new scope and may shadow an outer name;
- a variable ends its life with its block;
- operands of arithmetic and assignments must be numeric (`int32`);
- division or modulo by a constant zero is an error.

## 3. Data Structures

### 3.1 Token and token list (`lexer.py`)

```
Token { type: TYPE|KEYWORD|IDENT|NUMBER|OP|PUNCT|EOF
        lexeme: string      // exact source text
        line, col: int }
TokenList = list of Token ending with EOF
```

Errors are raised as `CituError(phase, line, col, msg)`.

### 3.2 AST node (`ast_nodes.py`)

```
Node { kind:     Program | Block | VarDecl | Assign | ExprStmt | If | While
                 | Print | BinaryOp | UnaryOp | Number | Identifier
       value:    string        // operator, name or literal text
       children: [Node]        // ordered child nodes
       line, col: int
       dtype:    string        // filled in by the semantic analyzer }
```

Child layout: `VarDecl(name, dtype)` has 0 or 1 child (initialiser); `Assign(name)` has 1; `If` has `[cond, thenBlock]` plus an optional else; `While` has `[cond, body]`; `BinaryOp(op)` has `[left, right]`; `UnaryOp(op)` has 1.

Example: `int32 x medalo 1 + 2;` becomes `VarDecl(x, int32) → BinaryOp(+) → [Number(1), Number(2)]`.

### 3.3 Symbol and symbol table (`semantic.py`)

```
Symbol { name, dtype, scope: int, line: int }
SymbolTable = stack of scopes (hash map name → Symbol) + list of all symbols
```

Operations: `enter()`, `exit()`, `declare(name, dtype, line)` (returns false if the name already exists in the current scope), `lookup(name)` (innermost scope outward).

### 3.4 Three-address code instruction (`tac.py`)

```
TAC { op: string, arg1: string, arg2: string, result: string }   // "-" = unused
```

Temporaries are `t0, t1, ...`; labels `L0, L1, ...`. A variable declared in an inner block gets a unique TAC name (`x`, `x_1`, ...) so shadowing stays correct.

## 4. Intermediate File Formats

### 4.1 Lexer output: `<name>.tok` (one token per line, tab-separated)

```
LINE:COL<TAB>TYPE<TAB>LEXEME
1:1     TYPE      int32
1:7     IDENT     a
1:9     KEYWORD   medalo
1:16    NUMBER    10
1:18    PUNCT     ;
5:1     EOF
```

### 4.2 Parser output: `<name>.ast.json`

Each node: `{"kind", "value", "type", "line", "children": [...]}`. `type` is empty until the semantic phase.

```json
{ "kind": "VarDecl", "value": "a", "type": "int32", "line": 1,
  "children": [ { "kind": "Number", "value": "10", "type": "int32", "line": 1, "children": [] } ] }
```

### 4.3 Semantic analyzer output: `<name>.sym` and annotated `<name>.ast.json`

One symbol per line, comma-separated, in declaration order:

```
SCOPE,NAME,TYPE,LINE
0,a,int32,1
0,b,int32,2
1,t,int32,16
```

The AST is re-emitted with every node's `type` filled in. Errors are printed with their position and source line (Section 7), and the compiler stops before code generation.

### 4.4 Code generator output: `<name>.tac`

Format: `op, arg1, arg2, result`, one instruction per line. Operations: `ADD SUB MUL DIV MOD LT LE GT GE EQ NE AND OR NOT NEG ASSIGN LABEL JMP JMPF PRINT`.

For `int32 s medalo a + b * 2; likho(s);`:

```
MUL, b, 2, t0
ADD, a, t0, t1
ASSIGN, t1, -, s
PRINT, s, -, -
```

For `jabtak (n > 1) shuro n medalo n - 1; khatam`:

```
LABEL, L0, -, -
GT, n, 1, t0
JMPF, t0, L1, -
SUB, n, 1, t1
ASSIGN, t1, -, n
JMP, L0, -, -
LABEL, L1, -, -
```

For `agar (c) shuro A khatam magar shuro B khatam`: `JMPF c, Lelse` / A / `JMP Lend` / `LABEL Lelse` / B / `LABEL Lend` (without `magar`: `JMPF c, Lend` / A / `LABEL Lend`). An uninitialised declaration is `ASSIGN 0, -, x`. `&&` and `||` are evaluated as `AND` / `OR` on 0/1 values (no short-circuit).

### 4.5 Backend: TAC interpreter (`interpreter.py`)

The TAC is executed directly by a small interpreter. Values are 32-bit signed integers (wrap-around); comparisons and logic yield 1 or 0; `/` and `%` truncate toward zero like C. Runtime errors (division by zero, step limit for infinite loops) are reported as `Runtime error: ...`. `PRINT` writes the value and a newline.

## 5. Code Generation and Optimization (phases 4-5)

| Stage | Module | Flag | What it does |
| --- | --- | --- | --- |
| Code Gen 1 | `codegen.py` | (default) | Direct 1-to-1 translation of each AST construct into a fixed TAC pattern. No optimisation. |
| Code Gen 2 | `optimizer.py` | `--opt` | Slightly optimised: constant folding, constant/copy propagation within blocks, algebraic simplification, strength reduction (`x*2 → x+x`), copy fusion, constant-branch removal, unreachable-code/unused-label cleanup, dead-temporary removal. |
| Optimizer 1 | `optimizer1.py` | `--opt1` | **Local** (per basic block): folding, propagation, simplification, and **common-subexpression elimination** (`a*b` computed twice is computed once; `a*b` and `b*a` match). Facts are reset at every label. |
| Optimizer 2 | `optimizer2.py` | `--opt2` | **Global** (whole program, on a control-flow graph): forward data-flow **constant propagation** (a constant is known at a join only if all paths agree), **jump threading**, branch/unreachable cleanup, and backward **liveness analysis** for **dead-store elimination**. Divisions by a non-constant are kept so a runtime division-by-zero is never hidden. |

`--opt1 --opt2` runs Optimizer 1 then Optimizer 2. Every optimizer is tested to leave the program's output unchanged.

Example, `int32 s medalo a + b * 2; likho(s);` with `a = 10`, `b = 3`: Code Gen 1 gives 6 instructions, Optimizer 1 gives 4 (`ASSIGN 10,a / ASSIGN 3,b / ASSIGN 16,s / PRINT 16`), and Optimizer 2 gives the single instruction `PRINT 16`.

## 6. Exe Gen and Linker (phase 6)

**Exe Gen** (`exegen.py`) translates the final TAC into an *object file* (`<name>.obj`) for a stack machine. Each TAC instruction becomes a fixed sequence:

| TAC | Stack-machine code |
| --- | --- |
| `ASSIGN a,-,r` | `PUSH a` (or `LOAD a`), `STORE r` |
| `ADD a,b,r` (any binary op) | push `a`, push `b`, `ADD`, `STORE r` |
| `NEG` / `NOT a,-,r` | push `a`, `NEG`/`NOT`, `STORE r` |
| `LABEL L` | label `L:` |
| `JMP L` | `JMP L` |
| `JMPF c,L` | push `c`, `JZ L` |
| `PRINT a` | push `a`, `CALL __print` |

The program is exported as `main`; `__print` is an *external* symbol. Object file format (`objfile.py`): `CITUOBJ 1`, `MODULE`, `EXPORT`, `EXTERN`, `DATA` (variable names), `TEXT` (labels and instructions).

The **runtime** (`runtime.py`) is a second object: `_start` (`CALL main`, `HALT`) and `__print` (`OUT`, `RET`).

The **Linker** (`linker.py`) combines the runtime and program objects: it lays out the code (one instruction per address), assigns all variables slots in one data area, builds the global symbol table from the `EXPORT`s (duplicate symbol = error), replaces every label/variable name by a number (a name that is neither local nor exported is an *undefined reference* error) and writes the executable `<name>.cexe`:

```
CITUEXE 1
ENTRY 0
DATA 3
CODE
0000 CALL 4    ; main
0001 HALT
0002 OUT
0003 RET
0004 PUSH 19
0005 STORE 0    ; x
...
```

The **loader/VM** (`vm.py`, `python -m citu.vm file.cexe`) runs it with a code array, a data area, an operand stack and a call stack. Arithmetic matches the TAC interpreter (32-bit wrap-around, truncating `/` and `%`); errors such as division by zero or an infinite loop are reported as `Runtime error`. The output of the executable is tested to be identical to the TAC interpreter's.

Instruction set: `PUSH LOAD STORE ADD SUB MUL DIV MOD LT LE GT GE EQ NE AND OR NEG NOT JMP JZ CALL RET OUT HALT`.

## 7. Error messages (Roman Urdu)

All messages reported by the lexer, parser and semantic analyzer (and the two runtime errors) live in one table, `messages.py`, with a Roman Urdu and an English text each. The default is Roman Urdu; `--lang en` selects English. Every error shows the phase, the position and the offending source line with a `^` under the column:

```
Semantic ki ghalti (line 3, column 1): variable 'y' declare karne se pehle istemal hua (pehle declare karo)
    3 | y medalo 5;
      | ^
```

Other examples: `'khatam' mila lekin iske liye koi 'shuro' nahi hai`, `line 2 par khole gaye 'shuro' ko band karne ke liye 'khatam' chahiye`, `sifar (0) se taqseem nahi ho sakti`, `ghalat harf '@'`, `'=' ghalat hai, assignment ke liye 'medalo' likho`.

## 8. Usage

```
set PYTHONPATH=src            (PowerShell: $env:PYTHONPATH = "src")
python -m citu.main examples/good.citu [--opt] [--opt1] [--opt2] [--run] [--exe] [--run-exe] [--lang ur|en]
python -m pytest
```

Outputs are written to `out/`: `.tok`, `.ast.json`, `.sym`, `.tac`, and `.opt.tac` / `.opt1.tac` / `.opt2.tac` for the optimisers, and `.obj`, `runtime.obj`, `.cexe` for phase 6.

## 9. Git Repository

- **Student ID:** BSCS23180
- **Repository URL:** `https://github.com/ShariqShoaib07/citu-compiler`
- **Instructor/TA access:** umarsuleman@gmail.com and mscs24052@itu.edu.pk added as collaborators

**Repository layout:**

```
/doc        design document (this file)
/examples   hello.citu, factorial_loop.citu, good.citu, bad.citu
/src/citu   lexer, parser, ast_nodes, semantic, tac, codegen,
            optimizer, optimizer1, optimizer2, interpreter, messages,
            objfile, exegen, runtime, linker, vm, main
/tests      one test file per stage
README.md
```
