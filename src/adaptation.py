"""Fixed, measurable drift policy and background challenger retraining."""

import hashlib
import json
import math
import os
from pathlib import Path
import uuid

import joblib
import numpy as np
from scipy.stats import ks_2samp

from src.data import FEATURE_NAMES, feature_rows, training_examples
from src.model import candidates, causal_baseline, matrix, metrics, probability_up
from src.runtime import ROOT, encode, utcnow


def quality_gate(candidate, incumbent, baseline):
    values = [candidate, baseline] + ([] if incumbent is None else [incumbent])
    return (all(math.isfinite(value) for value in values) and candidate <= baseline
            and (incumbent is None or candidate <= incumbent - 0.005))


def settle(agent, bars):
    by_date = {bar["date"]: bar for bar in bars}
    outcomes = {row["event_id"]: row for row in agent.store.get("outcomes", [])}
    with agent.store.connect() as connection:
        decisions = connection.execute("SELECT * FROM decisions WHERE session=? AND receipt IS NOT NULL",
                                       (agent.settings.session,)).fetchall()
    for row in decisions:
        payload = json.loads(row["payload"])
        if payload["status"] != "PREDICTED" or row["baseline"] is None:
            continue
        current, target = by_date.get(payload["as_of"]), by_date.get(payload["target_date"])
        if current and target:
            outcomes[row["event"]] = dict(event_id=row["event"], target_date=target["date"],
                                          label=int(target["close"] > current["close"]),
                                          probability=payload["probability_up"], baseline=row["baseline"])
    result = sorted(outcomes.values(), key=lambda row: (row["target_date"], row["event_id"]))
    agent.store.set("outcomes", result)
    return result


def drift_check(bars, outcomes=()):
    rows = feature_rows(bars)
    checks = []
    if len(rows) >= 150:
        volume = {bar["date"]: math.log1p(bar["volume"]) for bar in bars}
        for feature in ("return_1", "volatility_20", "log_volume"):
            values = [volume[row["date"]] if feature == "log_volume" else row["features"][feature] for row in rows[-150:]]
            statistic, p_value = ks_2samp(values[:120], values[120:])
            checks.append(dict(feature=feature, statistic=float(statistic), p_value=float(p_value)))
    data_drift = sum(row["statistic"] > .30 and row["p_value"] < .01 for row in checks) >= 2
    performance = None
    if len(outcomes) >= 30:
        recent = outcomes[-30:]
        performance = float(np.mean([(row["probability"]-row["label"])**2 -
                                      (row["baseline"]-row["label"])**2 for row in recent]))
    detected = data_drift or (performance is not None and performance > .05)
    return bool(detected), dict(checks=checks, statistic=max((row["statistic"] for row in checks), default=None),
                               threshold=.30, p_threshold=.01, window=30, reference_window=120,
                               required_features=2, performance_excess_brier=performance,
                               performance_threshold=.05, outcome_samples=len(outcomes),
                               enough_distribution_history=len(rows) >= 150)


def observe(agent, bars, event, digest):
    outcomes = settle(agent, bars)
    detected, details = drift_check(bars, outcomes)
    evidence = agent.store.trace("DRIFT_CHECK", "DETECTED" if detected else "CLEAR", event, **details)
    active = agent.store.get("drift_detected", False)
    last_trigger = agent.store.get("last_drift_trigger_date", "")
    new_window = sum(bar["date"] > last_trigger for bar in bars) >= 30
    agent.store.set("drift_detected", detected)
    if detected and (not active or new_window):
        trigger = evidence.get("evidence_id") or uuid.uuid4().hex
        agent.store.set("retrain_pending", dict(trigger=trigger, event=event))
        agent.store.set("last_drift_trigger_date", bars[-1]["date"])
        agent.store.trace("RETRAIN_REQUESTED", "QUEUED", event, trigger_evidence_id=trigger, data_sha256=digest)
    pending = agent.store.get("retrain_pending")
    if pending and (agent.training is None or agent.training.done()) and agent.store.get("last_train_snapshot") != digest:
        agent.store.set("last_train_snapshot", digest)
        agent.training = agent.pool.submit(retrain, agent, bars, digest, pending)
    transitions = [{"target_date": following["date"], "label": int(following["close"] > current["close"])}
                   for current, following in zip(bars, bars[1:])]
    baseline = float(causal_baseline(transitions, [bars[-1]["date"]])[0]) if transitions else None
    return detected, baseline


def retrain(agent, bars, digest, pending):
    event, trigger = pending["event"], pending["trigger"]
    try:
        rows = training_examples(bars[-750:])
        if len(rows) < 120:
            agent.store.trace("TRAIN", "BLOCKED", event, trigger_evidence_id=trigger,
                              labeled_rows=len(rows), minimum=120, data_sha256=digest)
            return
        gate = rows[-30:]
        fitting = [row for row in rows[:-30] if row["target_date"] < gate[0]["date"]]
        labels = [row["label"] for row in fitting]
        if len(set(labels)) < 2:
            agent.store.trace("TRAIN", "BLOCKED", event, reason="one fitting class", trigger_evidence_id=trigger)
            return
        try:
            incumbent_manifest, incumbent_model = agent.registry.safe_load()
        except (OSError, ValueError, EOFError):
            incumbent_manifest, incumbent_model = None, None
        if incumbent_manifest and incumbent_manifest["trained_through"] >= gate[0]["date"]:
            agent.store.trace("TRAIN", "BLOCKED", event, reason="need unseen incumbent gate labels", trigger_evidence_id=trigger)
            return
        import mlflow
        uri = os.getenv("MLFLOW_TRACKING_URI", "sqlite:///" + (agent.store.path / "mlflow.db").resolve().as_posix())
        mlflow.set_tracking_uri(uri)
        if mlflow.get_experiment_by_name("nvda-adaptation") is None:
            location = (agent.store.path.resolve()/"mlflow-artifacts").as_uri() if uri.startswith("sqlite:") else None
            mlflow.create_experiment("nvda-adaptation", artifact_location=location)
        mlflow.set_experiment("nvda-adaptation")
        with mlflow.start_run(run_name="drift-"+trigger[:8]) as run:
            family = incumbent_manifest["model_family"] if incumbent_manifest else "logistic"
            model = candidates()[family].fit(matrix(fitting), labels)
            candidate_p = probability_up(model, matrix(gate))
            truth = [row["label"] for row in gate]
            candidate_brier = metrics(truth, candidate_p)["brier"]
            incumbent_brier = metrics(truth, probability_up(incumbent_model, matrix(gate)))["brier"] if incumbent_model else None
            transitions = [{"target_date": b["date"], "label": int(b["close"] > a["close"])} for a,b in zip(bars,bars[1:])]
            baseline_brier = metrics(truth, causal_baseline(transitions,[row["date"] for row in gate]))["brier"]
            passed = quality_gate(candidate_brier, incumbent_brier, baseline_brier)
            version = "nvda-"+run.info.run_id[:12]
            directory = agent.store.path.resolve()/"models"/version
            directory.mkdir(parents=True)
            path = directory/"model.joblib"
            joblib.dump(model,path)
            np.testing.assert_allclose(probability_up(joblib.load(path), matrix(gate)), candidate_p, rtol=0,atol=0)
            manifest = dict(model_version=version,model_path=str(path),model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                            trained_through=max(row["target_date"] for row in fitting),data_sha256=digest,
                            mlflow_run_id=run.info.run_id,model_family=family,feature_names=list(FEATURE_NAMES),
                            validation_metrics=metrics(truth,candidate_p),created_at=utcnow(),serving_verified=False)
            (directory/"manifest.json").write_text(encode(manifest),encoding="utf-8")
            (directory/"training-bars.json").write_text(encode(bars),encoding="utf-8")
            mlflow.log_params(dict(trigger_evidence_id=trigger,data_sha256=digest,label_cutoff=manifest["trained_through"],family=family))
            mlflow.log_metrics(dict(candidate_brier=candidate_brier,baseline_brier=baseline_brier,gate_pass=float(passed)))
            if incumbent_brier is not None:
                mlflow.log_metric("incumbent_brier",incumbent_brier)
            mlflow.log_artifacts(str(directory))
            agent.store.trace("TRAIN","COMPLETED",event,version,trigger_evidence_id=trigger,data_sha256=digest,label_cutoff=manifest["trained_through"])
            agent.store.trace("QUALITY_CHECK","PASS" if passed else "FAIL",event,version,
                              candidate_brier=candidate_brier,incumbent_brier=incumbent_brier,baseline_brier=baseline_brier,
                              minimum_improvement=.005,gate_rows=30,trigger_evidence_id=trigger)
            if passed:
                agent.registry.promote(manifest)
                serving, loaded = agent.registry.load()
                np.testing.assert_allclose(probability_up(loaded,matrix(gate)),candidate_p,rtol=0,atol=0)
                agent.store.trace("PROMOTE","SERVING",event,version,old_model_version=incumbent_manifest["model_version"] if incumbent_manifest else None,
                                  old_model_sha256=incumbent_manifest["model_sha256"] if incumbent_manifest else None,
                                  new_model_sha256=serving["model_sha256"],serving_verified=True)
            else:
                agent.store.trace("REJECT","QUALITY_GATE",event,version,incumbent_retained=True)
            agent.store.increment('nvda_model_retrains_total{outcome="'+("promoted" if passed else "rejected")+'"}')
            if (agent.store.get("retrain_pending") or {}).get("trigger") == trigger:
                agent.store.set("retrain_pending",None)
    except Exception as error:
        agent.store.increment('nvda_model_retrains_total{outcome="failed"}')
        agent.store.trace("ERROR","TRAIN_FAILED",event,reason=type(error).__name__,trigger_evidence_id=trigger)
