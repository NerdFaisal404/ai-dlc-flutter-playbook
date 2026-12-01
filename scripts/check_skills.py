#!/usr/bin/env python3
"""Checks that the agent setup still matches the code.

Fails when:
- a SKILL.md has bad frontmatter, or its name doesn't match its folder
- a skill's description doesn't say when to use it
- a skill has no "Verified against the code on YYYY-MM-DD" stamp
- a skill points at an app/ path that no longer exists
- AGENTS.md doesn't list a skill
- a skill has no eval suite (unless exempt), or a suite is malformed
- an adapter (CLAUDE.md, .cursor/rules) stops pointing at AGENTS.md

Warns when a stamp is older than --max-age-days. --strict turns warnings into failures.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "evals"))
from run_evals import CASES_DIR, SKILLS_DIR, load_suite, validate_suite  # noqa: E402

EVAL_EXEMPT = {
    "assess-change-risk": "loaded by the Depth rule in AGENTS.md, not by matching a prompt",
}
STAMP = re.compile(r"Verified against the code on (\d{4}-\d{2}-\d{2})")
APP_PATH = re.compile(r"`(app/[^`\s]+)`")


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        raise ValueError("missing frontmatter")
    end = text.find("\n---", 4)
    if end == -1:
        raise ValueError("frontmatter is not closed")
    return yaml.safe_load(text[4:end]) or {}, text[end + 4:]


def check_skill(skill_dir: Path, today: dt.date, max_age_days: int) -> tuple[list[str], list[str]]:
    name = skill_dir.name
    path = skill_dir / "SKILL.md"
    if not path.exists():
        return [f"{name}: missing SKILL.md"], []
    try:
        meta, body = parse_frontmatter(path.read_text())
    except (ValueError, yaml.YAMLError) as exc:
        return [f"{name}: {exc}"], []

    errors: list[str] = []
    warnings: list[str] = []
    if meta.get("name") != name:
        errors.append(f"{name}: frontmatter name is {meta.get('name')!r}, expected {name!r}")
    description = str(meta.get("description", "")).strip()
    if not 50 <= len(description) <= 1024:
        errors.append(f"{name}: description should be 50-1024 characters, is {len(description)}")
    if "use when" not in description.lower():
        errors.append(f"{name}: description should say when to load the skill ('Use when ...')")

    stamp = STAMP.search(body)
    if not stamp:
        errors.append(f"{name}: no 'Verified against the code on YYYY-MM-DD' stamp")
    else:
        verified = dt.date.fromisoformat(stamp.group(1))
        age = (today - verified).days
        if age < 0:
            errors.append(f"{name}: verified date {verified} is in the future")
        elif age > max_age_days:
            warnings.append(f"{name}: last verified {age} days ago, re-check it against the code")

    for ref in APP_PATH.findall(body):
        if not (ROOT / ref).exists():
            errors.append(f"{name}: points at {ref}, which doesn't exist")
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check skills, evals and adapters against the code.")
    parser.add_argument("--max-age-days", type=int, default=120)
    parser.add_argument("--strict", action="store_true", help="treat stale skills as failures")
    args = parser.parse_args(argv)

    today = dt.date.today()
    errors: list[str] = []
    warnings: list[str] = []

    skills = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir()) if SKILLS_DIR.exists() else []
    if not skills:
        errors.append("no skills found in .claude/skills")
    agents_md = (ROOT / "AGENTS.md").read_text()

    for skill_dir in skills:
        skill_errors, skill_warnings = check_skill(skill_dir, today, args.max_age_days)
        errors += skill_errors
        warnings += skill_warnings
        if f"`{skill_dir.name}`" not in agents_md:
            errors.append(f"{skill_dir.name}: not listed in AGENTS.md")
        if skill_dir.name not in EVAL_EXEMPT and not (CASES_DIR / f"{skill_dir.name}.yaml").exists():
            errors.append(f"{skill_dir.name}: no eval suite at evals/cases/{skill_dir.name}.yaml")

    for suite_path in sorted(CASES_DIR.glob("*.yaml")):
        try:
            problems = validate_suite(load_suite(suite_path))
        except (KeyError, TypeError, yaml.YAMLError) as exc:
            problems = [f"could not load: {exc}"]
        errors += [f"evals/cases/{suite_path.name}: {p}" for p in problems]

    if "@AGENTS.md" not in (ROOT / "CLAUDE.md").read_text():
        errors.append("CLAUDE.md no longer imports @AGENTS.md")
    if "AGENTS.md" not in (ROOT / ".cursor" / "rules" / "ai-dlc.mdc").read_text():
        errors.append(".cursor/rules/ai-dlc.mdc no longer points at AGENTS.md")

    if args.strict:
        errors += warnings
        warnings = []
    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}")
    if errors:
        return 1
    print(f"ok: {len(skills)} skills, {len(list(CASES_DIR.glob('*.yaml')))} eval suites, adapters in sync")
    return 0


if __name__ == "__main__":
    sys.exit(main())
