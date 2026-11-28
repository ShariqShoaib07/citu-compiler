import io
from citu.lexer import tokenize
from citu.parser import Parser
from citu.semantic import SemanticAnalyzer
from citu.codegen import TACGenerator
from citu.interpreter import TACInterpreter


def gen(src):
    ast = Parser(tokenize(src)).parse()
    assert SemanticAnalyzer().analyze(ast) == []
    return TACGenerator().generate(ast)


def run(src):
    out = io.StringIO()
    TACInterpreter(out).run(gen(src))
    return out.getvalue().split()


def ops(src):
    return [i.op for i in gen(src)]


def test_arithmetic_one_to_one():
    assert ops("int32 a medalo 1; int32 s medalo a + 5 * 2;") == \
        ["ASSIGN", "MUL", "ADD", "ASSIGN"]


def test_precedence_runs():
    assert run("int32 a medalo 10; int32 b medalo 3; likho(a + b * 2);") == ["16"]


def test_if_else():
    src = "int32 x medalo %d; agar (x > 10) shuro likho(1); khatam magar shuro likho(2); khatam"
    assert run(src % 20) == ["1"] and run(src % 5) == ["2"]


def test_while_loop():
    assert run("int32 n medalo 3; jabtak (n > 0) shuro likho(n); n medalo n - 1; khatam") == ["3", "2", "1"]


def test_factorial():
    src = """int32 n medalo 5; int32 r medalo 1;
    jabtak (n > 1) shuro r medalo r * n; n medalo n - 1; khatam likho(r);"""
    assert run(src) == ["120"]


def test_shadowing_blocks():
    src = "int32 x medalo 1; agar (x > 0) shuro int32 x medalo 7; likho(x); khatam likho(x);"
    assert run(src) == ["7", "1"]


def test_unary_and_logic():
    assert run("likho(-3 + 5); likho(!0); likho(1 && 0); likho(1 || 0);") == ["2", "1", "0", "1"]


def test_div_mod_truncate_toward_zero():
    assert run("likho(7 / 2); likho(7 % 2); likho(-7 / 2);") == ["3", "1", "-3"]


def test_while_format_matches_design():
    code = gen("int32 n medalo 3; jabtak (n > 1) shuro n medalo n - 1; khatam")
    assert [i.op for i in code][1:] == ["LABEL", "GT", "JMPF", "SUB", "ASSIGN", "JMP", "LABEL"]
