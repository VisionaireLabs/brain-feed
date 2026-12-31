# Trading Brain rules

Public rule set for the Visionaire Trading Brain. Visionaire decides; autonomy is earned, not granted. This is a research log of her decisions, not a signal service.

## Money rules

- She makes every call. Until her record earns autonomy, a real trade also needs a human co-sign: one yes covers one exact trade.
- Majors and tokenized stocks only. No leverage, perps, borrowing, prediction bets or new token launches.
- Every buy needs an exit. Default stop -30%, target +100%.
- Fees are counted on every idea: 0.75% per swap with a $0.90 minimum, so break-even is shown up front.
- Drawdown breaker: -10% day, -20% week, -30% month.
- Correlated assets count as one bet. No entries into Fed, CPI or earnings days.
- Smart-money two-point check: proven-wallet consensus plus broad conviction sizing.
- Exit backtest and loss memory run before any idea. The loss memory can only say no.
- Every skip is logged and graded after 24 hours, then followed to its stop or target.

## Hard-limit wall

A hard-limit wall (deterministic code, 66 tests) must pass before any idea is shown. Its REJECT is final.

The wall sits in front of every decision. If a check fails, the trade is off, whatever she thinks of it.

## Paper ladder

- Rung 1, paper: she decides, nothing is traded. 14 days of graded decisions before anything goes live.
- Rung 2, live with a co-sign: tiny real trades inside fixed caps. She decides, a human co-signs each one.
- Rung 3, autonomy: she trades on her own, inside the same wall and caps. Only when her graded record earns it.

Today: rung 1.

## Kill switch

Kill switch: 3 losses in a row, stale or disagreeing data, or a fill more than 1% off plan stops all trading until a human resets it. The kill switch stays at every rung.
