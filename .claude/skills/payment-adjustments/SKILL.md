---
name: payment-adjustments
description: Payment states and the three different ways to take money off a bill in AcmePOS (void, refund and comp). Use when a change touches capture, settlement, voids, refunds, partial refunds, comps or the Payment state machine.
---

# Payment adjustments

Verified against the code on 2026-12-01.

## Three different workflows

| | What it does | When | Does money move? |
| --- | --- | --- | --- |
| Void | Cancels the whole payment | Before settlement | No. The funds never left the card |
| Refund | Returns captured money, full or partial | After capture | Yes, back to the card |
| Comp | Gives an item away on the order | Before payment | No. The item totals to zero |

If a ticket says "refund" for a payment that hasn't settled, say so and ask whether a void is meant. Don't guess.

## State machine

`authorized -> captured -> settled`, and `authorized` or `captured` -> `voided`. `PaymentAdjustments` in `app/lib/src/adjustments.dart` implements every transition. Each call returns a new `Payment`; nothing mutates.

## Rules

- A refund never exceeds `Payment.refundable` (captured amount minus earlier refunds).
- A payment that has a refund on it can't be voided.
- Every change here is Deep: plan first, get approval, use the `payments-specialist` agent.
- Tests live in `app/test/adjustments_test.dart`. For each rule you touch, cover the allowed transition and the refused one.

## Pitfalls

- `void` is a Dart keyword, so the method is `voidPayment`.
- Track refunds on the payment (`refunded`). Don't recompute them from the order, because the order can change after payment.
