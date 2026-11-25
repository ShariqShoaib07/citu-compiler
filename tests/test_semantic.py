from citu.lexer import tokenize
from citu.parser import Parser
from citu.semantic import SemanticAnalyzer


def analyze(src):
    sem = SemanticAnalyzer()
    errors = sem.analyze(Parser(tokenize(src)).parse())
    return errors, sem


def test_valid_program():
    errors, _ = analyze("int32 x; x medalo 5; likho(x);")
    assert errors == []


def test_use_before_declaration():
    errors, _ = analyze("likho(z);")
    assert any("before declaration" in e for e in errors)


def test_assign_undeclared():
    errors, _ = analyze("y medalo 5;")
    assert any("'y'" in e for e in errors)


def test_redeclaration_same_scope():
    errors, _ = analyze("int32 x; int32 x;")
    assert any("already declared" in e for e in errors)


def test_shadowing_in_inner_block_ok():
    errors, sem = analyze("int32 x; agar (x > 1) shuro int32 x; khatam")
    assert errors == []
    assert [s.scope for s in sem.table.all] == [0, 1]


def test_scope_ends_with_block():
    errors, _ = analyze("agar (1 > 0) shuro int32 t; khatam likho(t);")
    assert any("'t'" in e for e in errors)


def test_division_by_zero():
    errors, _ = analyze("int32 x; x medalo 10 / 0;")
    assert any("division by zero" in e for e in errors)
