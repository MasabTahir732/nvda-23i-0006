# NVDA Market Intelligence
## Student pack v2.0 | Four-hour individual MLOps engineering challenge

**Assessment:** 100 marks • **Deployment:** Docker Compose • **Stock:** NVIDIA (NVDA) only • **Submission:** individual GitHub repository and automated prediction API

### 1. Business brief

You are the ML engineer of a fintech startup launching a subscription-based market intelligence API for equity research teams. Customers want a daily, auditable estimate of whether NVDA will close higher on the next trading session. They value timely and reliable signals, reproducibility, transparency about uncertainty, and detection of degraded models. A commercially viable system must continue operating without an engineer manually running a notebook every day. This is a simulated research service, not an order execution or investment advice product; no real trading or money is involved.

Your mission is to plan, implement, test, deploy and monitor a self-operating machine-learning system. Deliver the service, not a notebook. During the later instructor-scheduled replay only, your system must retrieve completed daily bars through the supplied market API, produce a direction and probability, and automatically submit each prediction to the instructor's central API. The instructor controls market progression and may change input quality and market behavior. The application must handle those changes without being told the precise scenario. Future data and labels are not available at prediction time.

### 2. What you receive / what you own

At development start, the only instructor-provided implementation input is the complete NVDA historical CSV. This specification and its interface contracts describe the assignment, not starter code. Your roll number is your own institutional identifier. The instructor supplies the central URL, session ID and individual token only at the later live prediction session. No live API, private replay data, mock server or trained model is supplied during development. The development CSV contains all training/validation data, but no replay target outcomes. Use local files for development, including locally generated API test fixtures. You must create the repository, source, configuration, tests, workflows, containers and documentation yourself. No starter application or reference implementation is provided. Preinstalled Docker, Git and network access are assumed; report infrastructure issues immediately. Use CPU-friendly models; do not require GPUs or paid LLM keys.

You determine model family, features, architecture, data validation rules, experiment design, drift statistic, retraining policy, promotion criteria, failure handling and service boundaries. Justify these choices. The interface below is mandatory; internal architecture is not prescribed. AI assistance is unrestricted, including planning and coding agents. You are responsible for understanding, justifying and verifying all outputs. No separate planning deadline or interim submission is imposed.

### 3. Required capabilities and tools

| Area | Required minimum working behavior |
|---|---|
| Git/GitHub | Initial plan, meaningful incremental commits, traceable changes, reproducible final commit. |
| ML (Python/scikit-learn or equivalent CPU library) | Train a genuine supervised model; demonstrate justified predictive quality using past-only evaluation and probability output; choose the number of models and evaluation approach. |
| Data/DVC | Version an initial training snapshot and a changed snapshot; record hashes and make data retrieval reproducible via accessible DVC storage or packaged cache. |
| MLflow | Genuine initial and subsequent training runs (same model family permitted) with parameters, metrics, data version and artifacts; identify the deployed model and promotion record. |
| REST API (FastAPI/Flask or equivalent) | Implement shared health, readiness, latest prediction, metrics and agent status endpoints. |
| Docker and Compose | Build and run application and supporting services with persistent state, correct networking and environment-based configuration. |
| GitHub Actions | Automated tests and image build on push; publish a versioned image to GHCR or Docker Hub on successful main/release build. No registry secrets in source. |
| Operational AI agent | Observe events and monitoring, choose among tools (fetch/validate/predict/submit/drift/retrain), execute decisions, persist traces and handle rejected or failed candidates. LLM optional; a decision-making policy with actual tool calls is acceptable. |
| Prometheus/Grafana/Alertmanager | Scrape real metrics; operational dashboard with data quality, drift, submissions, latency and model lifecycle; Alertmanager routes a real alert to Slack; retain redacted delivery evidence. |
| Testing (pytest or equivalent) | Executable tests for data quality, date/label leakage, prediction contract, duplicates and model promotion/fallback. |
| Kubernetes/Minikube (bonus) | Working deployment with health probes and demonstrable scaling, optional. |

These technologies are mandatory. Airflow is not required; orchestration implementation is your choice. Kubernetes is optional bonus only. Slack delivery is mandatory. Equivalent substitutions for specifically named tools require instructor approval. Do not spend lab time on a customer UI; a working REST API is the commercial interface.

### 4. Understand the dataset and the prediction problem

NVDA is the ticker symbol for NVIDIA shares. You do not need finance expertise. A row is one completed US stock-exchange trading session, not a transaction, a minute or a calendar day. OHLCV means Open, High, Low, Close and Volume. Prices are USD per share on the adjustment basis supplied by the instructor. The dataset has exactly these required columns:

| Field | Type / unit | Meaning | Validation |
|---|---|---|---|
| date | ISO date YYYY-MM-DD | US exchange trading-session date (New York time) | Unique, chronological, valid date; gaps over holidays/weekends are normal |
| open | finite number, USD/share | Opening price of the session | Positive; within low and high |
| high | finite number, USD/share | Highest price during the session | At least open and close; at least low |
| low | finite number, USD/share | Lowest price during the session | At most open and close; at most high; positive |
| close | finite number, USD/share | Closing price of the session; reference for prediction target | Positive; within low and high |
| volume | nonnegative integer, shares | Total shares traded that session, not dollar turnover or number of orders | Zero is permitted by the API; negative or fractional values are invalid |

Illustrative fabricated rows (not actual NVDA prices or evaluation data):

```csv
date,open,high,low,close,volume
2025-03-06,120.00,124.00,119.00,123.00,210000000
2025-03-07,123.00,126.00,122.00,125.00,230000000
2025-03-10,125.00,126.00,120.00,121.00,250000000
```

The March 6 row becomes available after that day's close. Its label is UP because March 7 closes at 125, higher than 123. The March 7 row has label DOWN because March 10 closes at 121, lower than 125. March 10 has no label in this example because its next session is not shown. Saturday and Sunday are not missing rows. A stock split changes per-share prices and share counts mechanically; do not mix adjusted and unadjusted series. The instructor supplies a consistent price/volume adjustment basis; use the supplied close without performing a second adjustment. No separate target, ticker, timestamp, news or technical indicators are provided. All rows refer to NVDA.

**Prediction task:** binary supervised classification. At the close of session t, estimate P(close of next trading session > close of t | information available through t). Encode UP as 1 and DOWN as 0, including ties. Submit probability_up in [0,1], not a percentage, dollar price, return or confidence in the chosen class. Direction is UP if probability_up > 0.5; otherwise DOWN. For probability_up=0.30 the direction is DOWN and the estimated probability of UP is 30%. The system is not expected to predict the exact closing price or execute trades.

Select and justify your own features, model count, evaluation approach and metrics. All training and evaluation must respect the information available at the relevant trading date; the final visible row cannot have a known next-day target. Demonstrate measurable out-of-sample quality and reproducibility. No fixed model family, feature set, baseline implementation or minimum accuracy is prescribed. The instructor uses a common private scoring baseline during grading; students need not implement it.

### 5. Required unattended operation and adaptation

Your service must have two configurable modes: offline and replay. Offline uses the supplied CSV only; it must never contact the instructor API. Build and test your own simulated responses using the documented contract. Replay mode automatically starts an API listener when the deployed service starts. The instructor server does not push notifications or call your service: listening means repeated authenticated HTTP GET polling from your application. No public inbound connection to a student laptop is required. The student API is for local inspection; the instructor API is the source of market data and destination of predictions.

For every OPEN event, your application must fetch the authoritative visible snapshot, verify event identity, validate data, check drift, generate a decision and submit it before the server deadline. Handle exactly one accepted decision per event, preserve receipt and payload across restarts, and continue listening without manual commands. A repeated poll is not a new trading day. Reject unsafe data rather than fabricate observations. Update performance statistics only when labels mature. Preserve the original received snapshot even if a later API snapshot repairs a malformed record.

**Bias and drift:** here bias means systematic change in the data or systematic prediction error on matured outcomes, not social fairness bias. Detect meaningful changes in data distributions and prediction performance. Define and justify your own method, thresholds and sample requirements in your implementation. The instructor may change price behavior, volatility or volume; malformed data is a data-quality issue rather than proof of statistical drift.

**Mandatory response:** every new actionable drift/bias alert must automatically initiate retraining. If safe labeled data is insufficient, record the blocked attempt and resume automatically once sufficient data becomes available. A candidate must pass your own measurable, justified quality checks before deployment. Checks and thresholds must be fixed in the submitted implementation; no separate policy declaration is required. A passing candidate must automatically become the actual serving model; a failing candidate must not replace it. Record the trigger, training outcome, quality decision and actual deployment or rejection, and preserve provenance and fallback capability. Continue servicing events within deadlines or submit a justified abstention. Demonstrate both successful deployment and candidate rejection through your own development tests. You decide how to achieve these outcomes.

### 6. Four-hour development and later prediction session

You have 240 minutes to plan, build, test and submit. Organize your own time. There are no timed interim submissions. Retain your initial plan and its evolution in Git history; AI may help at every stage. One short individualized engineering exercise will be issued during the lab; everyone receives equivalent difficulty and the same core requirements, dataset and replay. It tests diagnosis and verification against your own work, not a new product requirement or technology. Save the response and supporting evidence in `challenge.md` by the final deadline.

At minute 240 submit repository URL and final commit SHA. The later replay date and number of events will be announced by the instructor. Source, thresholds and quality criteria are frozen; connection configuration and autonomous model/data state updates are permitted. No source changes, manual forecasts or policy tuning after freeze. Central API access is supplied only for replay. Academic grading is deferred.

## Shared integration contract (v1)

The instructor supplies the development CSV and later the service URL, per-student credentials and session ID; no student application skeleton. The complete instructor-provided development dataset is a local CSV. The instructor also arranges Slack test access before the lab; this is infrastructure, not solution code. The central API is used only during the later instructor-scheduled replay; test against local fixtures or a mock before that. All dates are ISO YYYY-MM-DD exchange trading dates (America/New_York); timestamps are UTC RFC 3339. Use consistently split/dividend-adjusted OHLC and split-adjusted volume from one provider, with adjustment policy documented by the instructor; no future-derived features. Close means the supplied adjusted close. One event per completed trading session, not calendar day. A new replay starts with a warm-up snapshot (WAITING phase); bars are available for training before the first scored OPEN event. The next session date is provided by the server. HTTPS on shared network; bearer token on every central request. Student roll number is a string, preserving leading zeroes. Example values below are illustrative, not assessment data.

### Instructor-hosted endpoints (base URL from MARKET_API_URL)

| Method / path | Contract |
|---|---|
| GET /v1/session | Returns `session_id`, `symbol`, `mode` (REPLAY only), `phase` (WAITING, OPEN, CLOSED or FINISHED), `as_of`, `next_session`, `event_id`, `deadline_utc`, `poll_seconds` (null event/date/deadline before start). |
| GET /v1/bars?limit=750 | Returns `{session_id, event_id, as_of, bars:[...]}` containing only data visible through current as_of; 1–1500 rows, ascending date. Each bar: `{date, open, high, low, close, volume}`; numbers, volume nonnegative integer. Malformed rows may deliberately violate this contract during assessment. Latest snapshot authoritative, including corrections. |
| POST /v1/predictions | Accepts the payload below; returns 201 with `{receipt_id, accepted_at, status:"ACCEPTED"}`. Identical retry returns 200 and original receipt. Conflicting second submission returns 409. |
| POST /v1/agent-events | Required new evidence endpoint; contract below. Existing prediction endpoint unchanged. |

All student-facing endpoints return JSON. The session response may contain additive fields, including nullable `evidence_deadline_utc`; ignore unknown response keys. Errors use `{error_code, message}`; 401 invalid credentials, 403 identity mismatch, 409 closed/stale event or conflicting duplicate, 422 invalid payload, 429 rate limited (respect Retry-After), 503 temporary unavailability. Client should retry transient errors within the event deadline, without inventing data. Server time is authoritative. Poll at the advertised interval, initially 5 seconds. The event window is instructor-configurable (server default 90 seconds). Submit by the advertised deadline. During development, use local CSV fixtures and a student-created mock of the contract; do not call the central API.

### Event release and listener protocol

Each central request carries `Authorization: Bearer <MARKET_API_TOKEN>`; POST also carries `Content-Type: application/json`. MARKET_API_URL is a base URL without `/v1`. The instructor releases a completed session manually, not according to real-world clock time. The next trading date is supplied; never compute it by adding one calendar day.

Example session response after release (illustrative dates and times):

```json
{"session_id":"demo-01","symbol":"NVDA","mode":"REPLAY","phase":"OPEN","as_of":"2025-03-06","next_session":"2025-03-07","event_id":"evt-0007","deadline_utc":"2026-12-05T10:01:30Z","poll_seconds":5}
```

Example GET /v1/bars?limit=750 response (only two rows illustrated):

```json
{"session_id":"demo-01","event_id":"evt-0007","as_of":"2025-03-06","bars":[{"date":"2025-03-05","open":119.0,"high":122.0,"low":118.0,"close":120.0,"volume":200000000},{"date":"2025-03-06","open":120.0,"high":124.0,"low":119.0,"close":123.0,"volume":210000000}]}
```

| Phase | What the listener must do |
|---|---|
| WAITING | No prediction. Optional warm-up GET /v1/bars returns development history, with null event_id and as_of. Load the offline trained model and prepare state. |
| OPEN | For a new event, fetch bars and verify session_id, event_id and as_of match the session response. If the event changed between requests, discard the mismatched response and re-poll. Process one decision, submit, persist receipt. For an already accepted event, do not make another decision. |
| CLOSED | No new submission for that event; wait for next OPEN. An identical retry of an accepted payload can recover the receipt. |
| FINISHED | No new forecast. The final target-day bar is now visible via GET /v1/bars; use it to settle local delayed-label metrics where valid, flush logs and stop prediction polling; continue outstanding evidence delivery until the evidence cutoff. |

A new OPEN event exposes the next completed daily bar and makes the preceding forecast outcome observable when valid. No future price is returned. A malformed observation may have a null close, duplicate date, negative volume or invalid OHLC. The snapshot may include a repaired earlier bar on the next release; do not blindly append the whole window. Use the current snapshot as authoritative for its covered dates. Keep sufficient earlier valid history separately if needed and never use external stock services or public replay outcomes. Poll even when training is running. The server does not provide a separate drift flag or truth endpoint. The final FINISHED response has null event_id, next_session and deadline_utc; as_of is the final released date.

### Prediction submission example

```json
{
  "schema_version": "1.0",
  "roll_no": "22I-0123",
  "session_id": "demo-01",
  "event_id": "evt-0007",
  "symbol": "NVDA",
  "as_of": "2025-03-06",
  "target_date": "2025-03-07",
  "status": "PREDICTED",
  "direction": "UP",
  "probability_up": 0.63,
  "model_version": "nvda-v2",
  "model_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "trained_through": "2025-03-05",
  "data_sha256": "abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789",
  "drift_detected": false,
  "reason_code": "OK"
}
```

`direction` = UP if probability_up > 0.5, DOWN otherwise. Ground truth UP iff next valid close > current valid close; ties DOWN. The training cutoff denotes the latest date of any observation used in fitting, including labels; must not exceed as_of. Hashes are lowercase SHA-256 hex of actual serialized model file and canonical input snapshot respectively. Canonical input: JSON array of received bars sorted by date (stable for duplicate dates), recursively sorted keys, UTF-8, compact separators, no NaN; use Python json.dumps(bars, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False) as the reference. If serialization fails, data_sha256 may be null only for INVALID_DATA abstentions. Archive raw snapshot, model artifact and provenance for verification. Probability must be finite and in [0,1]. Model version must identify the artifact and remain stable until a new model is promoted.

For an unsafe prediction use the same envelope with `status:"ABSTAINED"`, `direction:null`, `probability_up:null`, `reason_code` from INVALID_DATA, INSUFFICIENT_DATA, MODEL_UNAVAILABLE, DRIFT_UNSAFE. Model fields may be null if unavailable; drift_detected remains boolean. No abstention for ordinary uncertainty alone. One final accepted record per (session_id, authenticated roll_no, event_id); submit before deadline; retries must preserve exact payload. Never send subsequent revisions. Persist receipts locally. A stale event cannot create a new submission after close; an identical retry of an already accepted record may retrieve the original receipt. The server validates dates, identity, schema and deadline. The next released bar allows past outcomes to be inferred; no future price or private truth endpoint is exposed.

### Prediction logging and receipts (mandatory)

A local log is not a central submission. Send the exact JSON envelope above to POST /v1/predictions. The server returns HTTP 201 for a new accepted record or HTTP 200 for the identical retry, for example:

```json
{"receipt_id":"0123456789abcdef0123456789abcdef","accepted_at":"2026-12-05T10:00:12Z","status":"ACCEPTED"}
```

Persist the exact envelope before sending it, then attach the receipt on success. If a network timeout occurs, retry the same envelope (not a newly generated forecast). Do not submit a different payload for an accepted event. Handle 401/403 as configuration/authentication errors, 422 as a contract error and 409 as closed/stale/conflicting; log and avoid blind retry. Retry transient network/503/429 failures within the deadline, observing Retry-After when supplied. Never mark a prediction accepted without a receipt. The server independently records MISSED if none was accepted; students must not send MISSED. No manual curl/Postman prediction is allowed in evaluation (local mock testing is permitted).

Maintain persistent UTF-8 JSON Lines logs under the evidence directory (one JSON object per line). Required `predictions.jsonl` fields: `timestamp_utc`, `roll_no`, `session_id`, `event_id`, `attempt_no`, `payload` (exact POST object), `http_status` (integer or null for transport error), `receipt` (response object or null), `error` (string or null). Never include bearer tokens. Persist one record per attempted request, including failed attempts; maintain a durable pending payload/receipt store so restart does not change an accepted decision.

Required `agent_events.jsonl` fields: `timestamp_utc`, `roll_no`, `session_id`, `event_id` (nullable offline), `action` (FETCH, VALIDATE, DRIFT_CHECK, RETRAIN_REQUESTED, TRAIN, QUALITY_CHECK, PROMOTE, REJECT, PREDICT, SUBMIT, ABSTAIN or ERROR), `outcome`, `model_version` (nullable), `details` (object containing relevant measured values, thresholds, candidate metrics, reason or artifact reference). Record trigger and gate results even if no candidate is promoted. Store actual received snapshot and model artifact or immutable accessible references. The instructor's central CSV joins each registered roll number and event with prediction, probability, truth, timing and provenance. It is the authoritative collection record; your local evidence supports later verification. Do not submit truth yourself.

### Central operational evidence contract (v2 addition; mandatory during replay)

`POST /v1/agent-events` uses the same base URL and bearer token as predictions. This endpoint collects operational evidence, not marks. Send at least DRIFT_CHECK for each processed event and all validation failures, actionable alerts, retraining requests/results, quality checks and deployment/rejection outcomes that occur. Keep local logs as well. No central calls in offline mode.

Exact JSON object (illustrative):

```json
{"schema_version":"1.0","roll_no":"22I-0123","session_id":"demo-01","event_id":"evt-0007","evidence_id":"e7-drift-01","timestamp_utc":"2026-12-05T10:00:15Z","action":"DRIFT_CHECK","outcome":"DETECTED","model_version":"nvda-v1","details":{"statistic":0.31,"threshold":0.2}}
```

All keys required. `schema_version` is `1.0`; identity and session match credentials/current session; `event_id` is the previously released triggering event (nullable only for session-level actions); `evidence_id` is a unique nonempty string of at most 128 characters within student/session; timestamp is RFC3339 UTC; `model_version` is string or null; `action` uses the local agent action enum above; `outcome` is a nonempty string; `details` is a JSON object with relevant measured values, actual policy criteria, outcome and artifact references. For drift checks include statistic/threshold/window or equivalent decision inputs and result. For retraining include trigger evidence ID, data version and label cutoff; for quality checks include candidate/incumbent evaluation where applicable, gate criteria and pass/fail; for promotion include old/new model version and hash and evidence that the new model is serving. Use actual values, not fabricated examples. Do not send secrets or binary artifacts. Maximum request size 64 KiB.

New accepted evidence returns HTTP 201 with `{receipt_id,accepted_at,status:"ACCEPTED"}`. Identical retry by (session_id,roll_no,evidence_id) returns HTTP 200 and original receipt; conflicting reuse returns 409. Invalid identity/session/event/schema rejected (401/403/409/422; oversized body 413). Unlike predictions, evidence may arrive after its event closes and through a separate evidence cutoff, at least 10 minutes after FINISHED, to accommodate retraining. The instructor announces that cutoff; the extended session response also provides `evidence_deadline_utc`. Never delay an on-time prediction to upload logs. Persist exact envelope and receipt; retry transient failures before cutoff. No evidence receipt implies proof of correctness. `agent_events.jsonl` retains the local trace; additionally persist central evidence receipts in `agent_receipts.jsonl` with `payload`, `http_status`, `receipt`, `timestamp_utc`, `error`.

### Student-hosted endpoints (host port 8000)

| Endpoint | Minimum response |
|---|---|
| GET /health | HTTP 200 if process alive; `{status:"ok",roll_no}`. |
| GET /ready | HTTP 200 if model and local dependencies ready, otherwise 503; `{ready,model_version}`. |
| GET /prediction/latest | Last attempted prediction envelope or 404 before first attempt; no instructor secret. |
| GET /metrics | Prometheus text exposition. Required metric names below. |
| GET /agent/status | `{roll_no,last_event_id,state,last_action,model_version,drift_detected,last_receipt_id}`; fields nullable before first event. State/action strings documented by student. |

Minimum metrics: `nvda_predictions_total{status="PREDICTED"|"ABSTAINED"}` counter of accepted records, `nvda_data_validation_failures_total` counter, `nvda_drift_detected` gauge (0/1), `nvda_model_retrains_total{outcome="promoted"|"rejected"|"failed"}` counter, `nvda_prediction_latency_seconds` histogram (event processing duration excluding polling), `nvda_submission_failures_total` counter. Expose useful monitoring even before first event. Student chooses additional metrics and thresholds; include a configured alert on data-quality or drift and demonstrate actual Alertmanager-to-Slack delivery. Use the instructor-approved Slack destination or your own test workspace; keep webhook credentials private.

### Deployment and configuration

Run `docker compose up --build -d` from repo root with instructor-supplied `.env` containing `ROLL_NO`, `MARKET_API_URL`, `MARKET_API_TOKEN`, `SESSION_ID`; optional student settings documented in `.env.example`. Use DATA_MODE=offline and DATASET_PATH for development; DATA_MODE=replay enables central API polling and submissions. The replay agent starts automatically, no manual clicks or shell intervention. Market data and submission APIs share base URL. Use configurable poll and drift settings; do not hardcode dates, credentials or roll number. The evaluator can inspect logs and mounted artifacts and run `docker compose ps`, `docker compose logs`, and `docker compose down` without deleting named volumes. Provide `make test` (or equivalent documented single command) and `make train` (or equivalent) that work inside the deployment using the local development CSV in development and currently visible data during replay. Use no direct external market-data requests during graded replay. Keep secrets out of Git, traces and dashboards.
### Required runtime configuration (environment variables)

Provide `.env.example` with all keys below; actual `.env` is private and ignored by Git. Paths refer to locations inside the running container where applicable. The instructor may change URL, token, session and poll settings without source changes.

| Variable | Offline example | Replay example / rule |
|---|---|---|
| ROLL_NO | 22I-0123 | Actual roll number, string; preserve leading zeros |
| DATA_MODE | offline | replay |
| DATASET_PATH | /data/nvda.csv | Same mounted development file |
| MARKET_API_TOKEN | empty | Individual private token |
| SESSION_ID | empty | Instructor-provided exact session ID |
| POLL_SECONDS | 5 | Positive fallback interval; obey server poll_seconds when available |
| BARS_LIMIT | 750 | Integer 1–1500 |
| EVIDENCE_PATH | /evidence | Persistent writable directory |
| SLACK_WEBHOOK_URL | private runtime secret | Approved Slack incoming webhook; never commit actual value |

Your drift and quality criteria must be inspectable in the frozen implementation and justified in DECISIONS.md. No separate machine-readable policy file is required. Runtime settings must not override frozen decision criteria during replay. Offline mode must start without central credentials; replay must reject missing credentials clearly. Start using the same Compose command in either mode, with a configuration-only switch. Demonstrate automatic listener start, persistence, and model reload. Do not confuse the local port 8000 with the instructor URL. The instructor will provide connection details later, not during development.

## Evaluation rubric (100 marks + up to 5 bonus)

Each subcriterion receives its stated maximum only when demonstrated; partial credit follows the checks in the instructor pack. Missing evidence is not assumed to exist. All tools count for actual working behavior, not merely file presence.

| Criterion | Marks | Observable evidence / subcriteria |
|---|---:|---|
| Planning and engineering process | 10 | Initial plan in Git history (3); justified decisions/risks (3); incremental development and debugging (2); individualized engineering exercise (2). |
| Data pipeline and versioning | 10 | Correct ingestion/normalization (3); validation (4); reproducible DVC versions (3). |
| ML design and evaluation | 15 | Chronological leakage-safe design (5); justified model selection and out-of-sample evaluation (4); valid predictions and held-out replay skill (6). |
| Experiment/model lifecycle | 10 | MLflow real runs and lineage (4); reloadable versioned model (3); explicit promotion/rollback gate (3). |
| DevOps and deployment | 15 | Compose boot/network/persistence (6); GitHub Actions tests + build (5); successful versioned image publication (2); config/secret hygiene (2). |
| AI agent and orchestration | 15 | Autonomous event/tool decisions with traces (6); reliable authenticated submissions and idempotence (5); central lifecycle evidence delivery and reliable replay completion (4). |
| Monitoring and adaptation | 15 | Prometheus metrics and Grafana panel queries (4); Alertmanager-to-Slack delivery (3); measured drift detection and automatic trigger (4); automatic retraining, quality gate, deployment and fallback (4). |
| Testing | 5 | Executable, meaningful tests for required cases (4); passing suite on fresh build (1). |
| AI prompt quality and verification | 5 | Specific, decomposed requests (1); constraints/context (1); iterative debugging (1); verification of AI suggestions (1); traceability and reflection (1). |
| Total | 100 | Bonus: up to 5 for working Kubernetes deployment (3) and demonstrated scaling (2); final recorded grade capped at 100 unless instructor policy allows otherwise. |

Within ML's 6 live-replay marks: 4 for valid, timely predictions on clean eligible events, proportional to coverage, and 2 for probability skill relative to a fixed causal baseline. Invalid-data events do not penalize predictive skill; incorrect predictions are not equivalent to implementation failures. The instructor will disclose the common baseline/scoring rule: baseline probability is the historical UP fraction over up to 60 valid canonical visible labeled transitions, clipped to [0.05,0.95]. On clean scored events, missing or abstained forecasts get Brier loss 1. Score 2 × clamp(1 − model mean Brier / baseline mean Brier, 0, 1); if baseline loss is zero, award 2 only if model loss is zero. Report raw accuracy, balanced accuracy where both classes exist, coverage and Brier score. Exact hidden dates and labels remain private until replay closes. Grading is performed later from the archived evidence.
## Submission and AI usage evidence

Submit repository URL and final commit SHA using the instructor's designated channel before the deadline. Repository name `nvda-<ROLL_NO>`. Ensure instructor has read access. The API predictions are a separate automatic operational submission; a GitHub URL alone is not a prediction. All evidence is tied to your roll number.

Required logical files (additional files/layout are your choice):

```
README.md                 # start, test, train, architecture, limitations
PLAN.md                   # initial plan and its evolution
DECISIONS.md              # alternatives, risks, debugging, policy rationale
compose.yaml              # or docker-compose.yml
.env.example              # no real credentials
Dockerfile                # one or more build definitions
.github/workflows/        # CI/CD
.dvc/ and *.dvc or dvc.yaml
src/ and tests/
challenge.md              # individualized exercise and evidence
monitoring/               # Prometheus, Grafana, Alertmanager configs
evidence/                 # run exports, model/data manifest, receipts, traces
prompts.jsonl             # AI interaction log
submission.json           # identity and artifact locations
```

The `submission.json` object must contain `challenge_path` (normally `challenge.md`), and `roll_no`, `repo_url`, `plan_path`, `compose_path`, `test_command`, `train_command`, `evidence_path`, `prompt_log_path`, `model_manifest_path`, `ci_workflow_path`. The final SHA is submitted outside the file (a commit cannot contain its own SHA). Model manifest identifies model path/version/hash, training cutoff, dataset hash/DVC revision, MLflow run ID and validation metrics. If evidence is stored outside Git, supply authenticated read access or export it into the repository; never expose keys. Keep raw snapshots and local replay logs on persistent volumes; evaluator collects them after replay.

### Prompt submission format

Log substantive AI interactions as JSON Lines, one object per turn or tool-assisted coding request. Include actual prompts and responses (or redacted raw transcripts linked by path), including unsuccessful attempts and follow-ups. Redact API tokens, personal secrets and unrelated personal information. Do not submit hidden model chain-of-thought. Required keys:

```json
{"id":"P007","timestamp_utc":"2026-01-01T10:00:00Z","tool":"AI coding assistant","task":"data validation","prompt":"<actual prompt>","response":"<actual response or transcript path>","parent_id":"P006","decision":"<accepted/rejected/modified and why>","verification":"<test or command and observed result>","evidence_ref":"<commit, file or test log>"}
```

Record no-AI usage explicitly if you choose to work unaided; the instructor's prompt-quality criterion can then be met with an equivalent documented set of engineering queries/hypotheses and verification steps (no fabricated prompts). Quantity, verbosity and choice of vendor are not scoring criteria. A single large generated solution without evidence of verification is not strong evidence of prompt quality. Keep the log updated during the lab; include a brief reflection identifying what AI got wrong and how you tested or corrected it.

### Final checklist

- Final commit pushed and repository accessible; Compose boots with the documented configuration.
- Predictions sent automatically with roll number and correct event identity; no manual per-day action.
- Tests, CI run, DVC snapshots, MLflow artifacts, monitoring and alert evidence accessible.
- Data and model lineage, decision traces, prompt history and receipt records recoverable.
- No secret leakage, future data, hardcoded answers, or external market access during replay.
- Commercial limitations documented: uncertainty, data availability, drift and no guarantee of returns.

Your grade is based on executed behavior and evidence, not on claims in documentation. The feedback report will identify strengths, deductions, test failures, unsupported claims and practical next steps.

### Replay data and recording
The full development CSV has columns `date,open,high,low,close,volume`. The private replay continues after its final date. The instructor may introduce valid price-return, volatility or volume shifts and malformed records. During replay the API snapshot is authoritative; process its latest version rather than blindly appending duplicates. Submit a prediction or explicit abstention for every event via the authenticated API. A missed event is recorded as MISSED by the instructor, not submitted by students. The instructor will export one row per enrolled roll number and event, with the actual next-session direction, prediction, probability, status and provenance. Ground truth is computed by the instructor, never submitted by the student. Synthetic or invalid events are flagged and may be excluded from forecasting-skill marks; operational behavior remains assessable. No grading feedback is required before the lab ends. Live prediction collection takes place later at the announced session, not within the four-hour development period.

---

## Student implementation plan

**Status: Stages 1-3 complete; Stage 4 core tested; Stage 5 drift checks complete, 5 December 2026.** The instructor specification above is preserved. See [PLAN.md](PLAN.md) for verified progress and [stage evidence](evidence/stage-1.md). Trained models and local service tests exist; Docker/cloud deployment remains unverified. Commands in the implementation plan are targets unless explicitly marked verified.

### 1. Deliverable and requirement map

Build an unattended NVDA next-session direction service with probability output, reproducible training and auditable adaptation. Deliver an individual repository named `nvda-<ROLL_NO>`, its final pushed SHA, and a running deployment. The student's reported additional requirement is **at least seven consecutive days of cloud availability**; the written specification does not state this duration. Record the agreed start/end and keep the service running through replay and evidence collection if these occur later.

| Requirement | Implementation and evidence to produce |
|---|---|
| Planning and decisions | This README, `PLAN.md`, `DECISIONS.md`, real incremental Git history and debugging records |
| Data and DVC | Original instructor CSV plus genuinely changed snapshot, DVC revisions, hashes and retrievable cache |
| Supervised ML | Causal features, chronological evaluation, probability output and measured baseline comparison |
| MLflow | Initial and subsequent actual runs; parameters, metrics, artifacts, dataset revision, promotion lineage |
| REST API | All five prescribed inspection endpoints on container port 8000 |
| Autonomous agent | Event-driven policy with real tools, traces, automatic retraining and central evidence receipts |
| Containers and CI | Persistent Compose stack; push tests/build; main/release image published with SHA tag to GHCR |
| Monitoring | Real Prometheus metrics, provisioned Grafana panels, Alertmanager-to-Slack delivery evidence |
| Tests | Leakage, validation, contracts, duplicates, restart recovery, promotion/rejection and fallback |
| Submission | `challenge.md`, `prompts.jsonl`, `submission.json`, model manifest and accessible evidence |
| Optional bonus | Minikube deployment and scaling only after the mandatory stack works |

Airflow, an LLM, a customer UI and Kubernetes are not mandatory. Slack, central agent evidence and actual automatic model deployment are mandatory. Tool installation or configuration files alone do not satisfy the assessment.

### 2. Architecture and selected tools

| Component | Selected implementation | Reason |
|---|---|---|
| Language/API | Pinned Python dependencies; FastAPI, Pydantic, Uvicorn | Typed validation and straightforward required REST contracts |
| Market client | HTTPX calling instructor endpoints only | Timeouts, bounded retries and exact authenticated contract |
| Data/features | pandas, NumPy; explicit validation | Small daily OHLCV dataset; no extra data platform needed |
| Model | scikit-learn StandardScaler + LogisticRegression; compare a small HistGradientBoostingClassifier | Fast CPU training, probabilities, linear/nonlinear comparison |
| Data versioning | DVC with packaged cache for evaluator retrieval | No separate cloud credentials needed to reproduce the two snapshots |
| Experiment tracking | MLflow service, explicit SQLite backend and persistent artifact directory | Genuine tracking with limited operational overhead |
| Durable agent state | SQLite transactions, unique event keys and outbox tables | Survives restarts and supports idempotent submissions |
| Orchestration | One deterministic replay worker with a background training subprocess | Actual tool selection without paid LLM keys; polling remains responsive |
| Monitoring | Prometheus, Grafana, Alertmanager and Slack webhook | Required complete monitoring and alert route |
| CI/registry | GitHub Actions and GHCR | Tests/build on push; immutable commit-tagged published image |
| Hosting | Azure for Students credit-funded Ubuntu VM; Oracle Always Free fallback | Zero personal spending, retaining the required Compose deployment |

Compose services: `api`, `agent`, `mlflow`, `prometheus`, `grafana`, `alertmanager`. API and agent use the same application image. Agent has exactly one active instance; scaling it without ownership coordination risks competing decisions. Persist SQLite state, data, models, MLflow metadata/artifacts, monitoring state and evidence in named volumes. The API reads the durable model manifest and latest decision. An immutable artifact plus an atomically replaced manifest publishes promotions; each serving process reloads and acknowledges the new version. Expose worker metrics to Prometheus internally as well as the prescribed API `/metrics` endpoint; define one authoritative source per counter to avoid double counting.

```mermaid
flowchart LR
    CSV[Instructor CSV] --> DVC[DVC snapshots]
    DVC --> TRAIN[Training and evaluation]
    TRAIN --> ML[MLflow and model artifacts]
    MARKET[Instructor replay API] <--> AGENT[Policy agent and durable outboxes]
    AGENT --> TRAIN
    ML --> GATE[Quality gate and atomic promotion]
    GATE --> MODEL[Serving model manifest]
    MODEL --> AGENT
    AGENT --> STATE[SQLite and evidence volumes]
    STATE --> API[FastAPI inspection API]
    API --> PROM[Prometheus]
    AGENT --> PROM
    PROM --> GRAF[Grafana]
    PROM --> ALERT[Alertmanager]
    ALERT --> SLACK[Slack]
```

### 3. APIs and plug-and-play configuration

**Do not use Yahoo Finance, Alpha Vantage or another market provider.** Offline reads only the instructor CSV and locally authored mock fixtures. Replay uses the instructor's `MARKET_API_URL` base URL with bearer authentication:

| Method/path | Purpose |
|---|---|
| `GET /v1/session` | Session identity, phase, event, deadline and polling interval |
| `GET /v1/bars?limit=750` | Current authoritative visible snapshot |
| `POST /v1/predictions` | One accepted prediction/abstention per event; retain receipt |
| `POST /v1/agent-events` | Drift checks, failures and complete model lifecycle evidence |

Our FastAPI serves `GET /health`, `/ready`, `/prediction/latest`, `/metrics`, `/agent/status` with the exact minimum responses above. No public prediction-write endpoint is required. Document agent states `STARTING`, `WAITING`, `PROCESSING`, `CLOSED`, `FINISHED`, `ERROR`; persist actions using the instructor enum. Training status is separate so training never stops polling.

Provide `.env.example` containing **all** required keys, including `MARKET_API_URL` (omitted from the runtime table above but explicitly required elsewhere), plus documented student defaults. Real `.env`, tokens and Slack webhook remain ignored. Explicitly map environment variables into each Compose service; a project `.env` alone does not inject them into a container. Instructor connection settings must never override frozen drift/promotion policy.

Intended evaluator workflow after implementation:

1. Check out the submitted SHA and recover the packaged DVC cache, CSV and initial model artifacts using the documented bootstrap procedure.
2. Place the private instructor `.env` in the repository root. Mount the development CSV at the documented container path. Persist student-owned Slack configuration separately so replacing `.env` with four instructor keys does not erase it.
3. Run `docker compose up --build -d`. If the four-key instructor file omits `DATA_MODE`, Compose will infer replay only when URL, token and session are all present; with none present default to offline. Partial credentials fail clearly; explicit `DATA_MODE` takes precedence. Test this behavior before submission.
4. Replay starts automatically, loads a verified initial model or safely abstains when unavailable, and resumes pending outboxes. No manual forecast command or model selection.
5. Inspect with `docker compose ps`, `docker compose logs`, and the five API endpoints. `docker compose down` preserves named volumes.

Planned single commands: `docker compose run --rm api python -m pytest` and `docker compose run --rm api python -m src.train`. Training selects the mounted CSV offline and validated currently visible data in replay. Initial offline training/bootstrap must not require central credentials. Document exact artifact retrieval before calling this workflow plug-and-play.

### 4. ML, data and causal evaluation

Use return lags (1, 2, 5 sessions), trailing 5/20-session return means and volatility, intraday range, open-to-close return, and trailing volume ratios. Every feature at t uses observations no later than t. Fit preprocessing only on each training fold. Do not forward/backfill across malformed observations or drop invalid dates and accidentally create a different next-session target. Preserve the raw received snapshot before normalization, including repaired snapshot history.

Label t as `close[t+1] > close[t]`, ties DOWN; the final visible row stays unlabeled. Exclude transitions with invalid endpoints or unknown adjacency. Use ordered 60/20/20 development partitions when sample size permits: compare models using walk-forward folds in the first 80%, reserve the last 20% for an untouched initial report. Purge boundary training labels whose next observation lies in validation/test. Freeze model/feature choices after development. Replay labels enter training only when their target bar becomes visible. `trained_through` is the latest observation date used in fitting, including label prices and preprocessing.

Report Brier score (primary probability metric), accuracy, balanced accuracy when defined, coverage and sample counts. Compare against a past-only historical UP fraction, clipped to [0.05, 0.95], using at most 60 valid labeled transitions. Never promise profitable trading or a minimum accuracy without measured evidence. Do not tune on the private replay.

DVC must contain two recoverable snapshots, not just two pointer files. Archive initial and changed CSV versions with actual hashes; package an accessible cache bundle and restoration instructions if data redistribution is permitted. Otherwise arrange instructor-readable storage before submission. MLflow logs each genuine training attempt, including rejected candidates, data/DVC identity, Git revision, training cutoff, metrics, feature schema and model artifact. SHA-256 the actual serialized model bytes. Compute input hashes using the specification's exact canonical JSON algorithm; do not substitute a CSV hash.

### 5. Proposed drift and promotion policy

These are **proposed engineering choices**, to verify on the supplied CSV and freeze in source before submission. Record any development change and reason in `DECISIONS.md`; runtime `.env` cannot tune them during replay.

- Validate dates, uniqueness, chronology, finite positive prices, OHLC consistency, nonnegative integer volume and event identity. Malformed input raises data-quality evidence and a safe abstention; it is not statistical drift.
- Data drift: compare the latest 30 valid observations with 120 preceding valid observations using two-sample KS tests on daily return, trailing volatility and `log1p(volume)`. Trigger when at least two features have KS statistic > 0.30 and p-value < 0.01. Insufficient history records `INSUFFICIENT_HISTORY` rather than invented drift.
- Performance bias: after 30 newly matured valid predictions, trigger if their mean Brier exceeds the matched causal baseline by > 0.05. Exclude unobserved or invalid labels; do not treat them as losses for adaptation. Still report full operational coverage separately.
- Each newly actionable detector episode creates one durable retraining request; persist deduplication per detector and clear the episode only when the detector clears or a new post-attempt measurement window forms. An ongoing blocked request resumes automatically when labels become sufficient.
- Candidate uses up to 750 currently visible valid observations with at least 120 labeled examples; reserve the latest 30 labeled transitions as a chronological gate, with boundary purging and both classes in fitting. If requirements fail, record blocked training and retry on new safe labels.
- On the same gate, evaluate the candidate, incumbent and causal baseline. Require finite probabilities, reloadable artifact, valid provenance, candidate Brier <= baseline Brier and at least 0.005 lower than incumbent Brier. A missing incumbent requires only the baseline and integrity gates. Record actual values and pass/fail for every criterion.
- A passing candidate automatically becomes the actual serving version; keep the previous artifact. A failing candidate stays recorded in MLflow and leaves the incumbent serving. A post-promotion load/integrity failure restores the last verified artifact and emits evidence. If no safe model exists, abstain with the prescribed reason.

This gate intentionally favors stable improvements and may reject many candidates; demonstrate a genuine pass and rejection using controlled development fixtures, clearly separated from real NVDA evaluation. Freeze final thresholds only after testing sensitivity and recording the rationale. Training runs in the background; prediction uses the incumbent while safe, otherwise submits a justified abstention before deadline.

### 6. Replay reliability and evidence

For every new OPEN, fetch the authoritative bars and verify session/event/as_of identity; re-poll on a race. Never calculate the next trading date yourself. Archive input, validate, settle matured outcomes, check drift, select predict/abstain, and persist the exact payload **before** POST. Use a SQLite unique key `(session_id, roll_no, event_id)` and durable outbox. After timeout, resend the identical envelope; acceptance requires a server receipt. Maintain the required per-attempt `predictions.jsonl` and local `agent_events.jsonl`.

Retry network/503/429 only within the relevant deadline and honor Retry-After. Treat 401/403 as configuration failures; 422 as contract failures; 409 as stale/conflict requiring reconciliation rather than a changed prediction. Persist central evidence payloads with unique evidence IDs and receipts in `agent_receipts.jsonl`; upload asynchronously so evidence does not delay forecasts. Send DRIFT_CHECK for every processed event plus all required validation and lifecycle records. FINISHED retrieves final bars, settles valid outcomes, stops forecasts, and continues outstanding evidence delivery until `evidence_deadline_utc`. Do not invent MISSED or submit truth.

### 7. Free cloud hosting and seven-day operation

**Budget: zero personal spending.** Paid DigitalOcean is no longer selected. Preferred hosting is an eligible **Azure for Students** subscription: $100 credit valid for 12 months, no credit card required. Use the credit for a modest Ubuntu VM (target at least 2 vCPU/4 GiB RAM, subject to load tests) and account for disk/network costs as well as compute. Check the account's actual eligibility, remaining credit and combined estimate before deployment; do not upgrade to paid billing. [Azure for Students](https://azure.microsoft.com/en-us/free/students).

Fallback: **Oracle Always Free Ampere A1**, currently 2 OCPUs/12 GB total for Always Free tenancies. Provision only within displayed free quotas. Home-region capacity can be unavailable and Oracle may reclaim idle VMs. ARM-compatible application/supporting images and CI builds must be verified. This is a free-tier candidate, not a guaranteed seven-day uptime promise. [Oracle Always Free documentation](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm).

Another eligible option is **Google Cloud's $300/90-day free trial** with a sufficiently sized VM. Remain on the trial account without a paid upgrade and ensure credit/expiry covers replay; resources stop when the trial ends or credit is exhausted. This is temporary credit-funded hosting. [Google Cloud Free Program](https://docs.cloud.google.com/free/docs/free-cloud-features).

**Render and Koyeb free web instances are not selected for the complete stack.** Render sleeps after 15 minutes without inbound traffic and free services have no persistent disk. Koyeb free instances have 512 MB RAM, scale to zero after one hour without traffic and do not support persistent volumes. Those restrictions conflict with our unattended polling and durable-state design. [Render limitations](https://render.com/docs/free), [Koyeb limitations](https://www.koyeb.com/docs/reference/instances).

Use the same Compose stack on the chosen VM; no resources have been provisioned. A university-provided cloud VM is also acceptable if the instructor supplies one with sufficient resources and access.

- Pin dependency and supporting image versions/digests; recover data/models and supply private environment settings before starting.
- Configure restart policies, Docker startup, persistent volumes, health checks and worker heartbeat alerts. Test restart recovery and serving-model reload under training load.
- Keep MLflow, Prometheus and Alertmanager private; restrict Grafana. Preserve host port 8000 for evaluator access through firewall allowlisting or SSH. Add HTTPS if a public URL is required. The replay client needs outbound HTTPS.
- Provision Grafana panels and actual Alertmanager-to-Slack alerts. Preserve redacted delivery evidence.
- Back up state consistently and artifacts off the VM; test restoration. Never delete assessment volumes with `docker compose down -v`.
- Collect UTC start/end, external uptime observations, access instructions, pinned image digest and incident records for at least seven consecutive days. Keep the deployment through replay/evidence collection if later. Confirm when the instructor wants that week to begin.

### Stage progress

There are **8 stages**, tracked with completion evidence in [PLAN.md](PLAN.md). Stages 1-2 are complete: 17 data tests pass, both DVC snapshots restore in fresh clones with matching hashes, and the full NVDA subset validates. Stage 3 training/MLflow is complete; Stage 4 core is locally tested; Stage 5 drift is tested. Full monitoring, Docker/cloud verification and submission remain pending. Each stage report states completed work, verification, remaining work and next stage.

### 8. Four-hour implementation and acceptance plan

| Minutes | Work | Exit evidence |
|---|---|---|
| 0-15 | Save initial plan, decisions, configuration contract, prompt log | Initial planning commit |
| 15-50 | CSV validation, causal labels/features, DVC snapshots | Leakage/quality tests and recoverable versions |
| 50-90 | Baseline, models, chronological evaluation, MLflow | Actual initial/subsequent runs and model manifest |
| 90-140 | API, mock replay, durable agent, receipts and evidence outboxes | Autonomous multi-event mock run and restart recovery |
| 140-175 | Drift, background retraining, gate and reload | Automatic pass, rejection, blocked-resume and fallback tests |
| 175-205 | Compose persistence, monitoring, Slack | Fresh stack boot and actual redacted alert receipt |
| 205-225 | GitHub Actions, SHA-tagged GHCR image, cloud smoke test | Successful CI/publication and reachable VM |
| 225-240 | Individual exercise, evidence audit, documentation and freeze | `challenge.md`, final pushed SHA and submission manifest |

Prepare permitted cloud/Docker/Slack infrastructure before the clock; follow instructor rules about when solution work may begin. This is an aggressive schedule. Preserve mandatory behavior before attempting Kubernetes or extra model families. The CSV and exercise are not yet available, so neither can be completed honestly now.

Acceptance tests must cover: offline makes zero central requests; four-key replay configuration starts automatically; invalid OHLC/duplicates/future labels; exact probability/direction/hash contracts; event races; identical retry after lost receipt; restart before/after acceptance; deadlines and 429; rejected/passing candidates and serving reload; blocked retraining resumes; final label settlement and evidence cutoff; DVC recovery on a fresh checkout; real MLflow runs; required metrics and actual Slack delivery; no secrets in logs or published artifacts.

### 9. Commit details and documentation discipline

The specification requires a plan retained in Git history and meaningful incremental commits. It does **not** require pasting every diff into README. Maintain this human-readable ledger with actual SHA, scope, validation result and evidence link when each change exists. Use `git log --oneline --reverse` to audit the complete history. Do not manufacture commits or claim a test passed before running it.

| Actual SHA | Status | Scope | Validation/evidence |
|---|---|---|---|
| `0bf671a` | Existing upstream commit | Instructor specification and environment example | Read during planning; no implementation present |
| `66f4162` | Completed local commit | Initial plan, decisions, environment template, secret exclusions and current AI request log | Whitespace checks; [Stage 1 evidence](evidence/stage-1.md) |
| `6661a70` | Completed local commit | Validation, causal features/labels and canonical hash | 13 tests passed at that commit; [Stage 2 evidence](evidence/stage-2.md) |
| `b76e7ca` | Completed local commit | Extract supplied NVDA data and document instructor access | 16 tests passed |
| `f11b9bf` | Completed local commit | Initial 1,000-session DVC snapshot and packaged data | Initial snapshot recovered and hash verified |
| `2a8a3fc` | Completed local commit | Expanded 1,259-session DVC snapshot and packaged data | Changed snapshot recovered and hash verified |

Proposed future sequence (not completed):

1. `docs: record initial plan and architecture decisions`
2. `feat: validate and version causal training data`
3. `feat: train and track evaluated probability models`
4. `feat: add inspection API and persistent replay agent`
5. `feat: automate drift retraining and safe model promotion`
6. `ops: add persistent compose monitoring and Slack alerts`
7. `ci: test build and publish commit-tagged image`
8. `docs: record cloud verification challenge and final evidence`

Each commit description should explain the concrete behavior and tests actually run. Keep debugging failures and fixes in `DECISIONS.md`, plan evolution in `PLAN.md`, and actual redacted AI requests/responses in `prompts.jsonl`. The final SHA belongs in the external submission, not in a self-referential `submission.json`. Fill every required manifest field from actual artifacts; no placeholder model hashes or fake receipts.

### 10. Inputs still needed and limitations

Available data: `../all_stocks_5yr.csv`, reproducibly filtered to the required NVDA-only schema. Roll number `23i-0006` is configured; a private Slack webhook file is present but delivery is unverified. Still needed: individual submission repository/instructor access, eligible free cloud account, and the individualized exercise. Later replay needs the four instructor connection settings and announced event/evidence times. Confirm whether the reported seven-day availability begins at submission or replay and what cloud access the evaluator expects; implementation can proceed with the design above meanwhile.

Predictive skill is uncertain, this is not investment advice, one VM has a single point of failure, and a four-hour build requires strict scope. Reliable evidence and safe operation matter even when forecasts are wrong. Source and decision thresholds freeze at submission; only connection configuration and autonomous data/model state may change afterward.

### 11. Reference documentation

- [Docker Compose environment handling](https://docs.docker.com/compose/how-tos/environment-variables/) and [precedence](https://docs.docker.com/compose/how-tos/environment-variables/envvars-precedence/): explicitly map variables and test instructor-file replacement.
- [MLflow self-hosting](https://mlflow.org/docs/latest/self-hosting/): use persistent metadata and artifacts with an explicitly configured backend.
- [Azure for Students](https://azure.microsoft.com/en-us/free/students), [Oracle Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), and [Google Cloud Free Program](https://docs.cloud.google.com/free/docs/free-cloud-features): verify eligibility and quotas before deployment.

## Verified local Stage 2 commands

These commands work now with Python and do not require cloud access or instructor API credentials:

```powershell
python -m unittest discover -s tests -v
python -m src.prepare_data ../all_stocks_5yr.csv
python -m src.data data/nvda.csv
```

The Stage 2 data tests now pass 17 tests using fabricated fixtures. Extraction from the supplied parent-workspace CSV yields 1,259 valid NVDA rows and 1,238 labeled feature rows; the source remains unchanged. These real-data validation results do not establish model quality. See [Stage 2 evidence](evidence/stage-2.md) for requirement-by-requirement status. Both DVC snapshots and real-data validation are verified; Compose/test/train deployment commands above remain planned. `.env.example` is the maintained template; upstream `env.example.txt` is retained as supplied.

## Instructor access and Slack requirements

Use an individual submission repository named `nvda-<ROLL_NO>`, as required above. This local clone still points to the source repository; local commits are not uploaded submissions. Before submission, push to the chosen student-owned repository and verify its URL and final SHA.

Invite the instructor as a **collaborator** using repository Settings > Collaborators > Add people, then verify the invitation is accepted. A contributor listing is a record of contributions, not an access grant. Use the instructor's actual GitHub username; do not assume the source repository owner is the intended invitee. [GitHub collaboration instructions](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository). No invitation has been sent.

Before handoff, verify instructor access to:

- Repository code, complete commit history, plan, decisions, tests, challenge and prompt logs.
- Both actual DVC snapshot contents/cache, not only Git-tracked pointers. If remote storage is used, repository access alone does not grant storage access.
- Real MLflow run exports, serialized models and provenance manifest with hashes.
- GitHub Actions results, published image and any required private registry permissions.
- Cloud API/access instructions and persistent replay evidence, including predictions, agent events and central receipts.

**Slack is mandatory alert delivery**, separate from repository sharing and central prediction submission. The route is metrics -> Prometheus alert rule -> Alertmanager -> approved Slack channel. Keep the incoming webhook in `.secrets/slack_webhook_url` so the instructor's replacement `.env` cannot erase it. Trigger an actual data-quality or drift alert, and retain redacted evidence of rule firing, routing and delivery. A Slack account/channel alone is not proof. The README says the instructor arranges Slack test access before the lab, and also permits an approved destination or the student's test workspace. [Alertmanager integrations](https://prometheus.io/docs/alerting/latest/integrations/). No Slack message has been sent.

## Verified DVC retrieval (Stage 2 complete)

Both historical data versions are packaged as actual DVC objects in `artifacts/dvc-store`, with a relative default remote in `.dvc/config`. After cloning, install `requirements-data.txt` and run:

```text
python -m dvc pull
python -m src.data data/nvda.csv
python -m src.verify_data_versions
```

Use the project virtual environment's Python. The complete CSV restores without the original all-stock file or separate storage credentials. The verification command checks initial/changed revisions in separate fresh local clones with empty caches. See [Stage 2 evidence](evidence/stage-2.md), [version hashes](evidence/data-versions.json), and [recovery results](evidence/data-recovery.json). The packaged store must remain Git-tracked and byte-preserved. These are local verified commits; instructor access still requires pushing the submission repository. [DVC retrieval documentation](https://doc.dvc.org/command-reference/pull).

## Working local service and current limits

Install `requirements.txt` in a Python 3.14 environment. From the repository root:

```powershell
.venv/Scripts/python.exe -m src.api
```

Open `http://localhost:8000/docs`, `/health`, `/ready`, `/metrics`, `/agent/status`. Offline mode loads the packaged evaluated model and makes no instructor requests. Before the first replay event, `/prediction/latest` returns 404 as required. Local startup uses process environment variables; Compose reads the private project `.env` and forwards the documented keys.

For replay, configure `ROLL_NO`, `MARKET_API_URL`, `MARKET_API_TOKEN`, `SESSION_ID` and `DATA_MODE=replay`. If a four-key instructor file omits DATA_MODE, complete credentials infer replay. The listener starts automatically. Keep one API worker; its replay agent owns the durable outboxes. Runtime logs, model changes, snapshots and receipts persist under EVIDENCE_PATH. State is scoped by session; prediction keys include session/event.

Core deployment target:

```text
docker compose up --build -d
docker compose run --rm api python -m unittest discover -s tests -v
docker compose run --rm api python -m src.train
```

Dockerfile/Compose and the five-service monitoring configuration are written and YAML parses, but Docker is unavailable here, so image build/Compose boot has not been verified. An actual Slack alert, CI publication and cloud uptime are still required before final submission. Offline training works; replay CLI training is deliberately rejected until its visible-data command path is finished. Automatic drift training uses only the validated visible snapshot in a background worker.

## Stage 3 results and Stage 4/5 evidence

Actual initial/subsequent training and four model-comparison child runs were logged in MLflow. Logistic regression won chronological development-fold Brier on both snapshots. The full snapshot holdout has 248 examples: accuracy 0.552419, Brier 0.244228, baseline Brier 0.249895. The initial snapshot has 196 examples: Brier 0.245476, baseline 0.245784. These are historical results, not private replay scores or profit claims. Neither artifact was refitted on its holdout.

Model bytes, evaluation reports, holdout predictions and actual MLflow run exports are Git-packaged under `artifacts/models`. [Latest model manifest](evidence/model-manifest.json), [training verification](evidence/training-verification.json), and [service test output](evidence/service-tests.json) identify the actual runs and checks. `python -m src.verify_training` checks hashes and recomputes predictions/metrics from the DVC data.

Drift uses 30 recent versus 120 reference feature observations: at least two of return, volatility and log-volume require KS >0.30 and p<0.01. Performance bias requires 30 matured outcomes and excess Brier >0.05. Invalid observations are validation failures, not distribution drift. A new episode or 30 new sessions while still drifting queues retraining; identical polling does not create a new request. Challengers need at least 120 labeled feature rows, a purged 30-row gate, baseline-or-better Brier and at least 0.005 improvement over the incumbent. Passing artifacts replace the serving manifest; rejected artifacts retain the incumbent. Synthetic tests exercise actual promotion and rejection. Blocked-resume/rollback and live deadline/evidence-cutoff behavior need further verification.

Agent state strings: STARTING, OFFLINE, WAITING, OPEN, CLOSED, FINISHED, ERROR. Actions use the instructor enum. Polling remains independent of the training executor.

## Configure the Slack incoming webhook

1. Create `#mlops-alerts` and ensure your instructor can access that channel. Workspace membership alone does not grant access to private channels.
2. Visit https://api.slack.com/apps and create an app for your workspace (name suggestion: NVDA MLOps Alerts).
3. In the app, open Incoming Webhooks and enable Activate Incoming Webhooks.
4. Select Add New Webhook to Workspace, choose the alerts channel and authorize.
5. Keep the webhook separate from the instructor's replaceable `.env`. In the repo root run `New-Item -ItemType Directory -Force .secrets` in PowerShell. Open `.secrets/slack_webhook_url` in your editor and paste the **URL alone on one line** (no `SLACK_WEBHOOK_URL=` and no quotes). This ignored folder is mounted read-only into Alertmanager, which uses `api_url_file`. Do not commit, screenshot or send the URL in chat.
6. Set a private `GRAFANA_ADMIN_PASSWORD` in `.env` and run `docker compose up --build -d`. Verify `docker compose ps`, `http://localhost:8000/metrics`, Prometheus at `http://localhost:9090/targets`, Alertmanager at `http://localhost:9093`, and Grafana at `http://localhost:3000` (NVDA MLOps dashboard). The monitoring UIs bind only to localhost; use an SSH tunnel on a VM.
7. Trigger a **real test alert** through Prometheus: from the host, run `docker compose stop api`, wait around 90 seconds for `NvdaServiceDown` to fire and the group delay to elapse, confirm the alert in Prometheus and a message in your Slack channel, then run `docker compose start api`. Record a redacted screenshot or timestamp in `evidence/`. This interrupts the API briefly; use an isolated test period, never an active replay. An alternative during replay is to wait for a genuine drift/data validation alert.
8. Restart the stack with `docker compose down` then `docker compose up -d` and confirm Grafana, Prometheus, Alertmanager, MLflow and API state persist. `down` without `-v` preserves named volumes. Actual delivery and restart checks have not run in this workspace because Docker and the private webhook are not available here.

[Slack's official incoming-webhook instructions](https://docs.slack.dev/messaging/sending-messages-using-incoming-webhooks/).

## Render Free prediction demo (one Docker web service)

The student-selected free public demo uses `Dockerfile.render` through `render.yaml`. Render builds the image directly from a pushed GitHub repository; uploading a Docker image is unnecessary. This image contains only FastAPI, the pinned scientific runtime, the verified model, and the packaged historical NVDA CSV. It starts one process on Render's `PORT` and exposes `GET /health`, `GET /ready`, `GET /predict`, `POST /predict`, and `/docs`. The GET prediction is explicitly a **fixed 2018 historical example**, not a current live stock forecast. POST accepts `{"bars":[...]}` with 21–1500 ordered NVDA OHLCV rows (`date,open,high,low,close,volume`) and returns the next-session UP probability and direction. No credentials are needed for this demo.

To try the API locally from PowerShell when Docker is available inside WSL:

```powershell
cd "D:\SEM 7\MLOPS Project\mlops_fall_26_open_lab"
wsl --user root --exec docker build -f Dockerfile.render -t nvda-render:local .
wsl --user root --exec docker run --rm -d --name nvda-render-demo -p 10000:10000 nvda-render:local
Invoke-RestMethod http://localhost:10000/ready
Invoke-RestMethod http://localhost:10000/predict
wsl --user root --exec docker stop nvda-render-demo
```

For Render: the project is pushed to [MasabTahir732/nvda-23i-0006](https://github.com/MasabTahir732/nvda-23i-0006). Connect that repository in Render, choose **New > Blueprint** so `render.yaml` creates one Free Docker web service, and wait for its build and `/ready` health check. Then open `https://YOUR-SERVICE.onrender.com/predict` and `/docs`. If creating a Web Service manually, choose Docker, root directory of this repository, `Dockerfile.render`, Free instance and health path `/ready`. The local `.env` and `.secrets` are excluded from the build and must not be uploaded. [Render's Blueprint Docker fields](https://render.com/docs/blueprint-spec) and [free hosting limits](https://render.com/docs/free) describe this setup.

Render Free sleeps after 15 idle minutes, may take about a minute to wake, and has an ephemeral filesystem. This public demo cannot preserve replay receipts or continuously poll the instructor API. The full monitoring/replay assignment still needs the original persistent Compose stack on an eligible always-on host; see `STATUS.md` for the exact remaining work. A live Render URL and Docker image build are not yet verified at the time of writing.
