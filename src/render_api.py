"""Read-only prediction demo for Render Free; no replay worker or local state."""

import hashlib
import json
from pathlib import Path

import joblib
from fastapi import Body, FastAPI, HTTPException

from src.data import InvalidData, feature_rows, load_csv, validate_bars
from src.model import matrix, probability_up

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = json.loads((ROOT / "evidence/model-manifest.json").read_text(encoding="utf-8"))
MODEL_PATH = ROOT / MANIFEST["model_path"]
if hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest() != MANIFEST["model_sha256"]:
    raise RuntimeError("packaged model checksum mismatch")
MODEL = joblib.load(MODEL_PATH)

app = FastAPI(title="NVDA Prediction Demo", description="Predict the next trading session from validated NVDA OHLCV bars.")


def predict(bars):
    try:
        bars = validate_bars(bars)
        if not 21 <= len(bars) <= 1500:
            raise InvalidData("send between 21 and 1500 chronological NVDA bars")
        row = feature_rows(bars)[-1]
        probability = float(probability_up(MODEL, matrix([row]))[0])
    except (InvalidData, ValueError, OverflowError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"as_of": row["date"], "probability_up": probability,
            "direction": "UP" if probability > 0.5 else "DOWN",
            "model_version": MANIFEST["model_version"]}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"ready": True, "model_version": MANIFEST["model_version"]}


@app.get("/predict")
def historical_example():
    """One fixed historical example so the public URL demonstrates a prediction."""
    bars = load_csv(ROOT / "data/nvda.csv")
    return {**predict(bars[-21:]), "example": "historical 2018 data; not a live market forecast"}


@app.post("/predict")
def predict_bars(payload: dict = Body(...)):
    if set(payload) != {"bars"}:
        raise HTTPException(status_code=422, detail="body must contain only bars")
    return predict(payload["bars"])
