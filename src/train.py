"""Train, evaluate and log actual experiments. No replay API requests."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

import joblib
import mlflow
import numpy as np
import sklearn

from src.data import FEATURE_NAMES, feature_rows, load_csv
from src.model import candidates, evaluate, matrix, probability_up


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def train(dataset, name):
    root = Path(__file__).resolve().parent.parent
    dataset = Path(dataset)
    bars = load_csv(dataset)
    digest = hashlib.sha256(dataset.read_bytes()).hexdigest()
    versions = json.loads((root / "evidence/data-versions.json").read_text(encoding="utf-8"))
    version = next((version for version in versions if version["sha256"] == digest), None)
    if version is None:
        raise ValueError("dataset hash has no recorded DVC revision; version data before training")
    runtime = root / "evidence/runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    tracking_uri = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///" + (runtime / "mlflow.db").as_posix())
    mlflow.set_tracking_uri(tracking_uri)
    experiment = mlflow.get_experiment_by_name("nvda-development")
    if experiment is None:
        location = (runtime / "mlflow-artifacts").as_uri() if tracking_uri.startswith("sqlite:") else None
        mlflow.create_experiment("nvda-development", artifact_location=location)
    mlflow.set_experiment("nvda-development")
    try:
        git_sha = subprocess.check_output(["git", "-c", f"safe.directory={root.as_posix()}",
                                           "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):
        git_sha = os.getenv("SOURCE_COMMIT","UNAVAILABLE_IN_IMAGE")
    with mlflow.start_run(run_name=name) as run:
        model_version = "nvda-" + run.info.run_id[:12]
        output = root / "artifacts/models" / model_version
        output.mkdir(parents=True)
        mlflow.log_params({"dataset_sha256": digest, "dvc_md5": version["dvc_md5"],
                           "data_git_revision": version["git_revision"], "git_revision": git_sha,
                           "feature_names": ",".join(FEATURE_NAMES), "holdout_fraction": 0.2,
                           "cv_splits": 3, "gap": 1, "random_state": 42,
                           "sklearn_version": sklearn.__version__})
        model, report, predictions = evaluate(bars)
        for family, comparison in report["candidates"].items():
            with mlflow.start_run(run_name=family, nested=True) as candidate_run:
                mlflow.log_params({"family": family, "dataset_sha256": digest,
                                   "dvc_md5": version["dvc_md5"]})
                mlflow.log_params({key: str(value) for key, value
                                   in candidates()[family].get_params().items()})
                mlflow.log_metrics({"cv_brier": comparison["cv_brier"],
                                    "cv_baseline_brier": comparison["cv_baseline_brier"]})
                comparison["mlflow_run_id"] = candidate_run.info.run_id
                mlflow.log_dict(comparison, "folds.json")
        model_path = output / "model.joblib"
        joblib.dump(model, model_path)
        latest = matrix(feature_rows(bars)[-1:])
        expected = probability_up(model, latest)
        reloaded = probability_up(joblib.load(model_path), latest)
        np.testing.assert_allclose(expected, reloaded, rtol=0, atol=0)
        model_hash = hashlib.sha256(model_path.read_bytes()).hexdigest()
        manifest = {"model_version": model_version, "model_path": model_path.relative_to(root).as_posix(),
                    "model_sha256": model_hash, "trained_through": report["trained_through"],
                    "data_sha256": digest, "data_hash_kind": "source CSV file SHA-256, not replay snapshot hash",
                    "dvc_md5": version["dvc_md5"], "data_git_revision": version["git_revision"],
                    "git_revision": git_sha, "mlflow_run_id": run.info.run_id,
                    "model_family": report["selected_family"], "feature_names": list(FEATURE_NAMES),
                    "validation_metrics": report["holdout"],
                    "baseline_metrics": report["holdout_baseline"],
                    "sklearn_version": sklearn.__version__, "created_at": datetime.now(timezone.utc).isoformat(),
                    "lifecycle_state": "EVALUATED_CANDIDATE", "serving_verified": False,
                    "reload_probability_check": float(reloaded[0])}
        report["model_parameters"] = {key: str(value) for key, value in model.get_params().items()}
        write_json(output / "evaluation.json", report)
        write_json(output / "holdout-predictions.json", predictions)
        write_json(output / "manifest.json", manifest)
        mlflow.log_param("selected_family", report["selected_family"])
        mlflow.log_params({"model_version": model_version, "trained_through": report["trained_through"]})
        mlflow.log_metrics({"holdout_" + key: value for key, value in report["holdout"].items()
                            if value is not None})
        mlflow.log_metric("holdout_baseline_brier", report["holdout_baseline"]["brier"])
        mlflow.log_artifacts(str(output), artifact_path="model")
        write_json(root / "evidence/model-manifest.json", manifest)
    # Export metadata after the parent run has finished, including its final status.
    client = mlflow.MlflowClient()
    ids = [run.info.run_id] + [item["mlflow_run_id"] for item in report["candidates"].values()]
    exported = [client.get_run(run_id).to_dictionary() for run_id in ids]
    write_json(output / "mlflow-runs.json", exported)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default=os.environ.get("DATASET_PATH", "data/nvda.csv"))
    parser.add_argument("--run-name", default="historical-training")
    args = parser.parse_args()
    if os.environ.get("DATA_MODE", "offline") != "offline":
        parser.error("Stage 3 trainer supports offline data only; replay training is Stage 5 work")
    print(json.dumps(train(args.dataset, args.run_name), indent=2))


if __name__ == "__main__":
    main()
