---
name: money-and-orders
description: How AcmePOS represents money and totals an order (subtotal, tax, comped items, rounding, currency). Use when a change touches Money, LineItem, Order, tax, rounding, currency or order totals.
---

# Money and orders

Verified against the code on 2026-12-01.

## How it works today

- `Money` (`app/lib/src/money.dart`) holds integer minor units (cents) and a currency code. Nothing in the money path uses `double`.
- `Money.percent` takes basis points (1800 = 18%) and rounds half up to the minor unit. It refuses negative rates and negative amounts.
- Adding or comparing two currencies throws. Convert before you add, never inside `Money`.
- `Order` (`app/lib/src/order.dart`) totals as: subtotal = sum of line totals, tax = subtotal x tax rate, total = subtotal + tax. Tax is calculated once on the subtotal, not per line.
- A comped `LineItem` totals to zero, so it adds nothing to the subtotal or the tax. A comp changes the order, not the payment: see the `payment-adjustments` skill.

## Rules

- Every new amount is `Money`. Every new percentage is integer basis points.
- Changing rounding, the tax base or the order of operations is Deep: totals move by a cent and reconciliation breaks.
- Add tests to `app/test/money_test.dart` or `app/test/order_test.dart` with exact expected minor units, including a half-cent case.

## Pitfalls

- Tax per line, then summed, can differ by a cent from tax on the subtotal. AcmePOS taxes the subtotal.
- `Money(0)` and `Money.zero()` are equal only when the currency matches.
