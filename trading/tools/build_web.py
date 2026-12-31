#!/usr/bin/env python3
"""Copy the static dashboard and published JSON into trading/dist for Vercel."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DATA = ROOT / "data"
RULES = ROOT / "rules"
DIST = ROOT / "dist"


def main() -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(WEB, DIST)
    data_out = DIST / "data"
    data_out.mkdir(exist_ok=True)
    for name in ("skips.json", "outcomes.json", "losses.json"):
        src = DATA / name
        if not src.is_file():
            raise SystemExit(f"missing published file: {src}")
        shutil.copy2(src, data_out / name)
    rules_out = DIST / "rules"
    rules_out.mkdir(exist_ok=True)
    for name in ("rules.md", "changelog.md"):
        shutil.copy2(RULES / name, rules_out / name)


if __name__ == "__main__":
    main()
