# Engineering decisions

Status: proposed at planning stage, 5 December 2026. Validate on the instructor CSV before freezing. No performance or deployment result is claimed.

| Decision | Selected approach | Alternative and tradeoff |
|---|---|---|
| Hosting | Azure for Students credit-funded VM if eligible; Oracle Always Free fallback | Zero personal spending required. Google trial is another temporary option; free web services sleep and lack persistent volumes. See PLAN.md for verified limits. |
| API | FastAPI inspection endpoints; HTTPX instructor client | Flask also permitted; no external stock API during replay |
| Agent | Deterministic policy, durable tools/outboxes, background training | An LLM adds cost and nondeterminism without a required benefit |
| ML | Logistic regression and small histogram gradient boosting comparison | Large ensembles/deep learning consume time without demonstrated improvement |
| Validation | Causal chronological evaluation, Brier primary | Random splitting would leak future information |
| Data retrieval | DVC packaged recoverable cache, subject to distribution permission | Authenticated remote storage if packaging is prohibited |
| State | SQLite, atomic model manifest, immutable artifacts | PostgreSQL adds operations unnecessary for a single replay worker |
| Tracking | MLflow with persistent explicit SQLite backend and artifacts | Managed tracking is unnecessary for the assessment scale |
| Adaptation | Measured KS/performance triggers, durable blocked retries, common-window Brier gate | Fixed periodic retraining alone would not demonstrate required response to alerts |
| Configuration | Explicit mode wins; otherwise infer replay from complete connection tuple | Defaulting always offline would silently ignore a four-key instructor replay file |
| Scope | Required tools first; Kubernetes bonus last | Airflow, frontend and paid LLM services are unnecessary |

The exact proposed feature windows, sample requirements, drift thresholds and quality gates are in README.md section 5. They are development proposals, not runtime-tunable replay policy. Document measured sensitivity, alternatives rejected and final constants here before source freeze.

## Debugging and verification record

- Initial sandbox clone could not reach GitHub; the authorized network-enabled clone succeeded.
- Git ownership differs between the cloning identity and sandbox identity. Read-only history checks use a command-scoped `safe.directory` setting; no global Git configuration was changed.
- Initial repository has only README.md and env.example.txt. Dataset, experiments, application tests and deployment remain pending.

## Evidence to add during implementation

Record each failure, observed cause, fix, exact verification command/result, commit and artifact reference. Include promotion/rejection rationale, rollback evidence and AI suggestions that were corrected. Do not replace actual measurements with example values.


## Stage 2 implementation decisions

- Use the Python standard library for this small daily-bar validation/feature module. No new dependency is needed to test ingestion and causality. Scikit-learn/MLflow dependencies remain Stage 3 work.
- Reject the whole unsafe snapshot rather than dropping an invalid middle row and creating a false adjacent-session label. Raw snapshot archiving will be wired into the replay worker in Stage 4.
- Keep the supplied numeric representation for canonical replay hashing, separately from normalized validated bars; preserve stable order for duplicate dates when hashing evidence. Hashing does not imply a malformed snapshot is safe.
- Leave insufficient-history features empty; a later serving layer must handle this as insufficient data rather than invent observations. A zero-volume window uses ratio zero, which is finite and causal.
- Retain label target dates so Stage 3 can purge training transitions that overlap validation. The feature-level leakage checks do not replace training-fold leakage checks.
- No CSV is present; real DVC snapshots and model evaluation cannot be claimed. Docker is unavailable on PATH; later Compose verification requires Docker installation.

## Supplied CSV correction

The initial missing-data statement was too broad: `all_stocks_5yr.csv` exists in the workspace parent of the clone. It has all-stock data, so the assignment's NVDA-only six-column contract requires an explicit ticker filter. Source and extraction hashes are recorded in `evidence/data-source.json`. All 1,259 NVDA rows pass strict validation. Keep the source unchanged and do not infer an adjustment policy from the filename. GitHub collaborator access, DVC artifact accessibility and Slack alert delivery are distinct requirements.

## Stage 2 closure

Use the first 1,000 NVDA rows for the initial version and all 1,259 rows for the changed version, explicitly as a historical development update. DVC objects are small enough to package directly in Git, providing instructor access without a separate paid store. `.gitattributes` prevents Git newline conversion on content-addressed objects. The default relative remote is `artifacts/dvc-store`; workspace CSVs and cache remain ignored. Actual DVC version IDs and hashes are recorded in `evidence/data-versions.json`.

Windows DVC site-cache permissions and repository ownership caused initial failures. Re-running under the repository-owning account with a workspace-local site cache succeeded. Two independent fresh clones proved restoration; neither reused the original CSV/cache. No global Git configuration was changed.

## Stage 3 evaluation design

- Reserve the final 20% of labeled feature rows as a chronological holdout. Compare two fixed CPU model families on three expanding-window folds inside the first 80%. This replaces the earlier sketch of separate 60/20 development segments with explicit walk-forward evaluation; no random split.
- Purge fitting transitions whose label observation date touches the validation/holdout start. Fit StandardScaler only through its training pipeline; disable histogram boosting's automatic random early-stopping split. Fixed hyperparameters and random seeds are inspectable in source and logged.
- Select by mean development-fold Brier only. Evaluate the selected artifact on the untouched final holdout; do not refit it on holdout afterward. The serialized artifact is the evaluated fitted model, and its training cutoff includes label observations.
- The causal baseline uses up to 60 valid matured transitions from all visible input bars, including pre-feature-warm-up observations, clipped to [0.05, 0.95]. A test label can influence a later baseline prediction only after its target bar becomes visible.
- Keep initial/subsequent DVC training runs distinct. Log parameters, fold and holdout metrics, hashes, revisions and model/evaluation artifacts in genuine MLflow runs. Package model bytes and run exports for instructor review without access to the developer's SQLite database.
- Stage 3 produces evaluated candidates. Actual serving-model promotion/rejection/rollback and deadline-safe automatic retraining belong to Stages 4-5; do not label an artifact as deployed before the serving service exists.
- Offline training refuses replay mode until a currently-visible-data training path is implemented in Stage 5. This prevents accidentally training from the full CSV during replay.

- Dependency correction during Stage 3: full MLflow installation was cancelled while downloading large optional numerical/Arrow wheels. Use the official `mlflow-skinny` distribution for the same tracking API with SQLite support, and pin/reuse the numerical versions already installed on this machine. The local venv inherits system packages for this run; requirements explicitly declare those versions for clean environments. This does not replace MLflow with another tool. The complete server/UI deployment remains unverified until Docker is available.

## Current hosting and verification record

The user selected Render Free. The current Blueprint builds the full replay backend from `Dockerfile`; the earlier lightweight image remains available separately. Render Free sleeps after inactivity and does not preserve local writes on restart. An instructor can inspect a public service while awake, but continuous replay with durable receipts needs the persistent Compose runtime or an always-on host with durable storage. This remains a deployment constraint, not completed availability evidence. Source: https://render.com/docs/free and https://render.com/docs/disks (checked 5 December 2026).

The full image passed 35 tests. Regression testing found that rollback attempted to read the damaged serving pointer while preserving a fallback; the fix skips remembering the failed pointer during rollback and holds the registry lock through recovery. Separate-container tests recover an original accepted receipt after a simulated lost response without changing the stored payload or double-counting acceptance.

Alertmanager initially could not read the private webhook because the file was mode 600 under a mode 700 directory. A supplementary group and directory/file modes 750/640 allow the non-root process to read the read-only secret mount. A real Prometheus service-down alert subsequently produced one Slack notification with zero notification failures. Webhooks remain outside source and are also supplied through the encrypted GitHub repository secret.

## CI publication verification

The first GitHub run (`47499960995`, source `b703ddf`) built the full image and passed tests, then uploaded layers but received a registry denial at the final manifest. The job token was confirmed to have `packages: write`. The next verification builds and publishes only the tested `linux/amd64` image without extra BuildKit provenance, using Docker's single-platform push option. This is an experiment to isolate manifest-format handling; a permission cause is not ruled out until the rerun succeeds.
