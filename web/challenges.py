"""Citu Arcade - game content: daily challenges, boss battles, Chaos Mode, goal checker.

Everything is judged by the REAL compiler pipeline (web.pipeline.run_pipeline).
Reference solutions live in tests/ (never served to the browser).
"""
import datetime
import random

from web.pipeline import run_pipeline

DAILY = [
    {"id": "d_count5", "title": "Gintee 1 se 5", "desc": "1 se 5 tak numbers print karo (har number alag line pe).",
     "output": ["1", "2", "3", "4", "5"], "requires": ["jabtak"]},
    {"id": "d_sum10", "title": "Jama Kar Do", "desc": "1 se 10 tak ke numbers ka jama (sum) print karo.",
     "output": ["55"], "requires": ["jabtak"]},
    {"id": "d_countdown", "title": "Ulti Ginti", "desc": "5 se 1 tak ulti ginti print karo.",
     "output": ["5", "4", "3", "2", "1"], "requires": ["jabtak"]},
    {"id": "d_fact5", "title": "Factorial Of 5", "desc": "5 ka factorial (5!) print karo.",
     "output": ["120"], "requires": ["jabtak"]},
    {"id": "d_evens", "title": "Juft Numbers", "desc": "2 se 10 tak sirf juft numbers print karo (2 4 6 8 10).",
     "output": ["2", "4", "6", "8", "10"], "requires": ["jabtak"]},
    {"id": "d_table7", "title": "7 Ka Pahada", "desc": "7 ka pahada (7 x 1 se 7 x 5 tak) print karo.",
     "output": ["7", "14", "21", "28", "35"], "requires": ["jabtak"]},
    {"id": "d_bigger", "title": "Bara Kaun?", "desc": "17 aur 23 mein se bara number agar/magar se print karo.",
     "output": ["23"], "requires": ["agar"]},
    {"id": "d_squares", "title": "Murabba", "desc": "1 se 4 tak ke squares print karo (1 4 9 16).",
     "output": ["1", "4", "9", "16"], "requires": ["jabtak"]},
    {"id": "d_fib8", "title": "Fibonacci", "desc": "Pehle 8 Fibonacci numbers print karo (0 1 1 2 3 5 8 13).",
     "output": ["0", "1", "1", "2", "3", "5", "8", "13"], "requires": ["jabtak"]},
    {"id": "d_pow2", "title": "2 Ki Power", "desc": "2 ki powers print karo: 1 2 4 8 16 32.",
     "output": ["1", "2", "4", "8", "16", "32"], "requires": ["jabtak"]},
    {"id": "d_digits", "title": "Digit Sum", "desc": "345 ke digits ka jama print karo (3+4+5).",
     "output": ["12"], "requires": ["jabtak"]},
    {"id": "d_mult3", "title": "3 Ke Multiples", "desc": "3 se 15 tak 3 ke multiples print karo.",
     "output": ["3", "6", "9", "12", "15"], "requires": ["jabtak"]},
]

BOSSES = [
    {"id": "b_police", "name": "Syntax Police Chief", "emoji": "🚔", "xp": 80, "tint": "#4aa3ff",
     "desc": "Is code mein 3 syntax ghalatiyan hain. Sab theek karo, output 15 aana chahiye.",
     "starter": "int32 a medalo 5;\nint32 b medalo 10\nint32 c = a + b;\nagar (c > 10 shuro\n    likho(c);\n",
     "output": ["15"]},
    {"id": "b_kachra", "name": "Kachra Monster", "emoji": "🗑️", "xp": 100, "tint": "#ff8a2a",
     "desc": "Ye code bohat bhari hai! Output wohi rakho (60 aur 10) magar final optimized TAC 12 instructions ya kam karo (hint: loop chhota karo, counter ulta chalao).",
     "starter": None, "example": "boss", "output": ["60", "10"], "max_tac": 12, "requires": ["jabtak"]},
    {"id": "b_loop", "name": "Infinite Loop Demon", "emoji": "👹", "xp": 90, "tint": "#b84dff",
     "desc": "Loop kabhi khatam nahi hota! Isay theek karo taake 3 2 1 print ho.",
     "starter": "int32 n medalo 3;\njabtak (n > 0) shuro\n    likho(n);\nkhatam\n",
     "output": ["3", "2", "1"], "requires": ["jabtak"]},
    {"id": "b_maths", "name": "Maths Teacher", "emoji": "👨‍🏫", "xp": 90, "tint": "#ff3d6e",
     "desc": "Zero se divide? Teacher ne resign kar diya! Divisor theek karo, output 20 aana chahiye.",
     "starter": "int32 a medalo 100;\nint32 z medalo 0;\nlikho(a / z);\n",
     "output": ["20"]},
]

# ---------------------------------------------------------------- goal checker
def _tokens(res):
    lex = res["stages"][0]["data"]
    return [t["x"] for t in lex.get("tokens", [])] if isinstance(lex, dict) else []


def check_goal(res: dict, goal: dict) -> dict:
    """Judge a finished pipeline result against a goal. Pure function of real results."""
    if not res.get("ok"):
        return {"passed": False, "why": "not_ok"}
    if "output" in goal and list(res.get("output", [])) != [str(x) for x in goal["output"]]:
        return {"passed": False, "why": "output", "got": res.get("output", [])}
    mt = goal.get("max_tac")
    if mt is not None:
        n = res["optimizer"]["levels"][-1]["count"]
        if n > mt:
            return {"passed": False, "why": "max_tac", "count": n, "max": mt}
    toks = set(_tokens(res))
    miss = [k for k in goal.get("requires", []) if k not in toks]
    if miss:
        return {"passed": False, "why": "requires", "missing": miss}
    return {"passed": True, "why": "ok"}


def clean_goal(g):
    """Sanitise a goal coming from the browser."""
    if not isinstance(g, dict):
        return None
    out = {}
    if isinstance(g.get("output"), list):
        out["output"] = [str(x)[:40] for x in g["output"][:200]]
    if isinstance(g.get("max_tac"), int):
        out["max_tac"] = g["max_tac"]
    if isinstance(g.get("requires"), list):
        out["requires"] = [str(x)[:20] for x in g["requires"][:5]]
    return out or None


def run_with_goal(source, lang, goal):
    res = run_pipeline(source, lang)
    g = clean_goal(goal)
    if g:
        res["goal_result"] = check_goal(res, g)
    return res

# ---------------------------------------------------------------- listings
def daily_for(day: datetime.date):
    return DAILY[day.toordinal() % len(DAILY)]


def listing(examples):
    ex = {e["id"] if "id" in e else e["file"].split(".")[0]: e["source"] for e in examples}
    bosses = []
    for b in BOSSES:
        b = dict(b)
        if b.get("starter") is None:
            b["starter"] = ex.get(b.pop("example"), "")
        bosses.append(b)
    return {"today": datetime.date.today().isoformat(), "daily": daily_for(datetime.date.today()),
            "daily_pool": len(DAILY), "bosses": bosses}

# ---------------------------------------------------------------- chaos mode
BASES = [
    ("Jama Tafreeq", "int32 a medalo 12;\nint32 b medalo 5;\nint32 c medalo a + b;\nlikho(c);\nlikho(a - b);\n"),
    ("Juft Numbers", "int32 i medalo 1;\njabtak (i <= 8) shuro\n    agar (i % 2 == 0) shuro\n        likho(i);\n    khatam\n    i medalo i + 1;\nkhatam\n"),
    ("Factorial", "int32 n medalo 5;\nint32 f medalo 1;\njabtak (n > 1) shuro\n    f medalo f * n;\n    n medalo n - 1;\nkhatam\nlikho(f);\n"),
    ("Fibonacci", "int32 a medalo 0;\nint32 b medalo 1;\nint32 i medalo 0;\njabtak (i < 6) shuro\n    likho(a);\n    int32 t medalo a + b;\n    a medalo b;\n    b medalo t;\n    i medalo i + 1;\nkhatam\n"),
    ("Pahada", "int32 i medalo 1;\njabtak (i <= 3) shuro\n    int32 j medalo 1;\n    jabtak (j <= 3) shuro\n        likho(i * j);\n        j medalo j + 1;\n    khatam\n    i medalo i + 1;\nkhatam\n"),
    ("Grade", "int32 marks medalo 72;\nagar (marks >= 80) shuro\n    likho(1);\nkhatam\nmagar\nshuro\n    agar (marks >= 60) shuro\n        likho(2);\n    khatam\n    magar\n    shuro\n        likho(3);\n    khatam\nkhatam\n"),
]


def _rep(src, a, b):
    i = src.find(a)
    return None if i < 0 else src[:i] + b + src[i + len(a):]


def _last_khatam(s):
    i = s.rfind("khatam")
    return None if i < 0 else s[:i] + s[i + 6:]


def _m_drop_paren(s):
    return _rep(s, ") shuro", " shuro")


def _m_equals(s):
    return _rep(s, " medalo ", " = ")


def _m_undeclared(s):
    return _rep(s, "likho(", "likho(ghayab + ")


def _m_drop_decl(s):
    return _rep(s, "int32 ", "")


def _m_double_decl(s):
    i = s.find("int32 ")
    j = s.find(";", i)
    return None if i < 0 else s[:j + 1] + "\n" + s[i:j + 1] + s[j + 1:]


def _m_badchar(s):
    return _rep(s, ";", " @;")


def _m_div0(s):
    return _rep(s, "likho(", "likho(1 / (0) + ")


def _m_drop_incr(s):
    for pat in ("    i medalo i + 1;\n", "    n medalo n - 1;\n"):
        if pat in s:
            return s.replace(pat, "", 1)
    return None


def _m_off_by_one(s):
    for a, b in (("i <= 8", "i <= 9"), ("i < 6", "i < 7"), ("n > 1", "n > 2"), ("i <= 3", "i <= 4"),
                 (" 12;", " 13;"), ("marks >= 60", "marks >= 80")):
        r = _rep(s, a, b)
        if r:
            return r
    return None


MUTATIONS = [
    ("drop_khatam", "Koi 'khatam' gayab hai.", _last_khatam),
    ("drop_paren", "Kisi condition ka ')' gayab hai.", _m_drop_paren),
    ("equals_typo", "'medalo' ki jagah '=' likha gaya.", _m_equals),
    ("undeclared", "Ek variable declare hi nahi kiya gaya.", _m_undeclared),
    ("drop_decl", "Kisi variable ka 'int32' gayab hai.", _m_drop_decl),
    ("double_decl", "Ek variable do dafa declare hua.", _m_double_decl),
    ("bad_char", "Code mein ajeeb character '@' ghus gaya.", _m_badchar),
    ("add_div0", "Kahin zero se divide ho raha hai.", _m_div0),
    ("drop_increment", "Loop ka counter update gayab hai.", _m_drop_incr),
    ("off_by_one", "Ek number ya limit galat hai (off-by-one).", _m_off_by_one),
]


def make_chaos(seed: int, lang: str = "ur") -> dict:
    """A reproducible broken program. Guaranteed broken: verified by the real compiler."""
    seed = int(seed) & 0x7FFFFFFF
    for attempt in range(60):
        rng = random.Random(seed * 1000 + attempt)
        title, base = rng.choice(BASES)
        want = run_pipeline(base, "ur")
        if not want["ok"]:
            continue
        expected = want["output"]
        src, used = base, []
        for key, hint, fn in rng.sample(MUTATIONS, rng.choice((1, 1, 2))):
            r = fn(src)
            if r and r != src:
                src = r
                used.append({"key": key, "hint": hint})
        if not used:
            continue
        got = run_pipeline(src, lang)
        if got["ok"] and got["output"] == expected:
            continue                     # mutation did nothing visible, reroll
        return {"seed": seed, "source": src, "expected_output": expected, "base_title": title,
                "mutations": used, "goal": {"output": expected}}
    raise RuntimeError("chaos generator failed")
