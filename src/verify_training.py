"""Verify packaged models against their actual DVC data and exported results."""

import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import sklearn

from src.data import load_csv, training_examples
from src.model import matrix, metrics, probability_up


def main():
    root = Path(__file__).resolve().parent.parent
    runs = json.loads((root / "evidence/training-runs.json").read_text(encoding="utf-8"))
    checked = []
    for run in runs:
        manifest = json.loads((root / run["manifest_path"]).read_text(encoding="utf-8"))
        if manifest["sklearn_version"] != sklearn.__version__:
            raise ValueError("install requirements-model.txt before verifying serialized models")
        model_path = root / manifest["model_path"]
        digest = hashlib.sha256(model_path.read_bytes()).hexdigest()
        if digest != manifest["model_sha256"]:
            raise ValueError("model hash mismatch")
        md5 = manifest["dvc_md5"]
        data = root / "artifacts/dvc-store/files/md5" / md5[:2] / md5[2:]
        if hashlib.sha256(data.read_bytes()).hexdigest() != manifest["data_sha256"]:
            raise ValueError("data hash mismatch")
        examples = training_examples(load_csv(data))
        output = model_path.parent
        report = json.loads((output / "evaluation.json").read_text(encoding="utf-8"))
        recorded = json.loads((output / "holdout-predictions.json").read_text(encoding="utf-8"))
        holdout = [row for row in examples if row["date"] >= report["test_start"]]
        if manifest["trained_through"] >= report["test_start"]:
            raise ValueError("training cutoff crosses holdout boundary")
        if [(row["date"], row["target_date"], row["label"]) for row in holdout] != [
                (row["as_of"], row["target_date"], row["label"]) for row in recorded]:
            raise ValueError("holdout labels/dates do not match archived source")
        probabilities = probability_up(joblib.load(model_path), matrix(holdout))
        np.testing.assert_allclose(probabilities, [row["probability_up"] for row in recorded],
                                   rtol=0, atol=1e-12)
        recomputed = metrics([row["label"] for row in holdout], probabilities)
        for key, value in recomputed.items():
            if value is None:
                if manifest["validation_metrics"][key] is not None:
                    raise ValueError("undefined metric mismatch")
            else:
                np.testing.assert_allclose(value, manifest["validation_metrics"][key], rtol=0, atol=1e-12)
        exported = json.loads((output / "mlflow-runs.json").read_text(encoding="utf-8"))
        if any(item["info"]["status"] != "FINISHED" for item in exported):
            raise ValueError("export contains unfinished run")
        if exported[0]["info"]["run_id"] != manifest["mlflow_run_id"]:
            raise ValueError("MLflow run identity mismatch")
        checked.append({"model_version": manifest["model_version"], "model_sha256": digest,
                        "mlflow_run_id": manifest["mlflow_run_id"], "holdout": recomputed,
                        "prediction_reproduction": "PASS", "data_and_model_hashes": "PASS"})
    result = {"result": "PASS", "models": checked}
    (root / "evidence/training-verification.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
