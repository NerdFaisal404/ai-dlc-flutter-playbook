# AI-DLC Flutter Playbook

[![ci](https://github.com/NerdFaisal404/ai-dlc-flutter-playbook/actions/workflows/ci.yml/badge.svg)](https://github.com/NerdFaisal404/ai-dlc-flutter-playbook/actions/workflows/ci.yml)

This repo shows how I set up AI coding agents (Claude Code, Cursor and Codex) on a mobile codebase that handles money. Agents move fast on low-risk work and slow down where a mistake costs someone real money.

The app is fictional: **AcmePOS**, a point-of-sale rules engine in pure Dart. The setup follows one I introduced on a production Flutter point-of-sale codebase. No employer code, names or data are in this repo.

## What's here

| Piece | Where | What it does |
| --- | --- | --- |
| One guide for every agent | [`AGENTS.md`](AGENTS.md), plus thin adapters in [`CLAUDE.md`](CLAUDE.md) and [`.cursor/rules/`](.cursor/rules/ai-dlc.mdc) | Commands, map, domain words and boundaries, written once and read by every tool |
| Risk-tiered workflow | `AGENTS.md` → Depth, [`docs/ai-dlc.md`](docs/ai-dlc.md) | Light, Standard or Deep, decided by what the change can break |
| Domain skills | [`.claude/skills/`](.claude/skills) | How money, tips and payment adjustments work today, loaded only when relevant |
| Specialist agents | [`.claude/agents/`](.claude/agents) | A payments specialist that plans before it builds, and a two-pass reviewer |
| Skill evals | [`evals/`](evals) | Tests that each skill loads for the right prompts and stays out of the wrong ones |
| Freshness check | [`scripts/check_skills.py`](scripts/check_skills.py), run in CI | Fails the build when a skill points at code that moved |
| Real code under test | [`app/`](app) | Money, orders, tips, void, refund and comp, with unit tests |

## How a change flows

```mermaid
flowchart TD
    A[Request] --> B{assess-change-risk}
    B -->|Light| C[Smallest diff + narrow check]
    B -->|Standard| D[Load area skill] --> E[Change + tests at the seam] --> F[Reviewer: Spec + Standards]
    B -->|Deep| G[payments-specialist writes a plan] --> H{Person approves?}
    H -->|No| G
    H -->|Yes| I[Failing tests first, then code] --> F
    C --> J[Pull request: depth, proof, AI used]
    F --> J
    J --> K[Person reviews and merges]
```

Depth is set by behaviour and blast radius, never by folder. A one-line change to rounding is Deep. A thousand lines of new tests are Light.

## Why skill evals

A skill only helps if the agent loads it. The agent decides from the skill's one-line description, so that description is a prompt, and prompts need tests.

Each skill has an eval suite with prompts that should load it and near-miss prompts that shouldn't. The harness runs Claude Code headless in read-only plan mode, reads its event stream, and records whether the skill was loaded. Each case runs several times, because agents are not deterministic, and passes when it reaches the suite's threshold. A saved baseline catches regressions when someone rewords a description.

- Every pull request runs the harness unit tests and the freshness check: no API key needed.
- Live evals run on demand from the Actions tab (`skill-evals` workflow), with an `ANTHROPIC_API_KEY` secret.

## Try it

```bash
# Rules engine
cd app && dart pub get && dart analyze && dart test && cd ..

# Agent setup
pip install -r evals/requirements.txt
python3 scripts/check_skills.py
python3 -m pytest evals/tests -q

# Live evals (needs Claude Code: npm install -g @anthropic-ai/claude-code)
python3 -u evals/run_evals.py --skill tips --trials 1
```

Then open the repo in Claude Code, Cursor or Codex and ask for something, for example "Round tips down instead of half up". The agent should classify it as Deep, load the `tips` skill and stop with a plan.

## Design choices

- **One source of truth.** Rules live in `AGENTS.md` and the skills. Tool adapters only point there, so Claude Code, Cursor and Codex can't drift apart.
- **Skills describe the code as it is today,** with a verified date, and CI checks that every path they mention still exists.
- **Verification labels.** Agents mark each claim as test-verified, source-verified or unverified, so a reviewer knows what was actually run.
- **People approve plans, not only diffs.** For Deep work the expensive mistake is the wrong plan, so a person signs off before any code is written.

## Author

**Faisal Ahmed**, Senior Mobile Engineer (Flutter, Android, iOS). [LinkedIn](https://www.linkedin.com/in/imdevfaisal) · [GitHub](https://github.com/NerdFaisal404)

MIT licensed.
