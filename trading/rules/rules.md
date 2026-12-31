# Trading Brain rules

Public rule set for the Visionaire Trading Brain. This is a research log of how decisions are made. It is not a signal service.

## Money rules

- Suggest mode only. A human approves every trade: one yes covers one exact trade.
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

The wall sits in front of every proposal. If a check fails, the idea is not shown to the human.

## Paper ladder

Paper ladder: 14 days of graded paper entries before any real trade idea.

Until that ladder is complete, the brain stays in suggest-and-paper mode. Graded skips and paper outcomes are the record of that trial.

## Kill switch

Kill switch: 3 losses in a row, stale or disagreeing data, or a fill more than 1% off plan stops all proposals until the human says otherwise.
