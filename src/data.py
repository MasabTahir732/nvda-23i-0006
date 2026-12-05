"""Strict OHLCV validation and past-only features; no network access."""

import argparse
import csv
import hashlib
import json
import math
import statistics
from datetime import date
from pathlib import Path

FIELDS = ("date", "open", "high", "low", "close", "volume")
FEATURE_NAMES = (
    "return_1", "return_2", "return_5", "mean_5", "mean_20",
    "volatility_5", "volatility_20", "range", "intraday_return", "volume_ratio_20",
)


class InvalidData(ValueError):
    """A snapshot cannot safely be used for prediction or training."""


def validate_bars(bars):
    """Return normalized bars without sorting, dropping or repairing unsafe rows."""
    if not isinstance(bars, list) or not bars:
        raise InvalidData("snapshot must be a nonempty list")
    result = []
    previous = None
    for index, bar in enumerate(bars):
        if not isinstance(bar, dict) or not set(FIELDS).issubset(bar):
            raise InvalidData(f"row {index}: missing required fields")
        value = bar["date"]
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() != value:
                raise ValueError("date must use YYYY-MM-DD")
        except (TypeError, ValueError) as error:
            raise InvalidData(f"row {index}: invalid date") from error
        if previous is not None and parsed <= previous:
            raise InvalidData(f"row {index}: dates must be unique and chronological")
        numbers = {}
        for name in FIELDS[1:]:
            number = bar[name]
            if isinstance(number, bool) or not isinstance(number, (int, float)):
                raise InvalidData(f"row {index}: {name} must be numeric")
            try:
                finite = math.isfinite(number)
            except OverflowError:
                finite = False
            if not finite:
                raise InvalidData(f"row {index}: {name} must be finite")
            numbers[name] = number
        if any(numbers[name] <= 0 for name in ("open", "high", "low", "close")):
            raise InvalidData(f"row {index}: prices must be positive")
        low, high = numbers["low"], numbers["high"]
        if not (low <= numbers["open"] <= high and low <= numbers["close"] <= high):
            raise InvalidData(f"row {index}: inconsistent OHLC")
        volume = numbers["volume"]
        if volume < 0 or volume != int(volume):
            raise InvalidData(f"row {index}: volume must be a nonnegative integer")
        result.append({"date": value, **numbers, "volume": int(volume)})
        previous = parsed
    return result


def load_csv(path):
    """Convert CSV text to contract numbers, then validate the whole snapshot."""
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(FIELDS):
            raise InvalidData(f"CSV header must be {','.join(FIELDS)}")
        bars = []
        for index, row in enumerate(reader):
            try:
                if None in row or any(row[name] is None for name in FIELDS):
                    raise ValueError("incorrect column count")
                # Parse volume as an integer directly to avoid float rounding.
                bars.append({"date": row["date"],
                             **{name: float(row[name]) for name in FIELDS[1:5]},
                             "volume": int(row["volume"])})
            except (ValueError, TypeError) as error:
                raise InvalidData(f"CSV row {index}: invalid value or column count") from error
    return validate_bars(bars)


def canonical_snapshot(bars):
    """Canonicalize RECEIVED bars, before normalization, exactly as required."""
    ordered = sorted(bars, key=lambda bar: bar["date"])
    return json.dumps(ordered, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def snapshot_sha256(bars):
    return hashlib.sha256(canonical_snapshot(bars)).hexdigest()


def feature_rows(bars):
    """Compute features for each usable date, including the final unlabeled date."""
    bars = validate_bars(bars)
    rows = []
    for index in range(20, len(bars)):
        current = bars[index]
        close = current["close"]
        returns = [bars[j]["close"] / bars[j - 1]["close"] - 1
                   for j in range(index - 19, index + 1)]
        volumes = [bar["volume"] for bar in bars[index - 19:index + 1]]
        mean_volume = statistics.fmean(volumes)
        features = [
            close / bars[index - lag]["close"] - 1 for lag in (1, 2, 5)
        ] + [statistics.fmean(returns[-5:]), statistics.fmean(returns),
             statistics.pstdev(returns[-5:]), statistics.pstdev(returns),
             (current["high"] - current["low"]) / close,
             close / current["open"] - 1,
             current["volume"] / mean_volume if mean_volume else 0.0]
        if not all(math.isfinite(value) for value in features):
            raise InvalidData(f"{current['date']}: nonfinite derived feature")
        rows.append({"date": current["date"], "features": dict(zip(FEATURE_NAMES, features))})
    return rows


def training_examples(bars):
    """Keep label observation dates explicit for chronological split purging."""
    rows = feature_rows(bars)
    examples = []
    for row, index in zip(rows[:-1], range(20, len(bars) - 1)):
        examples.append({**row, "target_date": bars[index + 1]["date"],
                         "label": int(bars[index + 1]["close"] > bars[index]["close"])})
    return examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="instructor historical CSV")
    args = parser.parse_args()
    try:
        bars = load_csv(args.csv)
        examples = training_examples(bars)
    except (OSError, InvalidData, OverflowError) as error:
        parser.exit(2, f"Data validation failed: {error}\n")
    print(json.dumps({"rows": len(bars), "first_date": bars[0]["date"],
                      "last_date": bars[-1]["date"], "labeled_feature_rows": len(examples),
                      "csv_sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest(),
                      "note": "CSV hash is not a replay canonical snapshot hash"}, indent=2))


if __name__ == "__main__":
    main()
