#!/usr/bin/env python3
"""Skill trigger evals: does the agent load the right skill for a prompt?

Each suite in evals/cases/<skill>.yaml holds prompts that should load the
skill and near-miss prompts that should not. Every case runs N times against
Claude Code in headless plan mode (read-only). A skill counts as loaded when
the agent calls the Skill tool for it or reads its SKILL.md. A case passes
when the share of trials with the expected outcome reaches the suite's
pass_threshold.

Exit codes: 0 all passed, 1 setup error, 2 a case failed or regressed
against evals/results/baseline.json.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable

import yaml

ROOT = Path(__file__).resolve().parent.parent
CASES_DIR = ROOT / "evals" / "cases"
RESULTS_DIR = ROOT / "evals" / "results"
SKILLS_DIR = ROOT / ".claude" / "skills"

# Takes a prompt, returns the agent's stream-json events.
AgentRunner = Callable[[str], list[dict]]


@dataclass
class Case:
    id: str
    skill: str
    prompt: str
    should_trigger: bool


@dataclass
class Suite:
    skill: str
    pass_threshold: float
    cases: list[Case]


@dataclass
class CaseResult:
    id: str
    skill: str
    should_trigger: bool
    trials: int
    matches: int
    reliability: float
    passed: bool


def load_suite(path: Path) -> Suite:
    data = yaml.safe_load(path.read_text())
    skill = data["skill"]
    cases = [
        Case(
            id=str(c["id"]),
            skill=skill,
            prompt=str(c["prompt"]).strip(),
            should_trigger=bool(c["should_trigger"]),
        )
        for c in data["cases"]
    ]
    return Suite(skill, float(data.get("pass_threshold", 0.66)), cases)


def load_suites(skill: str | None = None) -> list[Suite]:
    paths = [CASES_DIR / f"{skill}.yaml"] if skill else sorted(CASES_DIR.glob("*.yaml"))
    return [load_suite(p) for p in paths]


def validate_suite(suite: Suite, skills_dir: Path = SKILLS_DIR) -> list[str]:
    problems = []
    if not (skills_dir / suite.skill / "SKILL.md").exists():
        problems.append(f"skill '{suite.skill}' has no SKILL.md")
    ids = [c.id for c in suite.cases]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        problems.append(f"duplicate case ids: {', '.join(dupes)}")
    positives = sum(c.should_trigger for c in suite.cases)
    negatives = len(suite.cases) - positives
    if positives < 3 or negatives < 3:
        problems.append(
            f"needs at least 3 should-trigger and 3 should-not cases "
            f"(has {positives} and {negatives})"
        )
    if not 0 < suite.pass_threshold <= 1:
        problems.append("pass_threshold must be above 0 and at most 1")
    empty = [c.id for c in suite.cases if not c.prompt]
    if empty:
        problems.append(f"empty prompts: {', '.join(empty)}")
    return problems


def _skill_from_path(path: str) -> str | None:
    parts = Path(path).parts
    if len(parts) >= 3 and parts[-1] == "SKILL.md" and parts[-3] == "skills":
        return parts[-2]
    return None


def skills_loaded(events: Iterable[dict]) -> set[str]:
    """Skills the agent loaded, from Claude Code stream-json events."""
    loaded: set[str] = set()
    for event in events:
        if event.get("type") != "assistant":
            continue
        for block in event.get("message", {}).get("content") or []:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            args = block.get("input") or {}
            if block.get("name") == "Skill":
                name = args.get("skill") or args.get("command") or args.get("name")
                if name:
                    loaded.add(str(name).split(":")[-1])
            elif block.get("name") == "Read":
                skill = _skill_from_path(str(args.get("file_path", "")))
                if skill:
                    loaded.add(skill)
    return loaded


def parse_stream(stdout: str) -> list[dict]:
    events = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def claude_code_runner(model: str | None = None, max_turns: int = 6, timeout: int = 300) -> AgentRunner:
    def run(prompt: str) -> list[dict]:
        cmd = [
            "claude", "-p", prompt,
            "--output-format", "stream-json", "--verbose",
            "--permission-mode", "plan",
            "--max-turns", str(max_turns),
        ]
        if model:
            cmd += ["--model", model]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        return parse_stream(proc.stdout)

    return run


def run_case(case: Case, runner: AgentRunner, trials: int, threshold: float) -> CaseResult:
    matches = 0
    for _ in range(trials):
        loaded = skills_loaded(runner(case.prompt))
        if (case.skill in loaded) == case.should_trigger:
            matches += 1
    reliability = matches / trials
    return CaseResult(
        id=case.id,
        skill=case.skill,
        should_trigger=case.should_trigger,
        trials=trials,
        matches=matches,
        reliability=round(reliability, 3),
        passed=reliability >= threshold,
    )


def find_regressions(current: dict[str, dict], baseline: dict[str, dict]) -> list[str]:
    """Cases that passed in the baseline and fail now."""
    return sorted(
        cid for cid, result in current.items()
        if not result["passed"] and baseline.get(cid, {}).get("passed")
    )


def main(argv: list[str] | None = None, runner: AgentRunner | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--skill", help="run one suite, e.g. tips")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--model", help="model passed to Claude Code")
    parser.add_argument("--baseline", action="store_true", help="fail on regressions vs baseline.json")
    parser.add_argument("--write-baseline", action="store_true", help="save this run as baseline.json")
    parser.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)

    try:
        suites = load_suites(args.skill)
    except (FileNotFoundError, KeyError, TypeError, yaml.YAMLError) as exc:
        print(f"Could not load eval cases: {exc}", file=sys.stderr)
        return 1

    if runner is None:
        if shutil.which("claude") is None:
            print("Claude Code CLI not found. Install it: npm install -g @anthropic-ai/claude-code", file=sys.stderr)
            return 1
        runner = claude_code_runner(model=args.model)

    results: dict[str, dict] = {}
    for suite in suites:
        for case in suite.cases:
            result = run_case(case, runner, args.trials, suite.pass_threshold)
            results[result.id] = asdict(result)
            mark = "PASS" if result.passed else "FAIL"
            expect = "load" if case.should_trigger else "skip"
            print(f"{mark} {case.id} (expect {expect}) {result.matches}/{result.trials}", flush=True)

    args.results_dir.mkdir(parents=True, exist_ok=True)
    (args.results_dir / "latest.json").write_text(json.dumps(results, indent=2) + "\n")

    failed = sorted(cid for cid, r in results.items() if not r["passed"])
    regressions: list[str] = []
    baseline_path = args.results_dir / "baseline.json"
    if args.baseline and baseline_path.exists():
        regressions = find_regressions(results, json.loads(baseline_path.read_text()))
    if args.write_baseline:
        baseline_path.write_text(json.dumps(results, indent=2) + "\n")

    print(f"\n{len(results) - len(failed)}/{len(results)} cases passed")
    if regressions:
        print(f"Regressions vs baseline: {', '.join(regressions)}")
    return 2 if failed or regressions else 0


if __name__ == "__main__":
    sys.exit(main())
