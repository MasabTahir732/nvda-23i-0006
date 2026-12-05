"""Fabricated OHLCV checks. These are not instructor data or quality results."""

import copy
import hashlib
import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.data import (InvalidData, canonical_snapshot, feature_rows, load_csv,
                      snapshot_sha256, training_examples, validate_bars)


def synthetic_bars(count=45):
    bars = []
    day = date(2025, 1, 1)
    while len(bars) < count:
        if day.weekday() < 5:
            close = 100 + len(bars) % 7
            bars.append(dict(date=day.isoformat(), open=close, high=close + 1,
                             low=close - 1, close=close, volume=100 + len(bars)))
        day += timedelta(days=1)
    return bars


class DataTests(unittest.TestCase):
    def test_valid_and_weekend_gaps(self):
        bars = synthetic_bars()
        self.assertEqual(validate_bars(bars), bars)

    def test_invalid_data_is_rejected_not_repaired(self):
        bad_values = [("close", None), ("close", float("nan")),
                      ("high", float("inf")), ("open", True), ("low", -1),
                      ("high", 1), ("volume", -1), ("volume", 1.5),
                      ("volume", "10"), ("date", "2025-02-30"),
                      ("date", "20250101")]
        for field, value in bad_values:
            with self.subTest(field=field, value=value):
                bars = synthetic_bars()
                bars[0][field] = value
                with self.assertRaises(InvalidData):
                    validate_bars(bars)

    def test_duplicate_and_reversed_dates(self):
        bars = synthetic_bars()
        for invalid in (bars[::-1], bars + [bars[-1]]):
            with self.assertRaises(InvalidData):
                validate_bars(invalid)

    def test_empty_and_missing_fields(self):
        for bars in ([], [{}], None):
            with self.assertRaises(InvalidData):
                validate_bars(bars)

    def test_zero_volume_allowed_and_features_finite(self):
        bars = synthetic_bars()
        for bar in bars:
            bar["volume"] = 0
        self.assertEqual(feature_rows(bars)[-1]["features"]["volume_ratio_20"], 0)

    def test_features_are_invariant_to_future_data(self):
        bars = synthetic_bars()
        prefix = copy.deepcopy(bars[:30])
        features = feature_rows(prefix)
        self.assertEqual(features, feature_rows(bars)[:len(features)])
        for bar in bars[30:]:
            for field in ("open", "high", "low", "close"):
                bar[field] *= 10
        self.assertEqual(features, feature_rows(bars)[:len(features)])

    def test_last_row_is_unlabeled_and_targets_are_next_sessions(self):
        bars = synthetic_bars()
        examples = training_examples(bars)
        self.assertEqual(len(examples), len(bars) - 21)
        self.assertEqual(feature_rows(bars)[-1]["date"], bars[-1]["date"])
        self.assertEqual(examples[-1]["date"], bars[-2]["date"])
        for example, current, following in zip(examples, bars[20:-1], bars[21:]):
            self.assertEqual(example["target_date"], following["date"])
            self.assertEqual(example["label"], int(following["close"] > current["close"]))

    def test_tie_is_down(self):
        bars = synthetic_bars()
        bars[-1] = {**bars[-2], "date": bars[-1]["date"]}
        self.assertEqual(training_examples(bars)[-1]["label"], 0)

    def test_insufficient_history_has_no_examples(self):
        self.assertEqual(training_examples(synthetic_bars(20)), [])

    def test_invalid_middle_row_cannot_bridge_labels(self):
        bars = synthetic_bars()
        bars[25]["close"] = None
        with self.assertRaises(InvalidData):
            training_examples(bars)

    def test_canonical_hash_preserves_received_number_types_and_duplicate_order(self):
        bars = synthetic_bars(2)
        duplicate = {**bars[0], "close": 100.0}
        received = [bars[1], bars[0], duplicate]
        expected = json.dumps([bars[0], duplicate, bars[1]], sort_keys=True,
                              separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
        self.assertEqual(canonical_snapshot(received), expected)
        self.assertEqual(snapshot_sha256(received), hashlib.sha256(expected).hexdigest())
        self.assertEqual(received[0], bars[1])  # hashing must not mutate raw input

    def test_canonical_hash_rejects_nan(self):
        bars = synthetic_bars(1)
        bars[0]["close"] = float("nan")
        with self.assertRaises(ValueError):
            canonical_snapshot(bars)

    def test_csv_validation_and_exact_integer_volume(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bars.csv"
            path.write_text("date,open,high,low,close,volume\n2025-01-01,100,101,99,100,9007199254740993\n")
            self.assertEqual(load_csv(path)[0]["volume"], 9007199254740993)
            for text in ("date,close\n2025-01-01,100\n",
                         "date,open,high,low,close,volume\n2025-01-01,100,101,99,100,1.5\n",
                         "date,open,high,low,close,volume\n2025-01-01,100,101,99,100,1,extra\n"):
                path.write_text(text)
                with self.assertRaises(InvalidData):
                    load_csv(path)


if __name__ == "__main__":
    unittest.main()
