# Implementation stages and progress

**Total: 8 stages. Stages 1-3 complete; Stage 4 core implemented and locally tested; Stage 5 drift detection complete.** Automated retraining/promotion/rejection are implemented and exercised on synthetic data. Stage 6 monitoring configuration is in place; Docker boot and actual Slack alert delivery await local runtime credentials/tools.

We complete and verify stages in order. At each milestone, update this tracker and report: stage number, completed work, verification results, remaining work and next stage. A stage is complete only when its exit evidence exists. Missing external inputs do not count as completed work; independent implementation can continue while waiting.

| Stage | Scope | Completion evidence | Status |
|---|---|---|---|
| 1 | Requirements, architecture, free hosting and planning records | README/PLAN/DECISIONS agree; current AI request logged; initial planning commit | Complete |
| 2 | Data validation, causal features/labels and DVC | Instructor CSV validated; two recoverable snapshots; leakage and quality checks pass | Complete; both DVC revisions restore with matching hashes |
| 3 | Model training, evaluation and MLflow | Real initial/subsequent runs, causal baseline comparison, reloadable model and manifest | Complete; both models reproduce archived holdout predictions |
| 4 | FastAPI and autonomous replay worker | All five endpoints; mock replay; exact retries, receipts and restart recovery | Core complete locally; live replay pending instructor configuration |
| 5 | Drift, retraining and model lifecycle | Automatic trigger, blocked-resume, passing promotion, rejection and fallback verified | Drift complete; promotion/rejection tested; remaining edge verification pending |
| 6 | Compose, monitoring and Slack | Persistent full stack; real metrics/dashboard; actual redacted Slack delivery | Five-service Compose, alerts and dashboard configured; YAML verified. Docker boot and Slack delivery pending |
| 7 | CI, registry and free cloud deployment | Passing Actions, published image, working deployment, restart test; seven-day availability evidence collected | Render Free prediction demo image/API prepared and local build started; full replay hosting/CI still pending |
| 8 | Exercise, final audit and submission | challenge.md, prompts/evidence, submission.json, accessible repository and frozen pushed SHA | Not started |

## Hosting decision: zero personal spending

Paid DigitalOcean hosting is removed from the plan. Preferred route: **Azure for Students**, if eligible, using student credit for a modest Ubuntu VM running the unchanged Compose stack. This is credit-funded hosting, not unlimited free infrastructure. Choose VM/disk/network resources only after checking their combined estimate fits remaining credit through the week and replay. Do not upgrade to a paid subscription as part of this plan.

Fallback: **Oracle Always Free Ampere A1**, if available in the account's home region, within the displayed free quotas. Current official allowance for Always Free tenancies is 2 OCPUs/12 GB total, not the often-quoted older 4/24. Capacity shortages and idle reclamation mean seven-day uptime cannot be guaranteed. ARM requires compatible images and an ARM build in CI.

Alternative: an eligible **Google Cloud free trial**, using its $300/90-day credit for a sufficiently sized VM, with no paid-account upgrade. The small ongoing free e2-micro allocation is not our target for the complete monitoring/training stack. Trial credit must still be valid at replay.

Render/Koyeb free web instances are unsuitable for this complete deployment: idle sleeping and unavailable persistent volumes undermine continuous polling and durable evidence. They can host a small demonstration API, but do not replace the required working stack.

Current student choice for a zero-cost public **prediction demo**: Render Free, using `Dockerfile.render` and `render.yaml`. It serves a packaged model and historical example without the replay worker or monitoring containers. This narrows the hosted scope at the student's request. It does not satisfy the original continuous replay, local evidence persistence, or Slack monitoring requirements. The full Compose stack remains the separate grading implementation until an eligible always-on host is available.

Sources checked 5 December 2026:

- https://azure.microsoft.com/en-us/free/students
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- https://docs.cloud.google.com/free/docs/free-cloud-features
- https://render.com/docs/free
- https://www.koyeb.com/docs/reference/instances

## Inputs and dependencies

- Stage 1: roll number `23i-0006` is configured locally. Select an available free account route and create the individual repository for final submission.
- Stage 2/3 data: supplied `../all_stocks_5yr.csv` contains 619,040 multi-stock rows. NVDA extraction produces 1,259 valid rows, 2013-02-08 through 2018-02-07. Original file is preserved. Confirm adjustment basis with instructor; do not re-adjust prices. DVC recovery is verified; model training is Stage 3 work.
- Stage 6: a private Slack webhook file is present under ignored `.secrets/`; actual delivery awaits Docker and an isolated test alert.
- Stage 7: user-accessible eligible cloud account; no password/token should be pasted into committed files.
- Stage 8: instructor's individualized exercise and submission instructions.
- Later replay: instructor URL, token, session and announced times. Development uses a local mock until then.

## Plan evolution

| Date | Change | Reason | Verification |
|---|---|---|---|
| 2026-12-05 | Initial architecture and assessment mapping | Follow student pack v2.0 | Specification reviewed; implementation checks pending |
| 2026-12-05 | Replace paid hosting with free/student-credit options; track eight stages | User requires no personal spending and sequential progress reports | Provider documentation checked; no account or deployment verified |

## Stage reports

- Stage 1: planning/configuration records complete; see `evidence/stage-1.md`. Earlier AI conversation export remains a final-audit task.
- Stage 2: supplied multi-stock CSV located in parent workspace; reproducible NVDA extraction and validation complete, 1,259 rows / 1,238 labeled feature rows. All 17 data tests pass. DVC versions `f11b9bf` and `2a8a3fc` restore in fresh clones with matching hashes and clean DVC state. See `evidence/stage-2.md`.

- Access requirement: create/use the individual submission repository, invite instructor as collaborator, and verify acceptance. Repository access must also cover or link to readable DVC data, model artifacts, CI/image and evidence. Slack is the separate operational alert destination (Stage 6).

- Stage 3: chronological model evaluation and MLflow implementation started; results pending actual execution.

## Latest verified checkpoint

- Stage 3: two genuine DVC-data training runs plus four candidate-comparison MLflow child runs. Both selected logistic regression. Full-data holdout: 55.24% accuracy, Brier 0.244228 versus baseline 0.249895, 248 samples. Initial-data holdout: Brier 0.245476 versus 0.245784, 196 samples. Reloaded artifacts reproduce predictions; see `evidence/training-verification.json`.
- Stage 4: implemented API, automatic replay startup, SQLite pending decisions/receipts, identical retries, raw snapshot archives, central evidence outbox, invalid-data abstention and required metrics. Tests cover offline endpoints, four-key configuration, restart after lost receipt, duplicate protection and invalid data.
- Stage 5: distribution KS checks and matured-outcome Brier checks are tested. Actual synthetic challenger training demonstrates promotion followed by rejection under the fixed gate. Blocked-resume and rollback code still need focused verification before claiming the whole stage complete.
- Deployment: Dockerfile and five-service API/MLflow/Prometheus/Grafana/Alertmanager Compose exist; YAML parses. The replay worker runs inside the one API instance. Docker is not installed in this terminal, so no image/Compose/cloud success or actual Slack delivery is claimed.
- User has created a Slack workspace and invited the instructor. An incoming webhook and shared channel access are still needed.
