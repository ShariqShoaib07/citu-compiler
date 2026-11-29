"""Compiler messages in Roman Urdu (default) and English.

    set_lang("ur") / set_lang("en")      (CLI:  --lang en)

Every message the lexer, parser and semantic analyzer can report lives in the
MESSAGES table below, so a message can be re-worded in one place.
"""
_lang = "ur"


def set_lang(lang: str) -> None:
    global _lang
    if lang not in ("ur", "en"):
        raise ValueError("language must be 'ur' or 'en'")
    _lang = lang


def get_lang() -> str:
    return _lang


MESSAGES = {
    # --- lexer
    "lex_equals": {"en": "unexpected '=' (assignment uses 'medalo')",
                   "ur": "'=' ghalat hai, assignment ke liye 'medalo' likho"},
    "lex_char":   {"en": "unexpected character {c}",
                   "ur": "ghalat harf {c}"},
    # --- parser
    "eof":        {"en": "end of file", "ur": "file ka akhir"},
    "expected":   {"en": "expected {what}, found {found}",
                   "ur": "{what} chahiye tha, lekin {found} mila"},
    "stray_khatam": {"en": "'khatam' without matching 'shuro'",
                     "ur": "'khatam' mila lekin iske liye koi 'shuro' nahi hai"},
    "stray_magar":  {"en": "'magar' without matching 'agar'",
                     "ur": "'magar' mila lekin iske liye koi 'agar' nahi hai"},
    "need_name":  {"en": "expected variable name after type",
                   "ur": "type ke baad variable ka naam chahiye"},
    "missing_khatam": {"en": "missing 'khatam' to close block opened at line {line}",
                       "ur": "line {line} par khole gaye 'shuro' ko band karne ke liye 'khatam' chahiye"},
    "bad_expr":   {"en": "unexpected {found} in expression",
                   "ur": "expression mein {found} ghalat jagah par hai"},
    # --- semantic analyzer
    "sem_init":   {"en": "cannot initialise {t1} variable '{name}' with {t2}",
                   "ur": "{t1} variable '{name}' ko {t2} se initialise nahi kar sakte"},
    "sem_redecl": {"en": "variable '{name}' already declared in this scope",
                   "ur": "variable '{name}' is scope mein pehle se declare hai"},
    "sem_undecl": {"en": "variable '{name}' used before declaration",
                   "ur": "variable '{name}' declare karne se pehle istemal hua (pehle declare karo)"},
    "sem_assign": {"en": "cannot assign {t} to {dt} variable '{name}'",
                   "ur": "{t} ko {dt} variable '{name}' mein assign nahi kar sakte"},
    "sem_neg":    {"en": "unary '-' needs a number",
                   "ur": "unary '-' ke liye number chahiye"},
    "sem_op":     {"en": "operator '{op}' needs numbers, got {t}",
                   "ur": "operator '{op}' ke liye number chahiye, lekin {t} mila"},
    "sem_div0":   {"en": "division by zero",
                   "ur": "sifar (0) se taqseem nahi ho sakti"},
    # --- run time
    "rt_div0":    {"en": "division by zero", "ur": "sifar (0) se taqseem"},
    "rt_steps":   {"en": "step limit exceeded (infinite loop?)",
                   "ur": "bohat zyada steps ho gaye (shayad loop kabhi khatam nahi hota)"},
    # --- command line summaries
    "n_sem_errors": {"en": "{n} semantic error(s)", "ur": "{n} semantic ghalti(an) mili"},
    "runtime_error": {"en": "Runtime error: {text}", "ur": "Runtime ghalti: {text}"},
}

PHASES = {
    "Lexical":  {"en": "Lexical error", "ur": "Lexer ki ghalti"},
    "Syntax":   {"en": "Syntax error", "ur": "Syntax ki ghalti"},
    "Semantic": {"en": "Semantic error", "ur": "Semantic ki ghalti"},
}


def msg(key: str, **kw) -> str:
    return MESSAGES[key][_lang].format(**kw)


def format_error(phase: str, line: int, col: int, text: str) -> str:
    label = PHASES[phase][_lang]
    if _lang == "en":
        return f"{label} at {line}:{col}: {text}"
    return f"{label} (line {line}, column {col}): {text}"


def snippet(source: str, line: int, col: int) -> str:
    """The offending source line with a ^ under the error column."""
    lines = source.splitlines()
    if not 1 <= line <= len(lines):
        return ""
    text = lines[line - 1]
    pad = "".join(c if c == "\t" else " " for c in text[:max(col - 1, 0)])
    return f"{line:>5} | {text}\n      | {pad}^"
