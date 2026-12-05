# Project status

Last updated: 2026-12-05 (Asia/Karachi). This is the running checklist; update it after every verified milestone. Overall assignment progress is an estimate of **65%**, not a grading claim. The Render prediction demo is separately tracked below.

## What the instructor requires and what exists

| Stage | Required result | Done and evidence | Still needed |
|---|---|---|---|
| 1. Plan | README plan, decisions, commit history, prompts | README, PLAN.md, DECISIONS.md and incremental commits exist; roll `23i-0006` configured; own repository created and pushed | Final prompt audit and instructor collaborator access |
| 2. Data/DVC | Valid NVDA OHLCV, causal features, two retrievable versions | Supplied multistock CSV filtered to 1,259 NVDA rows; 1,000-row and 1,259-row DVC snapshots recovered and hash checked from fresh clones; `evidence/stage-2.md` | Confirm adjustment policy with instructor if requested |
| 3. Training/MLflow | Two genuine runs, chronological evaluation, reproducible model | Two parent and four comparison MLflow runs; model artifacts verified against archived holdout predictions; `evidence/training-verification.json` | Host/access to MLflow UI if evaluator requires live inspection |
| 4. Replay API | Inspection routes, autonomous instructor replay, exact retry and receipts | FastAPI, SQLite pending decisions, snapshot archives, mock replay tests; 28 tests passed before Render changes | Live instructor API test; event/deadline edge checks; durable cloud deployment |
| 5. Drift/lifecycle | Measured drift, actual retraining, quality gate, promotion and fallback | Drift and synthetic passing/rejected adaptation tests exist | Blocked-resume, rollback and replay cutoff verification; live evidence |
| 6. Monitoring/Slack | Persistent full stack, Prometheus/Grafana, actual Slack alert | Five-service Compose, dashboard, rules, ignored private webhook file configured; `evidence/stage-6.md` | Full Compose boot, redacted Slack alert receipt, restart persistence |
| 7. Cloud/CI | Published image, accessible service for assessment, CI and restart evidence | Own GitHub repo `MasabTahir732/nvda-23i-0006` created and pushed; Render Free Docker backend definition and prediction demo prepared | Finished image build/test, Render deployment URL, live checks, CI/image publication and one-week evidence |
| 8. Submission | Exercise, final audit, `submission.json`, final SHA | Requirements mapped in README | Instructor exercise, challenge.md, full prompt/evidence audit and submission file |

## Render Free prediction demo

- Scope: one public Docker web service for `/health`, `/ready`, `/predict` (GET historical example and POST caller-supplied NVDA bars), and `/docs`. It loads the verified packaged model directly and does not require Prometheus, Grafana, MLflow server or instructor credentials.
- Added: `Dockerfile.render`, `render.yaml`, `requirements-serving.txt`, `src/render_api.py`, and focused API tests. The image build is in progress at this checkpoint; the local network has interrupted Python wheel downloads, which pip is resuming.
- Local API check: GET `/predict` returned `200`, `as_of=2018-02-07`, `model_version=nvda-7229fea7841b`, `probability_up=0.6306845580768223`, and `direction=UP`. This is a fixed **historical example**, never a current stock forecast.
- Hosting limits: Render Free sleeps after 15 minutes without inbound traffic, may take about one minute to wake, and loses local writes on restart. It cannot independently satisfy continuous instructor polling, durable receipts or the original full-stack monitoring rubric. The original Compose design remains for those requirements.
- Tests: `python -m unittest discover -s tests -q` passed 30 tests. `render.yaml` parses and declares exactly one Free service; the packaged DVC data hash and model path match the manifest.
- Next checks: complete image build; run the image via WSL Docker; test `/ready`, GET and POST `/predict`; deploy the `render.yaml` Blueprint on Render Free. Deployment has not happened yet.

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
