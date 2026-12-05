import copy
import tempfile
import unittest
from pathlib import Path

import joblib
import numpy as np

from src.data import feature_rows, training_examples
from src.model import (causal_baseline, evaluate, matrix, metrics,
                       past_only_indices, probability_up)
from test_data import synthetic_bars


class ModelTests(unittest.TestCase):
    def test_boundary_label_is_purged(self):
        examples = training_examples(synthetic_bars())
        boundary = examples[10]["date"]
        indices = past_only_indices(examples, range(10), boundary)
        self.assertNotIn(9, indices)
        self.assertTrue(all(examples[i]["target_date"] < boundary for i in indices))

    def test_baseline_uses_only_matured_labels_and_last_60(self):
        examples = training_examples(synthetic_bars(150))
        as_of = examples[90]["date"]
        expected = np.clip(np.mean([row["label"] for row in examples
                                    if row["target_date"] <= as_of][-60:]), 0.05, 0.95)
        self.assertEqual(causal_baseline(examples, [as_of])[0], expected)
        changed = copy.deepcopy(examples)
        for row in changed:
            if row["target_date"] > as_of:
                row["label"] = 1 - row["label"]
        np.testing.assert_array_equal(causal_baseline(examples, [as_of]),
                                      causal_baseline(changed, [as_of]))

    def test_metrics_direction_ties_and_single_class(self):
        self.assertEqual(metrics([0, 1], [0.5, 0.6])["accuracy"], 1)
        self.assertIsNone(metrics([1, 1], [0.6, 0.6])["balanced_accuracy"])
        with self.assertRaises(ValueError):
            metrics([1], [float("nan")])

    def test_holdout_changes_cannot_change_selection_or_fit_and_model_reloads(self):
        bars = synthetic_bars(180)
        model, report, predictions = evaluate(bars)
        changed = copy.deepcopy(bars)
        for bar in changed[-10:]:
            for name in ("open", "high", "low", "close"):
                bar[name] *= 5
        other_model, other_report, _ = evaluate(changed)
        self.assertEqual(report["selected_family"], other_report["selected_family"])
        self.assertEqual(report["candidates"], other_report["candidates"])
        self.assertLess(report["trained_through"], report["test_start"])
        for candidate in report["candidates"].values():
            for fold in candidate["folds"]:
                self.assertLess(fold["trained_through"], fold["validation_start"])
        features = matrix(feature_rows(bars)[-1:])
        np.testing.assert_array_equal(probability_up(model, features), probability_up(other_model, features))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "model.joblib"
            joblib.dump(model, path)
            np.testing.assert_array_equal(probability_up(model, features),
                                          probability_up(joblib.load(path), features))
        self.assertEqual(len(predictions), report["holdout"]["samples"])

    def test_small_training_data_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(synthetic_bars(30))


if __name__ == "__main__":
    unittest.main()
