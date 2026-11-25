import pytest
from citu.lexer import tokenize, CituError
from citu.parser import Parser


def parse(src):
    return Parser(tokenize(src)).parse()


def test_declaration_with_init():
    n = parse("int32 a medalo 4;").children[0]
    assert (n.kind, n.value, n.dtype) == ("VarDecl", "a", "int32")
    assert n.children[0].kind == "Number"


def test_precedence():
    e = parse("x medalo a + 5 * b;").children[0].children[0]
    assert e.value == "+" and e.children[1].value == "*"


def test_if_else():
    n = parse("agar (x > 1) shuro likho(x); khatam magar shuro likho(1); khatam").children[0]
    assert n.kind == "If" and len(n.children) == 3


def test_while():
    n = parse("jabtak (x > 1) shuro x medalo x - 1; khatam").children[0]
    assert n.kind == "While" and n.children[1].kind == "Block"


def test_semicolon_optional_before_khatam():
    parse("jabtak (x > 1) shuro likho(x) khatam")


def test_missing_khatam():
    with pytest.raises(CituError):
        parse("agar (x > 1) shuro likho(x);")


def test_missing_paren():
    with pytest.raises(CituError):
        parse("likho(x;")
