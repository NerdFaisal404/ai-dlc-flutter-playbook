"""Unit tests for the eval harness. No agent or API key needed."""
import json

import pytest

import run_evals
from run_evals import Case, find_regressions, parse_stream, run_case, skills_loaded


def tool_use(name, **args):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": args}]}}


def test_detects_the_skill_tool():
    assert skills_loaded([tool_use("Skill", skill="tips")]) == {"tips"}


def test_strips_a_plugin_prefix_from_the_skill_name():
    assert skills_loaded([tool_use("Skill", skill="acme:tips")]) == {"tips"}


def test_detects_reading_a_skill_file():
    events = [tool_use("Read", file_path="/repo/.claude/skills/payment-adjustments/SKILL.md")]
    assert skills_loaded(events) == {"payment-adjustments"}


def test_ignores_other_reads():
    events = [
        tool_use("Read", file_path="/repo/app/lib/src/tips.dart"),
        tool_use("Read", file_path="/repo/.claude/skills/tips/reference.md"),
        tool_use("Grep", pattern="SKILL.md"),
    ]
    assert skills_loaded(events) == set()


def test_ignores_non_assistant_events():
    event = {"type": "user", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "tips"}}]}}
    assert skills_loaded([event]) == set()


def test_parse_stream_skips_noise():
    stdout = 'warning: something\n{"type": "system"}\n{broken\n\n{"type": "result"}\n'
    assert parse_stream(stdout) == [{"type": "system"}, {"type": "result"}]


def fake_runner(outcomes):
    """Returns a runner that loads `tips` on the trials marked True."""
    queue = list(outcomes)

    def run(_prompt):
        return [tool_use("Skill", skill="tips")] if queue.pop(0) else []

    return run


def test_case_must_reach_the_threshold():
    case = Case(id="t1", skill="tips", prompt="Add a preset", should_trigger=True)
    result = run_case(case, fake_runner([True, False, False]), trials=3, threshold=0.66)
    assert (result.matches, result.reliability, result.passed) == (1, 0.333, False)

    result = run_case(case, fake_runner([True, True, False]), trials=3, threshold=0.66)
    assert (result.matches, result.reliability, result.passed) == (2, 0.667, True)


def test_should_not_trigger_case_passes_when_the_skill_stays_unloaded():
    case = Case(id="t2", skill="tips", prompt="Fix the README", should_trigger=False)
    result = run_case(case, fake_runner([False, False]), trials=2, threshold=1.0)
    assert result.passed


def test_find_regressions_only_reports_cases_that_used_to_pass():
    baseline = {"a": {"passed": True}, "b": {"passed": False}}
    current = {"a": {"passed": False}, "b": {"passed": False}, "c": {"passed": False}}
    assert find_regressions(current, baseline) == ["a"]


@pytest.mark.parametrize("suite", run_evals.load_suites(), ids=lambda s: s.skill)
def test_every_real_suite_is_valid(suite):
    assert run_evals.validate_suite(suite) == []


def test_main_writes_results_and_exits_2_on_failure(tmp_path):
    never_loads = lambda _prompt: []  # noqa: E731
    code = run_evals.main(["--skill", "tips", "--trials", "1", "--results-dir", str(tmp_path)], runner=never_loads)
    assert code == 2
    results = json.loads((tmp_path / "latest.json").read_text())
    assert all(r["passed"] == (not r["should_trigger"]) for r in results.values())


def test_main_exits_0_when_every_case_passes(tmp_path):
    suite = run_evals.load_suite(run_evals.CASES_DIR / "tips.yaml")
    should_load = {c.prompt for c in suite.cases if c.should_trigger}

    def perfect(prompt):
        return [tool_use("Skill", skill="tips")] if prompt in should_load else []

    code = run_evals.main(["--skill", "tips", "--trials", "1", "--results-dir", str(tmp_path)], runner=perfect)
    assert code == 0
