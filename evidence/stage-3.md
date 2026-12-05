# Stage 3: complete

Two actual training runs used the initial and changed DVC snapshots. Each compared logistic regression and histogram gradient boosting on three chronological development folds; the final 20% remained a holdout. Both selected logistic regression. Data hashes/revisions, fitted model hashes/cutoffs, parameters, metrics, artifacts and MLflow run IDs are exported in artifacts/models.

`evidence/training-verification.json` records successful byte-hash checks, reloaded prediction reproduction, recomputed metrics and FINISHED exported MLflow runs for both models. Full-data holdout Brier: 0.244228; baseline 0.249895; accuracy 55.24%; 248 samples. Initial holdout Brier: 0.245476; baseline 0.245784; 196 samples. No replay score or profitability is claimed.

The live local tracking database is evidence/runtime/mlflow.db. Run exports and model bytes are packaged in Git so the instructor can inspect results without that local database. Serving and adaptation are separate Stage 4/5 records.
