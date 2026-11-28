import io
from citu.lexer import tokenize
from citu.parser import Parser
from citu.semantic import SemanticAnalyzer
from citu.codegen import TACGenerator
from citu.optimizer import optimize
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
    "likho(2 * 3 + 4); likho(-(2 + 3)); likho(!1);",
]


def test_output_unchanged():
    for p in PROGRAMS:
        c = compile_(p)
        assert output(optimize(c)) == output(c), p


def test_never_longer():
    for p in PROGRAMS:
        c = compile_(p)
        assert len(optimize(c)) <= len(c)


def test_constant_folding():
    code = optimize(compile_("likho(2 * 3 + 4);"))
    assert [(i.op, i.arg1) for i in code] == [("PRINT", "10")]


def test_copy_fusion():
    code = optimize(compile_("int32 a medalo 1; int32 b medalo 2; int32 s; s medalo a + b * 2;"))
    assert not any(i.result.startswith("t") for i in code)


def test_constant_branch_removed():
    code = optimize(compile_("agar (1 > 0) shuro likho(1); khatam magar shuro likho(2); khatam"))
    assert [i.op for i in code] == ["PRINT"]


def test_loop_variable_not_wrongly_propagated():
    code = optimize(compile_("int32 n medalo 3; jabtak (n > 0) shuro likho(n); n medalo n - 1; khatam"))
    assert output(code).split() == ["3", "2", "1"]


def test_strength_reduction():
    code = optimize(compile_("int32 a medalo 5; int32 b; b medalo a * 2; likho(b);"))
    assert output(code).split() == ["10"]
