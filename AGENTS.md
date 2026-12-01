# AcmePOS: guide for coding agents

<!-- Tool-neutral: Claude Code, Cursor and Codex all read this file. Keep it under 150 lines.
     Tool-specific setup lives only in "Tool adapters". Change it by pull request. -->

AcmePOS is a fictional point-of-sale app. Its money, order, tip and payment rules live in `app/`,
a pure-Dart package. This repo shows how agents should work on code that can move money.

## Commands

| Task | Command |
| --- | --- |
| Install | `cd app && dart pub get` |
| Analyze | `cd app && dart analyze` |
| All tests | `cd app && dart test` |
| One test file | `cd app && dart test test/tips_test.dart` |
| Check the agent setup | `python3 scripts/check_skills.py` |
| Eval harness unit tests | `python3 -m pytest evals/tests -q` |
| Live skill evals (needs Claude Code) | `python3 -u evals/run_evals.py --skill tips --trials 1` |

## Done means

1. Analyze and tests pass for everything you touched. Paste the output.
2. New or changed behaviour has a test at its seam: the public function, not a private helper.
3. Your summary states the depth you chose and labels each claim as test-verified,
   source-verified or unverified.

## Depth: classify before you edit

Load the `assess-change-risk` skill, then pick one:

- **Light.** Copy, logs, docs, tests, or a refactor with identical behaviour. Work inline, smallest
  correct diff, run the narrow check.
- **Standard.** A bounded behaviour change in one area. Load that area's skill, add focused tests,
  run one `reviewer` pass.
- **Deep.** Anything that can change an amount charged, tipped, taxed or refunded; a payment state;
  auth; stored data or its format. Use the `payments-specialist` agent: plan, wait for a person to
  approve, then build. Run the `reviewer` agent before asking for human review.

Classify by behaviour and blast radius, never by folder name. If you're torn between two depths,
take the deeper one or ask.

## Map

| Path | Holds |
| --- | --- |
| `app/lib/src/money.dart` | `Money` in integer minor units, half-up rounding, currency checks |
| `app/lib/src/order.dart` | `LineItem`, comps, `Order` subtotal, tax and total |
| `app/lib/src/tips.dart` | `TipCalculator`: presets, tip base, cap |
| `app/lib/src/adjustments.dart` | `Payment` states, capture, settle, void, refund |
| `app/test/` | One test file per source file |
| `.claude/skills/` | Domain and discipline skills (canonical for every tool) |
| `.claude/agents/` | Specialist and reviewer agents |
| `evals/` | Skill trigger evals and their harness |
| `scripts/check_skills.py` | CI check that skills still match the code |

## Skills

Read the matching skill before you change its area. Each skill's description says when to load it.

- `money-and-orders`: `Money`, rounding, currency, order totals, tax, comped items
- `tips`: presets, tip base, custom tips, the cap
- `payment-adjustments`: payment states, void, refund, comp
- `assess-change-risk`: choosing Light, Standard or Deep

Every skill carries a "Verified against the code on <date>" stamp. If your change makes a skill
wrong, fix the skill and its date in the same pull request. CI fails when a skill points at a file
that no longer exists.

## Words that matter

- **Void** cancels a payment before settlement. **Refund** returns captured money and can be
  partial. **Comp** gives an item away. They are three different workflows.
- Tips are calculated on the subtotal unless a venue chooses the total.
- Money is integer minor units. Never use `double` for money.
- If a ticket uses one of these words differently, point it out instead of guessing.

## Boundaries

**Always:** classify depth first; read the skill for the area; add or update tests at the seam;
ask instead of guessing an API, path or business rule.

**Ask first:** any Deep change; adding a dependency; changing CI; editing skills, agents or evals
beyond the freshness rule; deleting or moving files.

**Never:** commit secrets, real card numbers or customer data; weaken, skip or delete a test to make
it pass; push to `main` or merge without a person's review.

## Pull requests

Fill in `.github/pull_request_template.md`: what and why, depth, proof it works, whether an agent
helped and which one, and the one or two places a reviewer should look hardest.

## Tool adapters

Adapters only point here. They hold no rules of their own.

| Tool | Reads | Skills | Agents |
| --- | --- | --- | --- |
| Claude Code | `CLAUDE.md`, which imports this file | `.claude/skills/` (native) | `.claude/agents/` (native) |
| Cursor | this file and `.cursor/rules/ai-dlc.mdc` | read `.claude/skills/` | read `.claude/agents/` |
| Codex | this file | read `.claude/skills/` | read `.claude/agents/` |
