# Stage 6 monitoring checkpoint

Status: configured; live verification pending.

Required: persistent Compose stack, Prometheus metrics, Grafana panels, alert rule routing through Alertmanager, and evidence of an actual Slack notification.

Implemented: five persistent services (`api`, `mlflow`, `prometheus`, `alertmanager`, `grafana`). The API process contains the single replay worker. Prometheus scrapes `/metrics` every 15 seconds. Rules cover unavailable API, data validation failures, drift, and submission failures. Grafana provisions six panels. Alertmanager reads the Slack webhook from ignored `.secrets/slack_webhook_url`, outside the instructor's replaceable `.env`.

Verified locally: six YAML files parse; dashboard JSON parses and contains six panels; Docker Hub reports all three monitoring image tags; the existing 28 application tests pass. No Docker command or actual Slack delivery ran here: Docker is unavailable in this terminal and no private webhook file is present. Do not mark Stage 6 complete until `docker compose up --build -d`, target/rule checks, Slack receipt and restart persistence pass. Follow the README's isolated alert test after adding the private webhook.
