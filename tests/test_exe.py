import io
import pytest
from citu.lexer import tokenize
from citu.parser import Parser
from citu.semantic import SemanticAnalyzer
from citu.codegen import TACGenerator
from citu.optimizer1 import optimize1
from citu.optimizer2 import optimize2
from citu.interpreter import TACInterpreter, RuntimeErr
from citu.objfile import dump_object, load_object, ObjectFile, ObjectFormatError
from citu.exegen import generate_object
from citu.runtime import runtime_object
from citu.linker import link, dump_executable, LinkError
from citu.vm import load_executable, run_executable


def tac(src):
    ast = Parser(tokenize(src)).parse()
    assert SemanticAnalyzer().analyze(ast) == []
    return TACGenerator().generate(ast)


def run_tac(code):
    out = io.StringIO(); TACInterpreter(out).run(code); return out.getvalue()


def build_and_run(code):
    """TAC -> object text -> parsed back -> link -> executable text -> VM."""
    obj = load_object(dump_object(generate_object(code)))
    rt = load_object(dump_object(runtime_object()))
    text = dump_executable(link([rt, obj]))
    out = io.StringIO()
    run_executable(*load_executable(text), out=out)
    return out.getvalue()


PROGRAMS = [
    "int32 a medalo 10; int32 b medalo 3; likho(a + b * 2);",
    "int32 n medalo 5; int32 r medalo 1; jabtak (n > 1) shuro r medalo r * n; n medalo n - 1; khatam likho(r);",
    "int32 x medalo 4; agar (x > 10) shuro likho(1); khatam magar shuro likho(2); khatam",
    "int32 x medalo 1; agar (x > 0) shuro int32 x medalo 7; likho(x); khatam likho(x);",
    "likho(-3 + 5); likho(!0); likho(1 && 0); likho(7 / 2); likho(-7 % 3);",
]


def test_exe_matches_interpreter():
    for p in PROGRAMS:
        c = tac(p)
        assert build_and_run(c) == run_tac(c), p


def test_exe_matches_after_optimizers():
    for p in PROGRAMS:
        c = optimize2(optimize1(tac(p)))
        assert build_and_run(c) == run_tac(tac(p)), p


def test_object_has_main_and_extern_print():
    obj = generate_object(tac("likho(1);"))
    assert "main" in obj.exports and "__print" in obj.externs


def test_object_roundtrip():
    obj = generate_object(tac(PROGRAMS[1]))
    again = load_object(dump_object(obj))
    assert again.text == obj.text and again.data == obj.data


def test_linker_resolves_to_numbers():
    exe = link([runtime_object(), generate_object(tac("likho(1);"))])
    assert exe.entry == 0
    assert all(isinstance(operand, (int, type(None))) for _, operand, _ in exe.code)


def test_undefined_reference():
    with pytest.raises(LinkError, match="undefined reference"):
        link([generate_object(tac("likho(1);"))] + [ObjectFile("rt", exports=["_start"],
             text=[("label", "_start"), ("op", "HALT", None)])])


def test_duplicate_symbol():
    with pytest.raises(LinkError, match="duplicate"):
        link([runtime_object(), runtime_object()])


def test_missing_entry():
    with pytest.raises(LinkError, match="entry point"):
        link([generate_object(tac("likho(1);"))])


def test_bad_object_file():
    with pytest.raises(ObjectFormatError):
        load_object("garbage")


def test_runtime_division_by_zero():
    code = tac("int32 z medalo 0; int32 q; q medalo 5 / z;")
    with pytest.raises(RuntimeErr):
        build_and_run(code)
