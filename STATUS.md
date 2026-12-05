# Project status

Last updated: 2026-12-05 (Asia/Karachi). This is the running checklist; update it after every verified milestone. Overall assignment progress is an estimate of **90%**, not a grading claim. The Render prediction demo is separately tracked below.


## Public deployment verified

- Render URL: https://nvda-23i-0006.onrender.com; API docs at `/docs`.
- Public health, readiness, agent status, metrics and docs returned 200. `/prediction/latest` correctly returned 404 before the first replay event. All 12 live prediction checks passed, including valid/invalid POST requests and model identity/hash. See `evidence/render-http-verification.json` and `evidence/render-deployment.json`.
- Mode is offline until instructor connection configuration is supplied. No central evaluation predictions were sent during these checks.
- GitHub backend run `47500415715` for `7f72d255d46ada1153a0657415053b44398fccf9` succeeded, including image tests and GHCR publication. Image: `ghcr.io/masabtahir732/nvda-23i-0006:sha-7f72d255d46ada1153a0657415053b44398fccf9` (also `latest`).
- GitHub Slack workflow `47500080697` succeeded and its redacted evidence is exported in `evidence/github-slack`.
- Repository variable `PUBLIC_SERVICE_URL` now points to the Render service. Hourly health/readiness evidence is configured; a complete week has not elapsed.
- Added a root redirect to API docs after discovering that the bare URL returned 404. The next Render auto-deploy will include it.
- Remaining: instructor's actual individualized exercise for `challenge.md`, later live replay with instructor URL/token/session, and the actual observation period. Render Free persistence/sleep constraints remain documented in `DECISIONS.md`.

## Latest verified delivery checkpoint

- Full replay image `nvda-replay:local` built successfully. Its own packaged source passed **35 tests**; see `evidence/replay-final-image-tests.txt`.
- Added blocked-retraining/resumption, concurrent event serving, evidence receipt recovery, corrupt-artifact rollback and corrupt-pointer rollback regression tests. Fixed rollback to preserve the valid fallback and serialize promotion/rollback with one lock.
- Three separate containers sharing a named volume proved pending-payload survival, identical retry after a lost receipt, one accepted count, and retained receipts/raw snapshots. See `evidence/replay-container-persistence.json`.
- Prometheus/Grafana/Alertmanager/MLflow containers started. The private webhook's group access was corrected; Alertmanager recorded one Slack notification and zero failures afterward (`evidence/slack-delivery-after-fix.json`).
- GitHub authentication verified as `MasabTahir732`; `SLACK_WEBHOOK_URL` stored as an encrypted repository Actions secret. The populated local `.env.example` edit is excluded from publication; the tracked public template remains the existing blank template.
- README now documents implemented behavior, a planning table, evaluation setup and deployment commands. `submission.json` is present. `challenge.md` awaits the actual individualized instructor prompt.
- Source pushed to GitHub. The GitHub Slack workflow `47500080697` succeeded; evidence is exported under `evidence/github-slack`. The first backend CI run built/tested successfully but GHCR denied its final manifest; single-platform publication is being verified. Public Render deployment and the actual week of availability remain unverified.

## Current delivery stages (WSL checkpoint, 5 December 2026)

Teacher clarification: deploy a live backend prediction service. The sequence below tracks that delivery while preserving the full assignment checklist.

| Delivery stage | Work | Status |
|---|---|---|
| A. Backend Docker image | Build `Dockerfile.render`, standalone Compose, prediction checks and restart/model reload | **Verified locally.** Image `nvda-backend:local`; 18 data/model tests; 12 HTTP checks passed both before and after restart. Backend running on http://localhost:8000. |
| B. Drift and retraining verification/integration | Verify blocked retraining resumes, rollback and predictions during training; connect lifecycle to the backend used for replay | **Verified locally.** Full replay image passes 35 tests and separate-container receipt recovery. `render.yaml` now selects the full backend. |
| C. Public backend deployment | Deploy the intended backend, record URL, verify health/docs/prediction and model identity | Pending. Existing Render configuration targets the lightweight prediction service. |
| D. CI/CD | Automated tests/build, versioned published image and successful run evidence | Pending. |
| E. Assignment closeout | Remaining monitoring/Slack/replay checks, individualized exercise, prompt audit, submission.json and final SHA | Pending; instructor credentials and exercise supplied later. |

Stage A commands:

```bash
docker compose -f compose.backend.yaml up --build -d
python3 scripts/verify_backend.py
```

Evidence: `evidence/backend-docker-verification.json`, `evidence/backend-unit-tests.txt`, and `evidence/backend-http-{before,after}-restart.json`. This proves local saved-model serving and model reload; it does not prove public availability, receipt persistence or autonomous replay.

Drift policy already in `src/adaptation.py`: compare 30 recent feature rows against 120 reference rows; trigger when at least two of return, volatility and log-volume have KS > 0.30 and p < 0.01. Performance drift needs 30 matured outcomes with excess Brier > 0.05. Retraining is queued in a background executor. Candidates require at least 120 labeled rows and a 30-row chronological quality gate; candidate Brier must beat or match the baseline and improve on the incumbent by at least 0.005. Passing candidates replace the serving model; rejected candidates retain it. Blocked-resume and rollback code exist but still need focused verification.

## What the instructor requires and what exists

| Stage | Required result | Done and evidence | Still needed |
|---|---|---|---|
| 1. Plan | README plan, decisions, commit history, prompts | README, PLAN.md, DECISIONS.md and incremental commits exist; roll `23i-0006` configured; own repository created and pushed | Final prompt audit and instructor collaborator access |
| 2. Data/DVC | Valid NVDA OHLCV, causal features, two retrievable versions | Supplied multistock CSV filtered to 1,259 NVDA rows; 1,000-row and 1,259-row DVC snapshots recovered and hash checked from fresh clones; `evidence/stage-2.md` | Confirm adjustment policy with instructor if requested |
| 3. Training/MLflow | Two genuine runs, chronological evaluation, reproducible model | Two parent and four comparison MLflow runs; model artifacts verified against archived holdout predictions; `evidence/training-verification.json` | Host/access to MLflow UI if evaluator requires live inspection |
| 4. Replay API | Inspection routes, autonomous instructor replay, exact retry and receipts | FastAPI, SQLite pending decisions, snapshot archives, mock replay tests; 28 tests passed before Render changes | Live instructor API test; event/deadline edge checks; durable cloud deployment |
| 5. Drift/lifecycle | Measured drift, actual retraining, quality gate, promotion and fallback | Drift and synthetic passing/rejected adaptation tests exist | Blocked-resume, rollback and replay cutoff verification; live evidence |
| 6. Monitoring/Slack | Persistent full stack, Prometheus/Grafana, actual Slack alert | Five-service Compose, dashboard, rules, ignored private webhook file configured; `evidence/stage-6.md` | Full Compose boot, redacted Slack alert receipt, restart persistence |
| 7. Cloud/CI | Published image, accessible service for assessment, CI and restart evidence | Own GitHub repo `MasabTahir732/nvda-23i-0006` created and pushed; Render Free Docker backend definition and prediction demo prepared | Public deployment URL, live checks and CI/image publication; local image build/test now verified |
| 8. Submission | Exercise, final audit, `submission.json`, final SHA | Requirements mapped in README | Instructor exercise, challenge.md, full prompt/evidence audit and submission file |

## Render Free prediction demo

- Scope: one public Docker web service for `/health`, `/ready`, `/predict` (GET historical example and POST caller-supplied NVDA bars), and `/docs`. It loads the verified packaged model directly and does not require Prometheus, Grafana, MLflow server or instructor credentials.
- Added: `Dockerfile.render`, `render.yaml`, `requirements-serving.txt`, `src/render_api.py`, and focused API tests. The image was successfully built and started in WSL; see the current delivery stages and Docker verification evidence above.
- Local API check: GET `/predict` returned `200`, `as_of=2018-02-07`, `model_version=nvda-7229fea7841b`, `probability_up=0.6306845580768223`, and `direction=UP`. This is a fixed **historical example**, never a current stock forecast.
- Hosting limits: Render Free sleeps after 15 minutes without inbound traffic, may take about one minute to wake, and loses local writes on restart. It cannot independently satisfy continuous instructor polling, durable receipts or the original full-stack monitoring rubric. The original Compose design remains for those requirements.
- Tests: `python -m unittest discover -s tests -q` passed 30 tests. `render.yaml` parses and declares exactly one Free service; the packaged DVC data hash and model path match the manifest.
- Local image build, health/readiness, GET and POST predictions, invalid-input rejection, and restart/model reload are verified. Public deployment has not happened yet. Drift/retraining integration is a separate next stage.

## Secrets and identity

- Public `.env.example` and `env.example.txt` contain roll `23i-0006` and an empty Slack placeholder.
- Private `.env` holds local configuration; `.secrets/slack_webhook_url` holds the actual webhook. Both are Git-ignored; `.secrets` is excluded from Docker build context.
- No instructor URL, token or session has been supplied. No live Slack alert was sent.
- A webhook URL was briefly placed in tracked `.env.example` in the worktree and was removed **before commit or push**. It also appeared in a local tool diff output. Rotate that webhook in Slack; place the replacement only in ignored `.secrets/slack_webhook_url`.

## Recent commits

- `1e63c13` — add Render image, prediction API and status tracker; pushed to own GitHub repo.
- `247298c` — configure roll number and private webhook instructions.
- `edbcca9` — add monitoring and Slack alert route.
- `934e260` — replay API, drift adaptation and base Compose.
- `17f675e` — package verified MLflow models.
- Earlier DVC, training and planning commits remain in Git history (`git log --oneline`).

## Update rule

After each change, record the date, exact check that passed, remaining work, and commit here. A file's existence alone is not completion evidence. Never copy webhook or instructor tokens into this file.
