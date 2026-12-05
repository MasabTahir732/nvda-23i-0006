# Stage 2: data pipeline evidence

Status: **in progress, not complete**. Date: 2026-12-05.

| Assignment requirement | Implemented | Verification | Remaining |
|---|---|---|---|
| Correct CSV ingestion | Exact header, numeric parsing, integer volume preserved | CSV tests, including values beyond float integer precision | Run against instructor CSV |
| Strict data validation | Dates, uniqueness, chronology, finite positive OHLC, consistent ranges and nonnegative integer volume | Invalid-data subcases and valid weekend gaps | Real dataset report |
| No unsafe repair | Reject malformed snapshots without dropping or filling rows | Invalid middle row cannot bridge target transitions | Replay snapshot archiving belongs to Stage 4 |
| Causal features | Return lags, trailing means/volatility, range, intraday return, volume ratio | Earlier features unchanged when future prices change | Verify real dataset coverage and numeric ranges |
| Correct labels | Next visible session, ties DOWN, final row unlabeled, target date retained | Target/tie/unlabeled tests | Chronological fold purging/preprocessing in Stage 3 |
| Canonical provenance | Stable date sort, received numeric types, exact JSON serialization and SHA-256 | Reference-byte equality, duplicate stability and NaN rejection | Use raw API payload before normalization in Stage 4 |
| DVC versioning | Not implemented yet | No DVC result claimed | Install DVC; version real initial/changed snapshots; package and restore cache |

Command executed: `python -m unittest discover -s tests -v`.

Observed: **13 tests passed** under Python 3.14.0. All test bars are explicitly fabricated in `tests/test_data.py`; they are not instructor prices, training evidence or model-quality results. Stage 2 uses the standard library and needs no extra package installation. These tests are also discoverable by pytest when the deployment environment is added later.

Local validation command: `python -m src.data data/nvda.csv`. This command exits with code 2 and a clear error when the file is missing or unsafe. On success it reports input rows/date range, labeled feature rows and the CSV file SHA-256. A CSV hash is explicitly distinct from a canonical replay snapshot hash.

## Required next input and DVC completion procedure

Place the original instructor CSV at `data/nvda.csv` (ignored by Git). Do not replace it with a public-provider download. Preserve its received bytes and record its SHA-256. Then:

1. Validate the original file and retain the report.
2. Install a pinned DVC release in the project environment; initialize DVC normally (do not fabricate pointer files).
3. Track the initial training snapshot in DVC and commit its pointer/metadata.
4. Create a clearly documented changed snapshot using actual newly visible data, or an explicitly labeled historical subset/full-history development demonstration. Never invent replay bars or silently alter prices. Keep the original complete CSV intact.
5. Track the changed version in a separate real commit and record both DVC hashes/revisions.
6. Package permitted cache content or configure instructor-readable storage. Restore both revisions into a fresh checkout and compare actual hashes.

Only after these checks can Stage 2 be marked complete. No predictive-quality claim is made by these unit tests.

## Correction and supplied-data integration

The prior inspection checked the cloned repository, missing the CSV one level above it. The source is `../all_stocks_5yr.csv`, not absent from the whole workspace. The source has 619,040 rows and an extra `Name` ticker column. `python -m src.prepare_data ../all_stocks_5yr.csv` filters **only NVDA**, drops `Name`, preserves received numeric text/order, validates before replacing output, and leaves the original intact.

Observed real-data result: 1,259 valid NVDA rows from 2013-02-08 to 2018-02-07, yielding 1,238 labeled feature rows after the feature warm-up. Exact hashes and transformation are in `evidence/data-source.json`. The CSV itself does not declare its adjustment basis; no second price adjustment is applied, and confirmation is pending. Other stocks are not training inputs.

After adding extraction tests, `python -m unittest discover -s tests -v` passes **16 tests**. Tests verify ticker filtering, preservation of the source and preservation of an existing destination on unsafe input. Real data also passes `python -m src.data data/nvda.csv`.

The source file is available, so the next input is no longer a missing-CSV request. Stage 2 remains incomplete because DVC installation, two genuine snapshots/commits and cache restoration have not yet been demonstrated. Earlier pending entries in this record describe the previous checkpoint.
