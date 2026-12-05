# NVDA Market Intelligence

**Live service:** https://nvda-23i-0006.onrender.com/docs

An NVDA next-session direction prediction service for roll number **23i-0006**. The Python backend combines a supervised probability model, autonomous instructor replay, drift monitoring, background retraining and an auditable model lifecycle.

## Implementation plan

The project follows these stages, with verification recorded at each milestone:

| Stage | Planned work | Deliverables and verification |
|---|---|---|
| 1. Plan and architecture | Map the assessment contract, choose service boundaries and record decisions | `PLAN.md`, `DECISIONS.md`, Git history and `prompts.jsonl` |
| 2. Data pipeline | Extract NVDA, validate OHLCV and build causal features/labels | `src/data.py`, data tests, two recoverable DVC snapshots and data hashes |
| 3. Model evaluation | Compare CPU models using chronological validation and record genuine training runs | Model artifacts, MLflow run exports, holdout reports and model manifest |
| 4. Replay service | Poll instructor events, validate snapshots, predict/abstain and submit exactly one accepted decision | FastAPI, replay worker, SQLite decisions/receipts, raw archives and retry tests |
| 5. Adaptation | Measure drift, retrain automatically and apply a fixed promotion gate with fallback | Drift checks, blocked-resume, promotion/rejection, concurrent-serving and rollback tests |
| 6. Monitoring | Scrape service metrics, provision dashboards and route operational alerts to Slack | Prometheus, Grafana and Alertmanager configuration plus delivery evidence |
| 7. Deployment | Build/test the Docker image, publish a versioned GHCR image and deploy the backend | Compose files, GitHub Actions, `render.yaml` and endpoint/availability checks |
| 8. Submission | Audit artifacts and AI records, answer the individual exercise and identify the final commit | `challenge.md`, `submission.json`, evidence audit and final SHA |

The detailed initial plan and its evolution are preserved in [PLAN.md](PLAN.md). Verified delivery checkpoints are recorded in [STATUS.md](STATUS.md).

## Implemented components

- Strict chronological OHLCV validation, canonical snapshot hashing and past-only features/labels.
- Two recoverable DVC data versions: 1,000 and 1,259 NVDA rows, packaged in `artifacts/dvc-store`.
- Chronological model comparison, probability predictions and genuine MLflow training runs.
- FastAPI inspection and prediction endpoints with model checksum verification.
- Automatic authenticated instructor polling, exact-payload retries, SQLite pending decisions, accepted receipts and raw snapshot archives.
- Distribution and matured-performance drift checks, background retraining, a fixed quality gate, serving-model promotion/rejection and rollback.
- Docker Compose services for the API, MLflow, Prometheus, Grafana and Alertmanager, backed by persistent volumes.
- GitHub Actions definitions for container tests/publication and public availability evidence.

## Start the complete stack

```bash
git clone https://github.com/MasabTahir732/nvda-23i-0006.git
cd nvda-23i-0006
cp .env.example .env
```

Keep private values in the ignored `.env`. For Slack delivery, create `.secrets/slack_webhook_url` containing the webhook URL on one line. Alertmanager reads this file directly. Set its permissions to directory `750` and file `640`; set `SLACK_WEBHOOK_GID` in `.env` to the file's owning group ID if different from `1000`.

```bash
docker compose up --build -d
docker compose ps
```

| Service | Local address |
|---|---|
| Backend and API documentation | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |
| Prometheus | http://localhost:9090 |
| Alertmanager | http://localhost:9093 |
| Grafana | http://localhost:3000 |

Grafana provisions the NVDA MLOps dashboard. Set a private `GRAFANA_ADMIN_PASSWORD` in `.env`. Keep one API worker and one replay replica for each session.

To start only the full backend, including replay and retraining, use `docker compose -f compose.replay.yaml up --build -d`. Its default host port is `8001` and its state persists in the `replay-evidence` volume.

## Instructor evaluation

Set these private runtime variables when the instructor supplies the connection details:

```dotenv
ROLL_NO=23i-0006
DATA_MODE=replay
MARKET_API_URL=https://INSTRUCTOR-BASE-URL
MARKET_API_TOKEN=INSTRUCTOR-PRIVATE-TOKEN
SESSION_ID=INSTRUCTOR-SESSION
POLL_SECONDS=5
BARS_LIMIT=750
```

Use the instructor's base URL without `/v1`. The listener starts with the service, polls `/v1/session`, fetches authoritative visible bars, validates them, checks drift and submits a prediction or justified abstention before the event deadline. Repeated polls reuse the stored decision. Central operational evidence is sent through `/v1/agent-events`. Matured outcomes update local performance statistics.

The instructor can inspect the public service URL using the following endpoints:

| Endpoint | Behavior |
|---|---|
| `GET /health` | Process status and roll number |
| `GET /ready` | Serving-model readiness and version |
| `GET /agent/status` | Replay state, last action, drift and receipt identity |
| `GET /prediction/latest` | Last attempted instructor prediction envelope |
| `GET /metrics` | Prometheus metrics |
| `GET /predict` | Explicitly labelled historical example |
| `POST /predict` | Prediction from caller-supplied bars using the active model |
| `GET /docs` | Interactive API documentation |

`POST /predict` accepts `{"bars":[...]}` with 21–1500 chronological rows containing `date,open,high,low,close,volume`. It returns `as_of`, `probability_up`, `direction` and `model_version`. Direction is UP when probability exceeds 0.5; ties are DOWN. These inspection requests do not create instructor submissions.

## Test and verify

```bash
docker compose run --rm --no-deps api python -m unittest discover -s tests -v
python3 scripts/verify_backend.py
```

The verified full image passed **35 tests**, including real retraining promotion/rejection, blocked retraining resumption, predictions during training, artifact/pointer rollback and evidence receipt recovery. A separate three-container test verified durable pending payloads, identical retries, one accepted count and retained receipts/snapshots. Results are in `evidence/replay-final-image-tests.txt` and `evidence/replay-container-persistence.json`.

```bash
python3 scripts/check_availability.py --url https://YOUR-SERVICE.onrender.com
```

Set GitHub repository variable `PUBLIC_SERVICE_URL` to collect hourly measured health/readiness artifacts with the availability workflow.

## Model and retraining

Two logistic/gradient-boosting comparisons use expanding chronological validation and an untouched final holdout. The selected full-data model is logistic regression. Its 248-row holdout has accuracy `0.552419`, balanced accuracy `0.508352` and Brier score `0.244228`, compared with causal-baseline Brier `0.249895`. Actual model artifacts and MLflow run exports are packaged under `artifacts/models`; `evidence/model-manifest.json` records hashes, cutoff, data revision and metrics.

Distribution drift compares 30 recent feature observations with 120 reference observations. At least two of return, volatility and log-volume must have KS statistic above `0.30` and p-value below `0.01`. Performance drift uses 30 matured outcomes and excess Brier above `0.05`.

Retraining requires at least 120 labeled feature rows and uses a purged 30-row chronological gate. Candidate Brier must match or beat the baseline and improve on the incumbent by at least `0.005`. Passing candidates become the serving model. Rejected candidates retain the incumbent. Blocked attempts remain pending and resume when new safe data becomes available. Rollback restores the preceding valid artifact if the serving artifact or pointer cannot load.

Offline training and artifact verification:

```bash
docker compose run --rm --no-deps api python -m src.train
docker compose run --rm --no-deps api python -m src.verify_training
```

Autonomous replay retraining uses currently visible validated snapshots in the running worker.

## GitHub image and Render deployment

`.github/workflows/backend.yml` builds the full `Dockerfile`, tests the built image and publishes successful main-branch builds to:

```text
ghcr.io/masabtahir732/nvda-23i-0006:sha-<full-commit-SHA>
ghcr.io/masabtahir732/nvda-23i-0006:latest
```

[Deploy this repository to Render](https://render.com/deploy?repo=https%3A%2F%2Fgithub.com%2FMasabTahir732%2Fnvda-23i-0006), or create a Docker Web Service from this repository using Dockerfile `Dockerfile`, the Free instance and health path `/ready`. The same configuration is provided in `render.yaml`. Render supplies `PORT`, which the backend honors. Configure instructor credentials privately in Render Environment and switch `DATA_MODE` to `replay` when the session begins.

## Monitoring and evidence

Prometheus scrapes the required counters, drift gauge and latency histogram. Alerts cover unavailable service, invalid data, drift and submission failures. Alertmanager routes them to Slack through the private webhook. The teacher's Slack channel invitation provides access to received alerts. GitHub stores `SLACK_WEBHOOK_URL` as an encrypted repository secret.

Persistent volumes retain runtime SQLite state, snapshots, models and logs. `docker compose down` preserves these volumes. Evidence includes model/data manifests, MLflow exports, test results, container-persistence checks and redacted Slack notification metrics.

See `PLAN.md` for engineering history, `DECISIONS.md` for policy rationale and deployment considerations, `STATUS.md` for verified delivery status, `challenge.md` for the instructor exercise record, and `submission.json` for artifact locations.
