---
name: tips
description: How AcmePOS calculates tip presets, custom tips and the tip cap, and what the tip is based on. Use when a change touches tipping, gratuity, tip presets or percentages, the tip base (subtotal or total) or the tip cap.
---

# Tips

Verified against the code on 2026-12-01.

## How it works today

- `TipCalculator` (`app/lib/src/tips.dart`) is configured per venue: presets in basis points (15%, 18% and 20% by default), a tip base and a cap (50% of the base by default).
- The tip base is the subtotal by default, so tax is never tipped. A venue can choose `TipBase.total`.
- Presets use `Money.percent`, which rounds half up to the cent.
- A custom tip must be zero or more and no higher than the cap. Over the cap throws `TipTooLargeException`, so the UI can ask the guest to confirm with staff.

## Rules

- Changing the base, the rounding or the cap changes what guests pay: Deep.
- Adding or reordering presets is Standard when the calculation stays the same.
- Tests live in `app/test/tips_test.dart`. Assert exact minor units.

## Pitfalls

- 18% of 12.25 is 2.205, which rounds to 2.21, not 2.20.
- Giving a tip back is a refund (`payment-adjustments` skill), never a negative tip.
