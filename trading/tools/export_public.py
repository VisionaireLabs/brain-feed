#!/usr/bin/env python3
"""Export a public research log from the Trading Brain journal.

Reads journal/*.jsonl, writes allowlisted JSON under --out.
Fails closed: malformed input publishes nothing and exits non-zero.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BRISBANE = timezone(timedelta(hours=10))
MIN_AGE = timedelta(hours=24)

SKIP_FIELDS = (
    "date",
    "hour",
    "symbol",
    "mint",
    "price_at_decision",
    "reason",
    "skipped_by",
    "status",
    "score",
    "move_24h_pct",
)
OUTCOME_FIELDS = (
    "date",
    "hour",
    "symbol",
    "mint",
    "status",
    "outcome",
    "move_pct",
    "best_pct",
    "worst_pct",
    "days",
)
LOSS_FIELDS = (
    "date",
    "hour",
    "symbol",
    "mint",
    "pattern",
    "source",
    "lesson",
    "move_pct",
)

TIME_RE = re.compile(
    r"^(?P<dt>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?)"
    r"(?P<tz>[+-]\d{2}:\d{2})"
    r"(?:\s+\([^)]+\))?$"
)
WALLET_RE = re.compile(r"\b[1-9A-HJ-NP-Za-km-z]{32,44}\b")
TOKEN_RE = re.compile("VIS" + "IONAIRE", re.IGNORECASE)
CLAUSE_SPLIT_RE = re.compile(r"(?<=[.!;])\s+")
FORBIDDEN_CLAUSE_RE = re.compile(
    r"("
    r"\bcaps\b|"
    r"caps unset|"
    r"guardrails?|"
    r"\blimits?\b|"
    r"paper ladder|"
    r"ladder\s*\d+\s*/\s*\d+|"
    r"wallet balance|"
    r"\bbalances?\b"
    r")",
    re.IGNORECASE,
)
SKIP_STATUSES = {"skip", "flagged"}
GRADES = {None, "good no", "missed", "would have won", "would have lost"}
OUTCOMES = {"hit target", "hit stop", "open", "unknown"}


class ExportError(Exception):
    """Malformed input or a publish-time safety check failed."""


def parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc)
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ExportError(f"invalid --now: {value}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=BRISBANE)
    return parsed


def parse_time(value: Any) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ExportError("missing or invalid time")
    match = TIME_RE.match(value.strip())
    if not match:
        raise ExportError(f"unparseable time: {value}")
    try:
        parsed = datetime.fromisoformat(match.group("dt") + match.group("tz"))
    except ValueError as exc:
        raise ExportError(f"unparseable time: {value}") from exc
    return parsed


def brisbane_parts(moment: datetime) -> tuple[str, str]:
    local = moment.astimezone(BRISBANE)
    return local.strftime("%Y-%m-%d"), local.strftime("%H:%M")


def is_old_enough(moment: datetime, now: datetime) -> bool:
    return now - moment >= MIN_AGE


def mentions_blocked_token(*values: Any) -> bool:
    for value in values:
        if isinstance(value, str) and TOKEN_RE.search(value):
            return True
    return False


def contains_wallet(text: str) -> bool:
    return bool(WALLET_RE.search(text))


def sanitize_public_text(text: Any) -> str:
    if text is None:
        return ""
    if not isinstance(text, str):
        raise ExportError("expected text field")
    kept: list[str] = []
    for clause in CLAUSE_SPLIT_RE.split(text.strip()):
        piece = clause.strip()
        if not piece:
            continue
        if FORBIDDEN_CLAUSE_RE.search(piece):
            continue
        kept.append(piece)
    cleaned = " ".join(kept).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def require_str(row: dict[str, Any], key: str) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ExportError(f"missing or invalid {key}")
    return value.strip()


def optional_number(row: dict[str, Any], key: str) -> float | int | None:
    if key not in row or row[key] is None:
        return None
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ExportError(f"invalid {key}")
    return value


def require_number(row: dict[str, Any], key: str) -> float | int:
    value = optional_number(row, key)
    if value is None:
        raise ExportError(f"missing or invalid {key}")
    return value


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise ExportError(f"missing journal file: {path.name}")
    rows: list[dict[str, Any]] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ExportError(f"cannot read {path.name}") from exc
    for line_no, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ExportError(f"malformed JSON in {path.name} line {line_no}") from exc
        if not isinstance(parsed, dict):
            raise ExportError(f"expected object in {path.name} line {line_no}")
        rows.append(parsed)
    return rows


def public_skip(row: dict[str, Any], now: datetime) -> dict[str, Any] | None:
    moment = parse_time(row.get("time"))
    symbol = require_str(row, "symbol")
    mint = require_str(row, "mint")
    reason_raw = row.get("reason")
    if not isinstance(reason_raw, str):
        raise ExportError("missing or invalid reason")
    skipped_by = require_str(row, "skipped_by")
    status = require_str(row, "status")
    if status not in SKIP_STATUSES:
        raise ExportError(f"invalid status: {status}")
    price = require_number(row, "price_at_decision")
    score = row.get("score", None)
    if score not in GRADES:
        raise ExportError(f"invalid score: {score}")
    move = optional_number(row, "move_24h_pct")

    if mentions_blocked_token(symbol, reason_raw, skipped_by):
        return None
    if not is_old_enough(moment, now):
        return None

    reason = sanitize_public_text(reason_raw)
    if not reason or contains_wallet(reason) or FORBIDDEN_CLAUSE_RE.search(reason):
        return None

    date, hour = brisbane_parts(moment)
    return {
        "date": date,
        "hour": hour,
        "symbol": symbol,
        "mint": mint,
        "price_at_decision": price,
        "reason": reason,
        "skipped_by": skipped_by,
        "status": status,
        "score": score,
        "move_24h_pct": move,
    }


def public_outcome(row: dict[str, Any], now: datetime) -> dict[str, Any] | None:
    moment = parse_time(row.get("time"))
    symbol = require_str(row, "symbol")
    mint = require_str(row, "mint")
    status = row.get("kind", row.get("status"))
    if not isinstance(status, str) or status not in SKIP_STATUSES:
        raise ExportError("missing or invalid outcome kind")
    outcome = require_str(row, "outcome")
    if outcome not in OUTCOMES:
        raise ExportError(f"invalid outcome: {outcome}")
    # The tracker omits all measurements only for open entries without closed candles.
    # Publish null rather than inventing a move; every other shape stays strictly validated.
    measurements = ("move_pct", "best_pct", "worst_pct", "days")
    if (
        outcome == "open"
        and row.get("note") == "no closed candles yet"
        and not any(key in row for key in measurements)
    ):
        move = best = worst = days = None
    else:
        move = require_number(row, "move_pct")
        best = require_number(row, "best_pct")
        worst = require_number(row, "worst_pct")
        days = require_number(row, "days")

    if mentions_blocked_token(symbol, row.get("note"), row.get("reason")):
        return None
    if not is_old_enough(moment, now):
        return None

    date, hour = brisbane_parts(moment)
    return {
        "date": date,
        "hour": hour,
        "symbol": symbol,
        "mint": mint,
        "status": status,
        "outcome": outcome,
        "move_pct": move,
        "best_pct": best,
        "worst_pct": worst,
        "days": days,
    }


def loss_move(row: dict[str, Any]) -> float | int | None:
    if "move_pct" in row:
        return optional_number(row, "move_pct")
    result = row.get("result")
    if result is None:
        return None
    if not isinstance(result, dict):
        raise ExportError("invalid result")
    return optional_number(result, "move_pct")


def public_loss(row: dict[str, Any], now: datetime) -> dict[str, Any] | None:
    moment = parse_time(row.get("time"))
    symbol = require_str(row, "symbol")
    mint = require_str(row, "mint")
    pattern = require_str(row, "pattern")
    source = require_str(row, "source")
    lesson_raw = row.get("lesson")
    if not isinstance(lesson_raw, str):
        raise ExportError("missing or invalid lesson")
    move = loss_move(row)

    if mentions_blocked_token(symbol, lesson_raw, pattern, source):
        return None
    if not is_old_enough(moment, now):
        return None

    lesson = sanitize_public_text(lesson_raw)
    if not lesson or contains_wallet(lesson) or FORBIDDEN_CLAUSE_RE.search(lesson):
        return None

    date, hour = brisbane_parts(moment)
    return {
        "date": date,
        "hour": hour,
        "symbol": symbol,
        "mint": mint,
        "pattern": pattern,
        "source": source,
        "lesson": lesson,
        "move_pct": move,
    }


def assert_public_payload(payload: dict[str, list[dict[str, Any]]]) -> None:
    expected = {
        "skips": set(SKIP_FIELDS),
        "outcomes": set(OUTCOME_FIELDS),
        "losses": set(LOSS_FIELDS),
    }
    blob = json.dumps(payload)
    if TOKEN_RE.search(blob):
        raise ExportError("blocked token leaked into public payload")
    if "net_usd" in blob:
        raise ExportError("net_usd leaked into public payload")
    for name, rows in payload.items():
        for row in rows:
            if set(row) != expected[name]:
                raise ExportError(f"non-allowlisted fields in {name}")
            for key, value in row.items():
                if key == "mint":
                    continue
                if isinstance(value, str) and contains_wallet(value):
                    raise ExportError("wallet-looking address leaked into public payload")
                if isinstance(value, str) and FORBIDDEN_CLAUSE_RE.search(value):
                    raise ExportError("private clause leaked into public payload")


def build_payload(journal: Path, now: datetime) -> dict[str, list[dict[str, Any]]]:
    skips_in = read_jsonl(journal / "skips.jsonl")
    outcomes_in = read_jsonl(journal / "outcomes.jsonl")
    losses_in = read_jsonl(journal / "losses.jsonl")

    skips = [row for row in (public_skip(item, now) for item in skips_in) if row]
    outcomes = [row for row in (public_outcome(item, now) for item in outcomes_in) if row]
    losses = [row for row in (public_loss(item, now) for item in losses_in) if row]
    payload = {"skips": skips, "outcomes": outcomes, "losses": losses}
    assert_public_payload(payload)
    return payload


def write_payload(out: Path, payload: dict[str, list[dict[str, Any]]]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp_path = Path(tmp)
        files = {
            "skips.json": payload["skips"],
            "outcomes.json": payload["outcomes"],
            "losses.json": payload["losses"],
        }
        for name, rows in files.items():
            (tmp_path / name).write_text(
                json.dumps(rows, indent=1, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        for name in files:
            (tmp_path / name).replace(out / name)


def export(journal: Path, out: Path, now: datetime) -> None:
    payload = build_payload(journal, now)
    write_payload(out, payload)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the public trading research log")
    parser.add_argument("--journal", required=True, help="Journal directory with jsonl files")
    parser.add_argument("--out", required=True, help="Output directory for public JSON")
    parser.add_argument("--now", default=None, help="Override current time (ISO-8601)")
    args = parser.parse_args(argv)
    try:
        export(Path(args.journal), Path(args.out), parse_now(args.now))
    except ExportError as exc:
        print(f"export failed: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # fail closed on unexpected errors too
        print(f"export failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
