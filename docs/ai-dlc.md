# The AI-DLC workflow

AI-DLC (AI-assisted development lifecycle) is a small set of rules for how coding agents work in this repo. The aim: let agents do most of the typing, and keep people in charge of the decisions that can cost money.

## 1. Classify the depth

Every code change starts with the `assess-change-risk` skill. The agent states the depth and a one-line reason before it edits anything.

| Depth | Typical change | Planning | Approval | Review |
| --- | --- | --- | --- | --- |
| Light | Copy, logs, docs, tests, a behaviour-neutral refactor | None | None | The person reviewing the PR |
| Standard | A bounded behaviour change in one area | Inline | None | `reviewer` agent, then a person |
| Deep | Amounts, rounding, tax, tips, payment states, auth, stored data | Written plan from `payments-specialist` | A person approves the plan | `reviewer` agent (Spec and Standards), then a person |

When unsure, pick the deeper tier or ask.

## 2. Load the right context

Agents read `AGENTS.md` first. It's short on purpose: commands, a map, the words that matter and the boundaries. Domain detail lives in skills, which the agent loads only for the area it touches. That keeps the context small and the rules specific.

## 3. Build with proof

- Tests sit at the seam: the public function a caller uses.
- Amounts in tests are exact minor units, including a half-cent case where rounding matters.
- The agent pastes the commands it ran and their output.

## 4. Report honestly

Every summary labels its claims:

- **test-verified:** a test that ran covers it;
- **source-verified:** confirmed by reading the code, not run;
- **unverified:** an assumption, or something only a device or backend could prove.

## 5. Keep the setup true

- Each skill has a "Verified against the code on <date>" stamp. A change that makes a skill wrong updates it in the same pull request.
- `scripts/check_skills.py` runs in CI. It fails when a skill points at a missing file, when `AGENTS.md` doesn't list a skill, or when an adapter stops pointing at `AGENTS.md`.
- Skill evals check that each description still makes the agent load the skill. See [`evals/README.md`](../evals/README.md).

## Example prompts

```text
Light:    Fix the typo in the TipTooLargeException message.
Standard: Add a 25% tip preset for venues that ask for it.
Deep:     Venues in one region want tips rounded down to the cent. Plan the change.
Analysis: Without editing anything, list the riskiest rules in adjustments.dart and how they are tested.
```
