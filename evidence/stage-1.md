# Stage 1: planning evidence

Date: 2026-12-05. Requirements: initial plan in Git history, justified architecture and risks, documented configuration, AI interaction evidence.

Completed: instructor specification reviewed; eight-stage plan created; choices and proposed causal evaluation/adaptation policy recorded; free-hosting constraint incorporated; private runtime configuration excluded from Git; required environment template added. Hosting choice remains conditional on account eligibility and is verified at Stage 7, not claimed as deployed now.

Checks: original instructor specification retained; `.env.example` includes every mandatory connection/runtime key; no real credentials added. Git diff whitespace check is recorded before the planning commit. No code tests are claimed for this documentation stage.

Environment observations: Python 3.14.0 is available; Docker is not on PATH; DVC and pytest are not installed in this Python environment. No instructor CSV exists in the cloned repository. These observations limit later-stage verification, not Stage 1 planning completion.

Git history: this record belongs in the initial planning commit. Obtain its real SHA using `git log --oneline`; it cannot contain its own SHA. The README ledger is updated in a subsequent commit.

AI logging: `prompts.jsonl` starts with the current implementation request and the actual assistant response. Earlier planning discussion has not been exported as a full transcript; recover that history before final submission. No invented prompts or hidden reasoning are included.
