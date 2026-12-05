"""The free Render image must return a real model prediction without replay services."""

import unittest

from fastapi.testclient import TestClient

from src.data import load_csv
from src.render_api import ROOT, app


class RenderApiTests(unittest.TestCase):
    def test_historical_and_posted_bars_use_same_model(self):
        bars = load_csv(ROOT / "data/nvda.csv")[-21:]
        with TestClient(app) as client:
            example = client.get("/predict")
            posted = client.post("/predict", json={"bars": bars})
            self.assertEqual(client.get("/ready").status_code, 200)
        self.assertEqual(example.status_code, 200)
        self.assertEqual(posted.status_code, 200)
        for field in ("as_of", "probability_up", "direction", "model_version"):
            self.assertEqual(example.json()[field], posted.json()[field])
        self.assertEqual(posted.json()["direction"], "UP" if posted.json()["probability_up"] > 0.5 else "DOWN")

    def test_short_or_invalid_snapshot_is_rejected(self):
        bars = load_csv(ROOT / "data/nvda.csv")[-21:]
        with TestClient(app) as client:
            self.assertEqual(client.post("/predict", json={"bars": bars[:-1]}).status_code, 422)
            bars[-1]["close"] = -1
            self.assertEqual(client.post("/predict", json={"bars": bars}).status_code, 422)


if __name__ == "__main__":
    unittest.main()
