"""Phase 2a - Lexer. Input: source text. Output: list[Token] (+ out/<name>.tok)."""
from dataclasses import dataclass
from .messages import msg, format_error


class CituError(Exception):
    def __init__(self, phase, line, col, msg):
        super().__init__(format_error(phase, line, col, msg))
        self.phase, self.line, self.col, self.msg = phase, line, col, msg


# >>> If sir's language has more types (int8, float...), add them here <<<
TYPES = {"int32"}
KEYWORDS = {"agar", "magar", "jabtak", "shuro", "khatam", "likho", "medalo"}
TWO_CHAR_OPS = {"==", "!=", "<=", ">=", "&&", "||"}
ONE_CHAR_OPS = set("+-*/%<>!")
PUNCT = set("(){};,")


@dataclass
class Token:
    type: str      # TYPE, KEYWORD, IDENT, NUMBER, OP, PUNCT, EOF
    lexeme: str
    line: int
    col: int


def tokenize(src):
    toks, i, line, col, n = [], 0, 1, 1, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            i += 1; line += 1; col = 1; continue
        if c in " \t\r":
            i += 1; col += 1; continue
        if src.startswith("//", i):                      # line comment
            while i < n and src[i] != "\n":
                i += 1
            continue
        start_col = col
        if c.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            toks.append(Token("NUMBER", src[i:j], line, start_col))
        elif c.isalpha() or c == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            w = src[i:j]
            t = "TYPE" if w in TYPES else "KEYWORD" if w in KEYWORDS else "IDENT"
            toks.append(Token(t, w, line, start_col))
        elif src[i:i + 2] in TWO_CHAR_OPS:
            j = i + 2
            toks.append(Token("OP", src[i:j], line, start_col))
        elif c in ONE_CHAR_OPS:
            j = i + 1
            toks.append(Token("OP", c, line, start_col))
        elif c in PUNCT:
            j = i + 1
            toks.append(Token("PUNCT", c, line, start_col))
        elif c == "=":
            raise CituError("Lexical", line, col, msg("lex_equals"))
        else:
            raise CituError("Lexical", line, col, msg("lex_char", c=repr(c)))
        col += j - i
        i = j
    toks.append(Token("EOF", "", line, col))
    return toks


def write_tokens(tokens, path):
    with open(path, "w") as f:
        for t in tokens:
            f.write(f"{t.line}:{t.col}\t{t.type}\t{t.lexeme}\n")
