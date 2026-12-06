"""The web interface must use the REAL compiler: these tests check the bridge."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from web.pipeline import run_pipeline, trace_program, classify, STAGE_IDS  # noqa: E402

GOOD = "int32 a medalo 10; int32 b medalo 3; likho(a + b * 2);"


def stage(res, sid):
    return next(s for s in res["stages"] if s["id"] == sid)


def test_all_ten_stages_pass_and_output_is_real():
    r = run_pipeline(GOOD, "en")
    assert [s["id"] for s in r["stages"]] == STAGE_IDS
    assert all(s["status"] == "pass" for s in r["stages"])
    assert r["ok"] and r["output"] == ["16"]
    assert r["verify"] == {"tac_matches_vm": True, "stepper_matches_vm": True}


def test_stage_data_comes_from_compiler():
    r = run_pipeline(GOOD)
    assert stage(r, "lexer")["data"]["tokens"][0] == {"t": "TYPE", "x": "int32", "l": 1, "c": 1}
    assert stage(r, "codegen1")["data"]["count"] == 5
    assert stage(r, "opt2")["data"]["tac"][-1][0] == "PRINT"
    assert "CITUEXE 1" in stage(r, "linker")["data"]["exe"]
    assert stage(r, "semantic")["data"]["symbols"][0]["name"] == "a"


def test_optimizer_levels_decrease():
    levels = run_pipeline(GOOD)["optimizer"]["levels"]
    counts = [l["count"] for l in levels]
    assert counts == sorted(counts, reverse=True) and counts[0] == 5 and counts[-1] == 1


def test_syntax_error_stops_pipeline_with_position():
    r = run_pipeline("likho(x;", "en")
    assert not r["ok"] and stage(r, "parser")["status"] == "fail"
    assert stage(r, "lexer")["status"] == "pass" and stage(r, "semantic")["status"] == "skip"
    e = r["errors"][0]
    assert (e["line"], e["key"]) == (1, "expected") and "^" in e["snippet"]


def test_lexer_error():
    r = run_pipeline("x medalo 5 @ 3;", "ur")
    assert stage(r, "lexer")["status"] == "fail" and r["errors"][0]["key"] == "lex_char"


def test_semantic_errors_roman_urdu_and_keys():
    r = run_pipeline("int32 x; int32 x; y medalo 1; x medalo 1 / 0;", "ur")
    assert [e["key"] for e in r["errors"]] == ["sem_redecl", "sem_undecl", "sem_div0"]
    assert "pehle se declare" in r["errors"][0]["text"]


def test_language_switch_and_classify_both_languages():
    assert classify("division by zero") in ("sem_div0", "rt_div0")
    assert classify("variable 'q' used before declaration") == "sem_undecl"
    assert classify("variable 'q' declare karne se pehle istemal hua (pehle declare karo)") == "sem_undecl"


def test_infinite_loop_is_stopped():
    r = run_pipeline("int32 x medalo 1; jabtak (x > 0) shuro x medalo x + 1; khatam")
    assert r["run"]["status"] == "error" and r["run"]["kind"] == "rt_steps"


def test_runtime_division_by_zero():
    r = run_pipeline("int32 z medalo 0; likho(10 / z);")
    assert stage(r, "vm")["status"] == "fail" and r["errors"][-1]["key"] == "rt_div0"


def test_huge_source_rejected():
    r = run_pipeline("x;" * 20_000)
    assert not r["ok"] and r["errors"][0]["key"] == "too_long"


def test_deep_nesting_does_not_crash():
    r = run_pipeline("likho(" + "(" * 3000 + "1" + ")" * 3000 + ");")
    assert "stages" in r


def test_trace_matches_run():
    t = trace_program("int32 a medalo 2; likho(a * 3);")
    assert t["ok"] and t["output"] == ["6"] and t["steps"][-1]["pc"] >= 0
    assert t["steps"][0]["op"] == "CALL"


def test_all_bundled_examples_behave():
    for ex in json.loads((ROOT / "web/examples/manifest.json").read_text()):
        src = (ROOT / "web/examples" / ex["file"]).read_text()
        r = run_pipeline(src)
        if ex["id"] in ("courtroom", "maths", "infinite"):
            assert not r["ok"], ex["id"]
        else:
            assert r["ok"] and r["verify"]["tac_matches_vm"], ex["id"]


def test_trace_output_matches_run_for_every_working_example():
    for ex in json.loads((ROOT / "web/examples/manifest.json").read_text()):
        src = (ROOT / "web/examples" / ex["file"]).read_text()
        run = run_pipeline(src)
        if not run["ok"] and ex["id"] != "maths":
            continue
        t = trace_program(src)
        assert t["ok"], ex["id"]
        if run["ok"]:
            assert t["output"] == run["output"] and not t["error"], ex["id"]
        else:
            assert t["error"] and t["error_key"] == "rt_div0"


def test_trace_of_infinite_loop_is_cut_off():
    t = trace_program("int32 x medalo 1; jabtak (x > 0) shuro x medalo x + 1; khatam")
    assert t["ok"] and t["truncated"] and len(t["steps"]) == 4000
