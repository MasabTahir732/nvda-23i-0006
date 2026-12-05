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

