# Visionaire Trading Brain: public research log

This folder is the public research log for the Trading Brain. The rest of the repo is still the brain feed.

The Trading Brain runs on its own computer. That computer holds the real journal files. This repo only stores the allowlisted export.

Live at: **https://brain.visionaire.live/trading**

GitHub Pages publishes this folder from `main` as static files. The page reads `data/` from a relative path.

## Layout

- `data/` published JSON, written only by the export script
- `tools/` export script and tests
- `rules/` public rule set and dated changelog
- `index.html` static dashboard

## Daily export

From the repo root:

```bash
python3 trading/tools/export_public.py --journal /path/to/journal --out trading/data
```

Then commit and push `trading/data` to `main`. GitHub Pages rebuilds from `main`.

The export:

- publishes only allowlisted fields
- keeps date and hour in Brisbane time
- strips reason clauses about caps, guardrails, limits, the paper ladder, or a wallet balance
- publishes a row only after it is 24 hours old
- drops rows whose symbol or reason mentions the blocked token
- fails closed on malformed input

## Tests

```bash
python3 trading/tools/tests/test_export_public.py
```

Pages: Rules, Decisions, Paper outcomes, Loss memory, Build log.

Research log, not financial advice, no live signals.
