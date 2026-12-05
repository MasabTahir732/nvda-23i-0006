"""Extract NVDA only from the user-supplied all_stocks_5yr CSV."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from src.data import FIELDS, InvalidData, load_csv


def extract_nvda(source, destination):
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        raise InvalidData("source and destination must differ; preserve original data")
    selected = []
    total = 0
    with source.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != [*FIELDS, "Name"]:
            raise InvalidData("source header must be date,open,high,low,close,volume,Name")
        for row in reader:
            total += 1
            if row.get("Name") == "NVDA":
                if None in row or any(row[name] is None for name in FIELDS):
                    raise InvalidData("malformed NVDA row")
                selected.append({name: row[name] for name in FIELDS})
    if not selected:
        raise InvalidData("source contains no NVDA rows")
    # Validate a staged file before replacing a previously valid destination.
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(selected)
        bars = load_csv(temporary)
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return {"source_filename": source.name, "source_rows": total,
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "symbol": "NVDA", "rows": len(bars),
            "first_date": bars[0]["date"], "last_date": bars[-1]["date"],
            "output_filename": destination.name,
            "output_sha256": hashlib.sha256(destination.read_bytes()).hexdigest(),
            "transform": "Filter Name == NVDA; remove Name column; preserve order and numeric text; no price adjustment",
            "adjustment_basis": "Not stated in CSV; retain supplied values. Instructor confirmation pending."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, default=Path("data/nvda.csv"))
    args = parser.parse_args()
    try:
        report = extract_nvda(args.source, args.output)
    except (OSError, InvalidData) as error:
        parser.exit(2, f"Extraction failed: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
