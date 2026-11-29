import pytest
from citu.lexer import tokenize, CituError
from citu.parser import Parser
from citu.semantic import SemanticAnalyzer
from citu.messages import set_lang, snippet, MESSAGES
from citu.main import main


def sem_errors(src):
    return SemanticAnalyzer().analyze(Parser(tokenize(src)).parse())


def test_every_message_has_both_languages():
    assert all({"en", "ur"} <= set(v) for v in MESSAGES.values())


def test_semantic_roman_urdu():
    set_lang("ur")
    errs = sem_errors("y medalo 5;")
    assert "declare karne se pehle" in errs[0] and "Semantic ki ghalti" in errs[0]


def test_semantic_english_still_available():
    set_lang("en")
    assert "used before declaration" in sem_errors("y medalo 5;")[0]


def test_error_remembers_position():
    set_lang("ur")
    e = sem_errors("int32 x;\nint32 x;")[0]
    assert (e.line, e.col) == (2, 7)


def test_division_by_zero_roman_urdu():
    set_lang("ur")
    assert "taqseem" in sem_errors("int32 x; x medalo 1 / 0;")[0]


def test_lexer_error_roman_urdu():
    set_lang("ur")
    with pytest.raises(CituError, match="ghalat harf"):
        tokenize("x medalo 5 @ 3;")


def test_plain_equals_hint_roman_urdu():
    set_lang("ur")
    with pytest.raises(CituError, match="medalo"):
        tokenize("x = 5;")


def test_parser_errors_roman_urdu():
    set_lang("ur")
    with pytest.raises(CituError, match="koi 'shuro' nahi"):
        Parser(tokenize("khatam")).parse()
    with pytest.raises(CituError, match="'khatam' chahiye"):
        Parser(tokenize("agar (1 > 0) shuro likho(1);")).parse()
    with pytest.raises(CituError, match="chahiye tha"):
        Parser(tokenize("likho(x;")).parse()


def test_snippet_shows_caret():
    assert snippet("int32 x;\ny medalo 5;", 2, 1) == "    2 | y medalo 5;\n      | ^"
    assert snippet("a", 9, 1) == ""


def test_cli_default_is_roman_urdu_and_lang_flag(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    f = tmp_path / "bad.citu"
    f.write_text("y medalo 5;\n")
    assert main([str(f)]) == 1
    out = capsys.readouterr().out
    assert "ghalti" in out and "^" in out
    assert main([str(f), "--lang", "en"]) == 1
    assert "used before declaration" in capsys.readouterr().out
    assert main([str(f), "--lang=xx"]) == 2
