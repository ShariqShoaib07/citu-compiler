import pytest
from citu.lexer import tokenize, CituError


def types_lexemes(src):
    return [(t.type, t.lexeme) for t in tokenize(src)]


def test_declaration():
    assert types_lexemes("int32 x;") == [
        ("TYPE", "int32"), ("IDENT", "x"), ("PUNCT", ";"), ("EOF", "")]


def test_keywords_and_assignment():
    toks = types_lexemes("x medalo a + 5;")
    assert ("KEYWORD", "medalo") in toks and ("NUMBER", "5") in toks


def test_two_char_operator():
    assert ("OP", ">=") in types_lexemes("x >= 1;")


def test_line_and_column():
    t = tokenize("int32 x;\nlikho(x)")[3]
    assert (t.lexeme, t.line, t.col) == ("likho", 2, 1)


def test_comment_ignored():
    assert len(tokenize("// hi\nx;")) == 3


def test_bad_character():
    with pytest.raises(CituError):
        tokenize("x medalo 5 @ 3;")


def test_plain_equals_rejected():
    with pytest.raises(CituError):
        tokenize("x = 5;")
