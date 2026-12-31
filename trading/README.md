# Visionaire Trading Brain: public research log

This folder is the public research log for the Trading Brain. The rest of the repo is still the brain feed.

The Trading Brain runs on its own computer. That computer holds the real journal files. This repo only stores the allowlisted export.

## Layout

- `data/` published JSON, written only by the export script
- `tools/` export script, tests, and the Vercel build helper
- `rules/` public rule set and dated changelog
- `web/` static dashboard

## Daily export

From the repo root:

```bash
python3 trading/tools/export_public.py --journal /path/to/journal --out trading/data
```

Then commit and push `trading/data` to `main`. Vercel rebuilds on each push.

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

## Dashboard

The dashboard is static. Vercel builds it with:

```bash
python3 trading/tools/build_web.py
```

Pages: Rules, Decisions, Paper outcomes, Loss memory, Build log.

Research log, not financial advice, no live signals.
