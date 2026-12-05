# Stage 2: complete data pipeline and DVC evidence

Status: **complete**. Date: 2026-12-05. No cloud or instructor API credentials were used.

| Assignment requirement | Delivered | Verification/evidence |
|---|---|---|
| Correct ingestion and normalization | Reproducible NVDA-only extraction from supplied multi-stock CSV; original untouched | `src/prepare_data.py`, `evidence/data-source.json` |
| Data validation | Strict schema, dates, ordering/uniqueness, finite positive OHLC, valid ranges and integer volume | 17 passing data tests; `evidence/data-tests.json` |
| Causal features and labels | Trailing features; next-session label, ties DOWN; final row unlabeled; explicit target observation date | Future-invariance, invalid-middle-row and boundary tests; real feature ranges recorded |
| Input provenance | Canonical received-snapshot JSON hash function separate from CSV file SHA-256 | Reference-byte and stable-duplicate tests |
| Initial DVC snapshot | 1,000 historical NVDA sessions through 2017-01-27, 979 labeled feature rows | Commit `f11b9bf`; `evidence/data-v1.json` |
| Changed DVC snapshot | Complete 1,259 supplied NVDA sessions through 2018-02-07, 1,238 labeled feature rows | Commit `2a8a3fc`; `evidence/data-v2.json` |
| Accessible data content | Both DVC objects packaged in Git under `artifacts/dvc-store`; relative default remote | No storage account or extra credentials needed beyond repository read access |
| Reproducible retrieval | Separate fresh clones at both actual commits, with absent CSV and absent cache before pull | `evidence/data-recovery.json`: PASS; SHA-256 matches, validation passes, DVC status clean |

These snapshots demonstrate a historical development update. They are not replay events or invented new observations. Both are derived from the original supplied file using an optional inclusive date cutoff. Exact Git revisions, DVC MD5 identifiers and SHA-256 values are in `evidence/data-versions.json`.

## Reproduce locally

From the repository root, install `requirements-data.txt` in a project virtual environment, then run:

```text
python -m dvc pull
python -m src.data data/nvda.csv
python -m unittest discover -s tests -p test_data.py -v
python -m unittest discover -s tests -p test_prepare_data.py -v
python -m src.verify_data_versions
```

Use the virtual environment's Python. The last command clones this repository twice locally, retrieves the two committed data revisions, verifies hashes and writes `evidence/data-recovery.json`. It does not contact GitHub or the instructor API. The initial multi-stock source file is not required for DVC retrieval.

To rebuild snapshots from the original supplied source:

```text
python -m src.prepare_data ../all_stocks_5yr.csv --through 2017-01-27
python -m src.prepare_data ../all_stocks_5yr.csv
```

The second command returns the workspace to the full dataset. If switching Git revisions manually, run `dvc pull` after checkout; Git alone changes pointers, not the working dataset.

## Environment findings and remaining boundaries

DVC 3.67.1 is pinned in `requirements-data.txt`. On this Windows sandbox, DVC initialization initially failed because the default site cache pointed to protected ProgramData, then because the clone was owned by a different account. Commands succeeded under the repository-owning account with `DVC_SITE_CACHE_DIR` set to the repository's `.dvc/tmp/site-cache`. No global Git safety configuration was changed. The recovery script uses a temporary site cache inside each clone.

Earlier CSV-missing statements were a search-scope error: the file is in the workspace parent of the clone. Its original SHA-256 is recorded. All 1,259 extracted NVDA rows validate; 1,239 feature rows include the final unlabeled date, leaving 1,238 supervised examples. The CSV does not declare its adjustment basis; retain supplied prices and do not perform a second adjustment. Instructor confirmation is still useful and does not change the completed validation/versioning behavior.

Stage 3 owns scaler fitting within folds, split-boundary purging and predictive-quality experiments. Stage 4 owns raw API snapshot archiving. No model quality, replay success, cloud uptime or remote upload is claimed by Stage 2.
