"""Chronological evaluation and reloadable CPU probability models."""

import numpy as np
from sklearn.base import clone
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, brier_score_loss
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.data import FEATURE_NAMES, training_examples


def candidates():
    return {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000,
                                                                        random_state=42)),
        "hist_gradient_boosting": HistGradientBoostingClassifier(
            max_iter=100, max_leaf_nodes=7, l2_regularization=1.0,
            early_stopping=False, random_state=42),
    }


def matrix(examples):
    return np.array([[row["features"][key] for key in FEATURE_NAMES] for row in examples])


def past_only_indices(examples, indices, validation_date):
    """Purge labels whose observation date touches or crosses the next fold."""
    return np.array([index for index in indices
                     if examples[index]["target_date"] < validation_date], dtype=int)


def causal_baseline(examples, dates):
    probabilities = []
    for as_of in dates:
        labels = [row["label"] for row in examples if row["target_date"] <= as_of][-60:]
        if not labels:
            raise ValueError("baseline needs matured labels")
        probabilities.append(float(np.clip(np.mean(labels), 0.05, 0.95)))
    return np.array(probabilities)


def probability_up(model, features):
    probabilities = model.predict_proba(features)[:, list(model.classes_).index(1)]
    if not np.all(np.isfinite(probabilities)) or np.any((probabilities < 0) | (probabilities > 1)):
        raise ValueError("model returned invalid probabilities")
    return probabilities


def metrics(labels, probabilities):
    probabilities = np.asarray(probabilities)
    if not len(labels) or len(labels) != len(probabilities):
        raise ValueError("metrics require matched nonempty labels/probabilities")
    if not np.all(np.isfinite(probabilities)) or np.any((probabilities < 0) | (probabilities > 1)):
        raise ValueError("invalid probability")
    directions = (probabilities > 0.5).astype(int)
    return {"brier": float(brier_score_loss(labels, probabilities)),
            "accuracy": float(accuracy_score(labels, directions)),
            "balanced_accuracy": (float(balanced_accuracy_score(labels, directions))
                                  if len(set(labels)) == 2 else None),
            "coverage": 1.0, "samples": len(labels)}


def evaluate(bars):
    examples = training_examples(bars)
    if len(examples) < 120:
        raise ValueError("need at least 120 labeled feature rows for training/evaluation")
    features, labels = matrix(examples), np.array([row["label"] for row in examples])
    baseline_labels = [{"target_date": following["date"],
                        "label": int(following["close"] > current["close"])}
                       for current, following in zip(bars, bars[1:])]
    boundary = int(len(examples) * 0.8)
    test_indices = np.arange(boundary, len(examples))
    fit_indices = past_only_indices(examples, range(boundary), examples[boundary]["date"])
    folds = list(TimeSeriesSplit(n_splits=3, gap=1).split(features[:boundary]))
    reports = {}
    for name, template in candidates().items():
        scores = []
        for training, validation in folds:
            training = past_only_indices(examples, training, examples[validation[0]]["date"])
            if len(set(labels[training])) != 2:
                raise ValueError("training fold must contain both classes")
            model = clone(template).fit(features[training], labels[training])
            probabilities = probability_up(model, features[validation])
            baseline = causal_baseline(baseline_labels, [examples[i]["date"] for i in validation])
            scores.append({"train_samples": len(training),
                           "trained_through": max(examples[i]["target_date"] for i in training),
                           "validation_start": examples[validation[0]]["date"],
                           "validation_end": examples[validation[-1]]["date"],
                           "model": metrics(labels[validation], probabilities),
                           "baseline": metrics(labels[validation], baseline)})
        reports[name] = {"folds": scores,
                         "cv_brier": float(np.mean([fold["model"]["brier"] for fold in scores])),
                         "cv_baseline_brier": float(np.mean([fold["baseline"]["brier"] for fold in scores]))}
    selected = min(reports, key=lambda name: reports[name]["cv_brier"])
    if len(set(labels[fit_indices])) != 2:
        raise ValueError("final fitting split must contain both classes")
    model = clone(candidates()[selected]).fit(features[fit_indices], labels[fit_indices])
    probabilities = probability_up(model, features[test_indices])
    baseline = causal_baseline(baseline_labels, [examples[i]["date"] for i in test_indices])
    report = {"selection_metric": "mean chronological development-fold Brier (lower is better)",
              "selected_family": selected, "candidates": reports,
              "trained_through": max(examples[i]["target_date"] for i in fit_indices),
              "fit_samples": len(fit_indices), "test_start": examples[boundary]["date"],
              "test_end": examples[-1]["date"], "holdout": metrics(labels[test_indices], probabilities),
              "holdout_baseline": metrics(labels[test_indices], baseline),
              "refitted_on_holdout": False,
              "limitation": "Historical evaluation is not private replay performance; no profitability guarantee."}
    predictions = [{"as_of": examples[i]["date"], "target_date": examples[i]["target_date"],
                    "label": int(labels[i]), "probability_up": float(probability),
                    "baseline_probability_up": float(base)}
                   for i, probability, base in zip(test_indices, probabilities, baseline)]
    return model, report, predictions
