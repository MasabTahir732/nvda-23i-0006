# Implementation stages and progress

**Total: 8 stages. Current: Stage 3 (training and MLflow), in progress.** Stages 1 and 2 are complete. DVC versions and fresh-clone recovery are verified; no deployment exists yet.

We complete and verify stages in order. At each milestone, update this tracker and report: stage number, completed work, verification results, remaining work and next stage. A stage is complete only when its exit evidence exists. Missing external inputs do not count as completed work; independent implementation can continue while waiting.

| Stage | Scope | Completion evidence | Status |
|---|---|---|---|
| 1 | Requirements, architecture, free hosting and planning records | README/PLAN/DECISIONS agree; current AI request logged; initial planning commit | Complete |
| 2 | Data validation, causal features/labels and DVC | Instructor CSV validated; two recoverable snapshots; leakage and quality checks pass | Complete; both DVC revisions restore with matching hashes |
| 3 | Model training, evaluation and MLflow | Real initial/subsequent runs, causal baseline comparison, reloadable model and manifest | In progress |
| 4 | FastAPI and autonomous replay worker | All five endpoints; mock replay; exact retries, receipts and restart recovery | Not started |
| 5 | Drift, retraining and model lifecycle | Automatic trigger, blocked-resume, passing promotion, rejection and fallback verified | Not started |
| 6 | Compose, monitoring and Slack | Persistent full stack; real metrics/dashboard; actual redacted Slack delivery | Not started |
| 7 | CI, registry and free cloud deployment | Passing Actions, published image, working VM, restart test; seven-day availability evidence collected | Not started |
| 8 | Exercise, final audit and submission | challenge.md, prompts/evidence, submission.json, accessible repository and frozen pushed SHA | Not started |

## Hosting decision: zero personal spending

Paid DigitalOcean hosting is removed from the plan. Preferred route: **Azure for Students**, if eligible, using student credit for a modest Ubuntu VM running the unchanged Compose stack. This is credit-funded hosting, not unlimited free infrastructure. Choose VM/disk/network resources only after checking their combined estimate fits remaining credit through the week and replay. Do not upgrade to a paid subscription as part of this plan.

Fallback: **Oracle Always Free Ampere A1**, if available in the account's home region, within the displayed free quotas. Current official allowance for Always Free tenancies is 2 OCPUs/12 GB total, not the often-quoted older 4/24. Capacity shortages and idle reclamation mean seven-day uptime cannot be guaranteed. ARM requires compatible images and an ARM build in CI.

Alternative: an eligible **Google Cloud free trial**, using its $300/90-day credit for a sufficiently sized VM, with no paid-account upgrade. The small ongoing free e2-micro allocation is not our target for the complete monitoring/training stack. Trial credit must still be valid at replay.

Render/Koyeb free web instances are unsuitable for this complete deployment: idle sleeping and unavailable persistent volumes undermine continuous polling and durable evidence. They can host a small demonstration API, but do not replace the required working stack.

Sources checked 5 December 2026:

- https://azure.microsoft.com/en-us/free/students
- https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- https://docs.cloud.google.com/free/docs/free-cloud-features
- https://render.com/docs/free
- https://www.koyeb.com/docs/reference/instances

## Inputs and dependencies

- Stage 1: select an available free account route; actual roll number and eventual individual repository are needed for final identity configuration.
- Stage 2/3 data: supplied `../all_stocks_5yr.csv` contains 619,040 multi-stock rows. NVDA extraction produces 1,259 valid rows, 2013-02-08 through 2018-02-07. Original file is preserved. Confirm adjustment basis with instructor; do not re-adjust prices. DVC recovery is verified; model training is Stage 3 work.
- Stage 6: approved Slack webhook supplied privately.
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
