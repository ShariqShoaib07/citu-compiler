"""Round 3: every challenge must be solvable on the real compiler; chaos must always be broken."""
import datetime
import pytest
from web import challenges as C
from web.pipeline import run_pipeline

W = lambda body: body  # noqa: E731
SOL = {
 "d_count5": "int32 i medalo 1;\njabtak (i <= 5) shuro\n likho(i);\n i medalo i + 1;\nkhatam",
 "d_sum10": "int32 i medalo 1;\nint32 s medalo 0;\njabtak (i <= 10) shuro\n s medalo s + i;\n i medalo i + 1;\nkhatam\nlikho(s);",
 "d_countdown": "int32 i medalo 5;\njabtak (i > 0) shuro\n likho(i);\n i medalo i - 1;\nkhatam",
 "d_fact5": "int32 n medalo 5;\nint32 f medalo 1;\njabtak (n > 1) shuro\n f medalo f * n;\n n medalo n - 1;\nkhatam\nlikho(f);",
 "d_evens": "int32 i medalo 2;\njabtak (i <= 10) shuro\n likho(i);\n i medalo i + 2;\nkhatam",
 "d_table7": "int32 i medalo 1;\njabtak (i <= 5) shuro\n likho(7 * i);\n i medalo i + 1;\nkhatam",
 "d_bigger": "int32 a medalo 17;\nint32 b medalo 23;\nagar (a > b) shuro\n likho(a);\nkhatam\nmagar\nshuro\n likho(b);\nkhatam",
 "d_squares": "int32 i medalo 1;\njabtak (i <= 4) shuro\n likho(i * i);\n i medalo i + 1;\nkhatam",
 "d_fib8": "int32 a medalo 0;\nint32 b medalo 1;\nint32 i medalo 0;\njabtak (i < 8) shuro\n likho(a);\n int32 t medalo a + b;\n a medalo b;\n b medalo t;\n i medalo i + 1;\nkhatam",
 "d_pow2": "int32 p medalo 1;\njabtak (p <= 32) shuro\n likho(p);\n p medalo p * 2;\nkhatam",
 "d_digits": "int32 n medalo 345;\nint32 s medalo 0;\njabtak (n > 0) shuro\n s medalo s + n % 10;\n n medalo n / 10;\nkhatam\nlikho(s);",
 "d_mult3": "int32 i medalo 1;\njabtak (i <= 5) shuro\n likho(3 * i);\n i medalo i + 1;\nkhatam",
 "b_police": "int32 a medalo 5;\nint32 b medalo 10;\nint32 c medalo a + b;\nagar (c > 10) shuro\n    likho(c);\nkhatam\n",
 "b_loop": "int32 n medalo 3;\njabtak (n > 0) shuro\n    likho(n);\n    n medalo n - 1;\nkhatam\n",
 "b_maths": "int32 a medalo 100;\nint32 z medalo 5;\nlikho(a / z);\n",
 "b_kachra": "int32 t medalo 0;\nint32 i medalo 4;\njabtak (i) shuro\n t medalo t + i * i;\n i medalo i - 1;\nkhatam\nlikho(t * 2);\nlikho(10);\n",
}


def goal(d):
    return {k: d[k] for k in ("output", "max_tac", "requires") if k in d}


@pytest.mark.parametrize("c", C.DAILY + C.BOSSES, ids=lambda c: c["id"])
def test_reference_solution_passes(c):
    r = C.run_with_goal(SOL[c["id"]], "ur", goal(c))
    assert r["goal_result"]["passed"], (r["goal_result"], r["output"], r.get("errors"))


@pytest.mark.parametrize("b", C.BOSSES, ids=lambda c: c["id"])
def test_boss_starter_is_not_already_a_win(b):
    ex = {"b_kachra": open("web/examples/optimizer_boss.citu", encoding="utf-8").read()}
    src = b["starter"] or ex[b["id"]]
    r = C.run_with_goal(src, "ur", goal(b))
    assert not r["goal_result"]["passed"]


def test_goal_failure_reasons():
    r = run_pipeline("likho(1);")
    assert C.check_goal(r, {"output": ["2"]})["why"] == "output"
    assert C.check_goal(r, {"output": ["1"], "requires": ["jabtak"]})["why"] == "requires"
    assert C.check_goal(run_pipeline("likho(;"), {"output": []})["why"] == "not_ok"
    assert C.clean_goal("junk") is None


def test_daily_rotates():
    d0 = datetime.date(2026, 1, 1)
    ids = {C.daily_for(d0 + datetime.timedelta(days=i))["id"] for i in range(len(C.DAILY))}
    assert len(ids) == len(C.DAILY)


@pytest.mark.parametrize("seed", range(1, 41))
def test_chaos_always_broken_and_reproducible(seed):
    a = C.make_chaos(seed)
    assert C.make_chaos(seed) == a
    r = C.run_with_goal(a["source"], "ur", a["goal"])
    assert not r["goal_result"]["passed"]
    assert a["mutations"]
