# Skill trigger evals

These evals check whether the agent loads the right skill for a prompt.

## Suites

One file per skill in `cases/`. Each has at least 3 prompts that should load the skill and 3 near-miss prompts that shouldn't.

| Skill | Suite |
| --- | --- |
| `money-and-orders` | `cases/money-and-orders.yaml` |
| `tips` | `cases/tips.yaml` |
| `payment-adjustments` | `cases/payment-adjustments.yaml` |

`assess-change-risk` has no suite: `AGENTS.md` tells the agent to load it for every code change, so it doesn't depend on matching a prompt.

## How it works

1. `run_evals.py` runs each prompt through Claude Code in headless, read-only plan mode (`claude -p ... --output-format stream-json --permission-mode plan`).
2. It reads the event stream. A skill counts as loaded if the agent called the `Skill` tool for it or read its `SKILL.md`.
3. Each case runs `--trials` times (3 by default). It passes when the share of trials with the expected outcome reaches the suite's `pass_threshold`.
4. Results go to `results/latest.json`. With `--baseline`, any case that passed in `results/baseline.json` and fails now is a regression.

Exit codes: `0` all passed, `1` setup error, `2` a case failed or regressed.

## Run

```bash
pip install -r evals/requirements.txt
npm install -g @anthropic-ai/claude-code      # and set ANTHROPIC_API_KEY

python3 -u evals/run_evals.py --skill tips --trials 1   # one suite, quick
python3 -u evals/run_evals.py                           # everything, 3 trials
python3 -u evals/run_evals.py --write-baseline          # save a known-good run
python3 -u evals/run_evals.py --baseline                # fail on regressions
```

## CI

- `ci.yml` runs `pytest evals/tests` on every push and pull request. Those tests use a fake agent, so they need no API key.
- `skill-evals.yml` runs the live evals when you start it from the Actions tab. It needs an `ANTHROPIC_API_KEY` repository secret.

## Writing good cases

- Phrase prompts the way a teammate would write a ticket, not with the skill's own words.
- Make the should-not cases near misses: another money skill, or the same file for an unrelated reason.
- When a case fails, fix the skill's description first. Change the case only if the case was wrong.
