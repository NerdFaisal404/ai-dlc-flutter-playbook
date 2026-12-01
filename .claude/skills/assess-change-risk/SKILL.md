---
name: assess-change-risk
description: Decide whether a requested code change is Light, Standard or Deep before editing, based on behaviour and blast radius. Use when starting any request to change code in this repo, or when unsure how much planning, approval and review a change needs.
---

# Assess change risk

Verified against the code on 2026-12-01.

Answer these in order. The first "yes" sets the depth.

1. Can the change alter an amount charged, tipped, taxed or refunded, a payment state, auth, or stored data or its format? **Deep.**
2. Does it change behaviour that a user or another module can observe? **Standard.**
3. Otherwise (copy, logs, docs, tests, a refactor with identical behaviour): **Light.**

Then:

- State the depth and a one-line reason before you edit.
- Deep: write a plan (what changes, what could break, how you'll verify it), then stop and wait for approval.
- Standard: load the area's skill, keep the diff to one area, add tests at the seam.
- Light: make the smallest correct diff and run the narrow check.

## Examples

| Request | Depth | Why |
| --- | --- | --- |
| Fix a typo in a tip error message | Light | No behaviour change |
| Add a 25% tip preset | Standard | Observable, but the calculation is unchanged |
| Round tips down instead of half up | Deep | Changes what guests pay |
| Rename `Order.subtotal` | Standard | Observable API change, no money change |
| Allow refunds before capture | Deep | Payment state machine |

Folder names don't decide depth. A one-line change in `app/lib/src/money.dart` can be Deep, and a large test-only change is Light.
