#!/usr/bin/env python3
"""Tests for the public research-log export."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "export_public.py"
SAMPLE = ROOT / "fixtures" / "sample"

# Frozen clock: every sample row is at least 24 hours old.
NOW_ALL_OLD = "2027-01-02T00:00:00+10:00"
# Sample "today": Dec 31 12:51 Brisbane. Rows younger than 24h must stay unpublished.
NOW_SAMPLE_DAY = "2026-12-31T12:51:00+10:00"

SKIP_FIELDS = {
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
}
OUTCOME_FIELDS = {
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
}
LOSS_FIELDS = {
    "date",
    "hour",
    "symbol",
    "mint",
    "pattern",
    "source",
    "lesson",
    "move_pct",
}

FORBIDDEN_KEYS = {
    "time",
    "kind",
    "entry",
    "stop_pct",
    "target_pct",
    "graded_at",
    "price_at_grade",
    "record_id",
    "token_facts",
    "entry_reason",
    "result",
    "net_usd",
    "wallet",
    "balance",
    "note",
    "data_gap_hours",
}

PLANTED_WALLET = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
TOKEN_WORD = "VIS" + "IONAIRE"


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def load_sample_arrays() -> tuple[list[dict], list[dict], list[dict]]:
    skips = json.loads((SAMPLE / "skips.json").read_text(encoding="utf-8"))
    outcomes = json.loads((SAMPLE / "outcomes.json").read_text(encoding="utf-8"))
    losses = json.loads((SAMPLE / "losses.json").read_text(encoding="utf-8"))
    return skips, outcomes, losses


def layout_journal(journal: Path, skips, outcomes, losses) -> None:
    journal.mkdir(parents=True, exist_ok=True)
    write_jsonl(journal / "skips.jsonl", skips)
    write_jsonl(journal / "outcomes.jsonl", outcomes)
    write_jsonl(journal / "losses.jsonl", losses)


def run_export(journal: Path, out: Path, now: str, extra: list[str] | None = None):
    cmd = [
        sys.executable,
        str(EXPORT),
        "--journal",
        str(journal),
        "--out",
        str(out),
        "--now",
        now,
    ]
    if extra:
        cmd.extend(extra)
    return subprocess.run(cmd, capture_output=True, text=True)


def read_published(out: Path) -> dict[str, list]:
    return {
        "skips": json.loads((out / "skips.json").read_text(encoding="utf-8")),
        "outcomes": json.loads((out / "outcomes.json").read_text(encoding="utf-8")),
        "losses": json.loads((out / "losses.json").read_text(encoding="utf-8")),
    }


def dump_all(published: dict) -> str:
    return json.dumps(published)


class ExportPublicTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.journal = self.base / "journal"
        self.out = self.base / "data"
        self.out.mkdir()
        (self.out / "skips.json").write_text("KEEP\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _sample_journal(self) -> None:
        layout_journal(self.journal, *load_sample_arrays())

    def test_sample_export_publishes_only_allowlisted_fields(self) -> None:
        self._sample_journal()
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        published = read_published(self.out)
        self.assertEqual(len(published["skips"]), 7)
        self.assertEqual(len(published["outcomes"]), 4)
        self.assertEqual(len(published["losses"]), 11)
        for row in published["skips"]:
            self.assertEqual(set(row), SKIP_FIELDS)
        for row in published["outcomes"]:
            self.assertEqual(set(row), OUTCOME_FIELDS)
        for row in published["losses"]:
            self.assertEqual(set(row), LOSS_FIELDS)
        blob = dump_all(published)
        for key in FORBIDDEN_KEYS:
            self.assertNotIn(f'"{key}"', blob)
        first = published["skips"][0]
        self.assertEqual(first["date"], "2026-12-30")
        self.assertEqual(first["hour"], "08:55")
        self.assertEqual(first["symbol"], "ZEC")
        self.assertEqual(first["score"], "missed")
        self.assertEqual(first["move_24h_pct"], 12.93)
        self.assertIn("large-cap pool", published["skips"][1]["reason"])
        self.assertEqual(published["outcomes"][0]["status"], "skip")
        self.assertEqual(published["losses"][0]["source"], "kol_paper")
        self.assertEqual(published["losses"][0]["pattern"], "small_cap_new_coin")
        self.assertNotIn("L-0001", blob)

    def test_planted_wallet_looking_address_in_reason_does_not_get_through(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        skips[0] = dict(skips[0])
        skips[0]["reason"] = skips[0]["reason"] + f" Wallet {PLANTED_WALLET} noted."
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        blob = dump_all(read_published(self.out))
        self.assertNotIn(PLANTED_WALLET, blob)

    def test_planted_caps_unset_clause_is_removed(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        skips[0] = dict(skips[0])
        skips[0]["reason"] = skips[0]["reason"] + " Caps unset."
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        published = read_published(self.out)
        blob = dump_all(published)
        self.assertNotIn("Caps unset", blob)
        self.assertNotIn("caps unset", blob.lower())
        self.assertTrue(published["skips"][0]["reason"].startswith("24h tracked-wallet flow"))

    def test_planted_ladder_clause_is_removed(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        skips[1] = dict(skips[1])
        skips[1]["reason"] = skips[1]["reason"] + " ladder 0/14."
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        blob = dump_all(read_published(self.out)).lower()
        self.assertNotIn("ladder 0/14", blob)
        self.assertNotIn("paper ladder", blob)

    def test_guardrail_and_limit_and_wallet_balance_clauses_are_removed(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        skips[0] = dict(skips[0])
        skips[0]["reason"] = (
            "Flow is thin. Guardrails blocked a size. Daily limits hit. "
            "Wallet balance is low. Sellers still dominate."
        )
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        reason = read_published(self.out)["skips"][0]["reason"].lower()
        self.assertNotIn("guardrail", reason)
        self.assertNotIn("limit", reason)
        self.assertNotIn("wallet balance", reason)
        self.assertIn("flow is thin", reason)
        self.assertIn("sellers still dominate", reason)

    def test_planted_net_usd_field_does_not_get_through(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        losses[0] = dict(losses[0])
        losses[0]["net_usd"] = -42.5
        losses[0]["result"] = {"move_pct": -30.0, "net_usd": -42.5}
        skips[0] = dict(skips[0])
        skips[0]["net_usd"] = 12.0
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        blob = dump_all(read_published(self.out))
        self.assertNotIn("net_usd", blob)
        self.assertNotIn("-42.5", blob)

    def test_planted_token_row_is_dropped(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        planted = dict(skips[0])
        planted["symbol"] = TOKEN_WORD
        planted["reason"] = "Would consider this setup."
        skips.append(planted)
        planted_reason = dict(skips[1])
        planted_reason["symbol"] = "FAKE"
        planted_reason["reason"] = f"Mentions ${TOKEN_WORD} in the reason."
        skips.append(planted_reason)
        outcomes.append(
            {
                "time": "2026-12-30T08:55+10:00 (Brisbane)",
                "symbol": TOKEN_WORD.lower(),
                "mint": "A7bdiYdS5GjqGFtxf17ppRHtDKPkkRqbKtR27dxvQXaS",
                "kind": "skip",
                "outcome": "open",
                "move_pct": 1.0,
                "days": 1.0,
                "best_pct": 1.0,
                "worst_pct": 0.0,
            }
        )
        losses.append(
            {
                "record_id": "L-9999",
                "source": "kol_paper",
                "time": "2026-12-27T23:15:04+10:00",
                "symbol": "OK",
                "mint": "JE95cYypF2VBqmM9ufgSQvFLTpWjMK5k2vFkb55Vpump",
                "pattern": "small_cap_new_coin",
                "lesson": f"Do not discuss {TOKEN_WORD}.",
                "move_pct": -30.0,
            }
        )
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        blob = dump_all(read_published(self.out))
        self.assertNotIn(TOKEN_WORD, blob.upper())
        self.assertNotIn("FAKE", blob)

    def test_row_younger_than_24_hours_does_not_get_through(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        young = dict(skips[0])
        young["time"] = "2026-12-31T12:00+10:00 (Brisbane)"
        young["symbol"] = "YOUNG"
        young["score"] = None
        young["move_24h_pct"] = None
        skips.append(young)
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_SAMPLE_DAY)
        self.assertEqual(result.returncode, 0, result.stderr)
        published = read_published(self.out)
        symbols = [row["symbol"] for row in published["skips"]]
        self.assertNotIn("YOUNG", symbols)
        self.assertIn("ZEC", symbols)
        self.assertIn("NEAR", symbols)
        hours = {(row["symbol"], row["hour"]) for row in published["skips"]}
        self.assertNotIn(("ZEC", "17:50"), hours)
        self.assertNotIn(("BTC", "17:50"), hours)
        self.assertNotIn(("NVDAx", "09:03"), hours)
        outcome_hours = {(row["symbol"], row["hour"]) for row in published["outcomes"]}
        self.assertIn(("ZEC", "08:55"), outcome_hours)
        self.assertNotIn(("ZEC", "17:50"), outcome_hours)
        loss_symbols = [row["symbol"] for row in published["losses"]]
        self.assertIn("RWA", loss_symbols)
        self.assertNotIn("ベル", loss_symbols)

    def test_malformed_jsonl_publishes_nothing_and_exits_nonzero(self) -> None:
        self._sample_journal()
        with (self.journal / "skips.jsonl").open("a", encoding="utf-8") as handle:
            handle.write("{not json\n")
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.out / "skips.json").read_text(encoding="utf-8"), "KEEP\n")
        self.assertFalse((self.out / "outcomes.json").exists())
        self.assertFalse((self.out / "losses.json").exists())

    def test_missing_journal_file_fails_closed(self) -> None:
        self.journal.mkdir()
        write_jsonl(self.journal / "skips.jsonl", [])
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.out / "skips.json").read_text(encoding="utf-8"), "KEEP\n")

    def test_unparseable_time_fails_closed(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        skips[0] = dict(skips[0])
        skips[0]["time"] = "yesterday afternoon"
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.out / "skips.json").read_text(encoding="utf-8"), "KEEP\n")

    def test_extra_private_fields_are_stripped(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        skips[0] = dict(skips[0])
        skips[0]["wallet"] = PLANTED_WALLET
        skips[0]["balance"] = 1000
        skips[0]["graded_at"] = "2026-12-31T09:00+10:00"
        skips[0]["price_at_grade"] = 900.0
        outcomes[0] = dict(outcomes[0])
        outcomes[0]["entry"] = 864.0
        outcomes[0]["stop_pct"] = -30
        outcomes[0]["target_pct"] = 100
        outcomes[0]["note"] = "secret note"
        losses[0] = dict(losses[0])
        losses[0]["token_facts"] = {"holders": 12}
        losses[0]["entry_reason"] = "copied a buy"
        layout_journal(self.journal, skips, outcomes, losses)
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        published = read_published(self.out)
        blob = dump_all(published)
        self.assertNotIn(PLANTED_WALLET, blob)
        self.assertNotIn("secret note", blob)
        self.assertNotIn("copied a buy", blob)
        self.assertNotIn("holders", blob)
        self.assertEqual(set(published["skips"][0]), SKIP_FIELDS)

    def test_cli_requires_journal_and_out(self) -> None:
        result = subprocess.run(
            [sys.executable, str(EXPORT)],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)


    def _no_candles_outcome(self, **changes) -> dict:
        row = {
            "time": "2026-12-30T08:55+10:00 (Brisbane)",
            "symbol": "PENDING",
            "mint": "A7bdiYdS5GjqGFtxf17ppRHtDKPkkRqbKtR27dxvQXaS",
            "kind": "skip",
            "entry": 100.0,
            "stop_pct": 0.3,
            "target_pct": 1.0,
            "outcome": "open",
            "note": "no closed candles yet",
        }
        row.update(changes)
        return row

    def test_open_outcome_without_closed_candles_does_not_block_export(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        layout_journal(self.journal, skips, outcomes, losses)
        baseline = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        before = read_published(self.out)

        pending = self._no_candles_outcome(wallet=PLANTED_WALLET, balance=1000)
        young = self._no_candles_outcome(time="2027-01-01T12:00+10:00", symbol="YOUNG")
        blocked = self._no_candles_outcome(symbol=TOKEN_WORD)
        blocked_reason = self._no_candles_outcome(symbol="BLOCKED", reason=TOKEN_WORD)
        zero = dict(outcomes[0])
        zero.update(symbol="ZERO", move_pct=0, best_pct=0, worst_pct=0, days=0)
        layout_journal(
            self.journal, skips,
            outcomes + [pending, young, blocked, blocked_reason, zero], losses,
        )
        result = run_export(self.journal, self.out, NOW_ALL_OLD)
        self.assertEqual(result.returncode, 0, result.stderr)
        published = read_published(self.out)
        self.assertEqual(published["skips"], before["skips"])
        self.assertEqual(published["losses"], before["losses"])
        self.assertEqual(published["outcomes"][:-2], before["outcomes"])
        self.assertEqual(
            published["outcomes"][-2],
            {
                "date": "2026-12-30",
                "hour": "08:55",
                "symbol": "PENDING",
                "mint": pending["mint"],
                "status": "skip",
                "outcome": "open",
                "move_pct": None,
                "best_pct": None,
                "worst_pct": None,
                "days": None,
            },
        )
        self.assertEqual(published["outcomes"][-1]["symbol"], "ZERO")
        for key in ("move_pct", "best_pct", "worst_pct", "days"):
            self.assertEqual(published["outcomes"][-1][key], 0)

    def test_invalid_outcome_measurements_still_fail_closed(self) -> None:
        skips, outcomes, losses = load_sample_arrays()
        cases = []
        for outcome in ("hit target", "hit stop", "unknown"):
            cases.append(self._no_candles_outcome(outcome=outcome))
        for note in (None, "", "another note", ["no closed candles yet"]):
            cases.append(self._no_candles_outcome(note=note))
        unmarked = self._no_candles_outcome()
        del unmarked["note"]
        cases.append(unmarked)

        for key in ("move_pct", "best_pct", "worst_pct", "days"):
            for value in (None, "bad", True):
                invalid = dict(outcomes[0])
                invalid[key] = value
                cases.append(invalid)
            missing = dict(outcomes[0])
            del missing[key]
            cases.append(missing)
            # A no-candles marker must not excuse partial or contradictory data.
            for value in (None, "bad", 0):
                cases.append(self._no_candles_outcome(**{key: value}))
        cases.append(self._no_candles_outcome(kind="invalid"))
        cases.append(self._no_candles_outcome(time="yesterday"))
        cases.append(self._no_candles_outcome(symbol=PLANTED_WALLET))

        for case in cases:
            with self.subTest(case=case):
                layout_journal(self.journal, skips, outcomes + [case], losses)
                result = run_export(self.journal, self.out, NOW_ALL_OLD)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual((self.out / "skips.json").read_text(encoding="utf-8"), "KEEP\n")
                self.assertFalse((self.out / "outcomes.json").exists())
                self.assertFalse((self.out / "losses.json").exists())

if __name__ == "__main__":
    unittest.main()
