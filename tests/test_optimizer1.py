import io
from citu.lexer import tokenize
from citu.parser import Parser
from citu.semantic import SemanticAnalyzer
from citu.codegen import TACGenerator
from citu.optimizer1 import optimize1
from citu.interpreter import TACInterpreter


def compile_(src):
    ast = Parser(tokenize(src)).parse()
    assert SemanticAnalyzer().analyze(ast) == []
    return TACGenerator().generate(ast)


def output(code):
    out = io.StringIO(); TACInterpreter(out).run(code); return out.getvalue()


PROGRAMS = [
    "int32 a medalo 10; int32 b medalo 3; likho(a + b * 2);",
    "int32 n medalo 5; int32 r medalo 1; jabtak (n > 1) shuro r medalo r * n; n medalo n - 1; khatam likho(r);",
    "int32 x medalo 4; agar (x > 10) shuro likho(1); khatam magar shuro likho(2); khatam",
    "int32 x medalo 1; agar (x > 0) shuro int32 x medalo 7; likho(x); khatam likho(x);",
    "int32 x medalo 20; jabtak (x > 10) shuro x medalo x - 5; likho(x); khatam",
    "int32 a medalo 6; int32 b medalo 7; likho(a * b + a * b); likho(b * a);",
    "int32 i medalo 0; int32 k medalo 5; jabtak (i < 3) shuro likho(i * k); i medalo i + 1; khatam",
    "int32 c medalo 1; int32 y; agar (c > 0) shuro y medalo 5; khatam magar shuro y medalo 5; khatam likho(y + 1);",
]


def test_output_unchanged():
    for p in PROGRAMS:
        c = compile_(p)
        assert output(optimize1(c)) == output(c), p


def test_never_longer():
    for p in PROGRAMS:
        c = compile_(p)
        assert len(optimize1(c)) <= len(c)


def test_local_cse():
    code = optimize1(compile_("int32 a medalo 6; int32 b medalo 7; likho(a * b + a * b);"))
    assert sum(1 for i in code if i.op == "MUL") <= 1


def test_cse_commutative():
    src = ("int32 a medalo 1; int32 b medalo 2; "
           "jabtak (a < 5) shuro int32 x medalo a * b; int32 y medalo b * a; "
           "likho(x + y); a medalo a + 1; khatam")
    code = compile_(src)
    opt = optimize1(code)
    assert sum(1 for i in opt if i.op == "MUL") == 1
    assert output(opt) == output(code)


def test_cse_invalidated_when_operand_changes():
    src = "int32 a medalo 2; int32 b medalo 3; int32 x medalo a * b; a medalo 10; int32 y medalo a * b; likho(x); likho(y);"
    assert output(optimize1(compile_(src))).split() == ["6", "30"]
