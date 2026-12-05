"""Start with python -m src.api. Replay listening starts automatically."""

from contextlib import asynccontextmanager
import os
import threading

from fastapi import Body, FastAPI, HTTPException, Response
from fastapi.responses import RedirectResponse

from src.data import InvalidData, feature_rows, load_csv, validate_bars
from src.model import matrix, probability_up
from src.runtime import ROOT

from src.runtime import Agent, Registry, Settings, Store


def create_app(settings=None):
    @asynccontextmanager
    async def lifespan(app):
        configuration = settings or Settings.from_env()
        store = Store(configuration)
        registry = Registry(store)
        app.state.settings, app.state.store, app.state.registry = configuration, store, registry
        agent, thread = None, None
        if configuration.mode == "replay":
            agent = Agent(configuration,store,registry)
            thread = threading.Thread(target=agent.run,daemon=True)
            thread.start()
        else:
            store.set("state","OFFLINE")
        yield
        if agent:
            agent.stop.set()
            thread.join(timeout=6)
            agent.pool.shutdown(wait=True)
            agent.client.close()

    app = FastAPI(title="NVDA Market Intelligence",lifespan=lifespan)

    @app.get("/", include_in_schema=False)
    def index():
        return RedirectResponse(url="/docs")

    @app.get("/health")
    def health():
        return dict(status="ok",roll_no=app.state.settings.roll_no)

    @app.get("/ready")
    def ready():
        try:
            manifest,_ = app.state.registry.safe_load()
            return dict(ready=True,model_version=manifest["model_version"])
        except Exception:
            return Response('{"ready":false,"model_version":null}',status_code=503,media_type="application/json")

    @app.get("/prediction/latest")
    def latest():
        result = app.state.store.latest()
        if result is None:
            raise HTTPException(404,"No prediction attempted yet")
        return result

    def predict_snapshot(bars):
        try:
            bars = validate_bars(bars)
            if not 21 <= len(bars) <= 1500:
                raise InvalidData("send between 21 and 1500 chronological NVDA bars")
            row = feature_rows(bars)[-1]
        except (InvalidData, ValueError, OverflowError) as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        try:
            manifest, model = app.state.registry.safe_load()
        except Exception as error:
            raise HTTPException(status_code=503, detail="model unavailable") from error
        if manifest["trained_through"] > row["date"]:
            raise HTTPException(status_code=422, detail="snapshot predates the model training cutoff")
        probability = float(probability_up(model, matrix([row]))[0])
        return dict(as_of=row["date"], probability_up=probability,
                    direction="UP" if probability > 0.5 else "DOWN",
                    model_version=manifest["model_version"])

    @app.get("/predict")
    def historical_example():
        """Historical demo only; does not create an instructor submission."""
        return {**predict_snapshot(load_csv(ROOT / "data/nvda.csv")[-21:]),
                "example": "historical 2018 data; not a live market forecast"}

    @app.post("/predict")
    def predict_bars(payload: dict = Body(...)):
        """Inspect predictions with the active model, including promoted models."""
        if set(payload) != {"bars"}:
            raise HTTPException(status_code=422, detail="body must contain only bars")
        return predict_snapshot(payload["bars"])

    @app.get("/metrics")
    def metrics():
        return Response(app.state.store.metrics(),media_type="text/plain; version=0.0.4")

    @app.get("/agent/status")
    def status():
        store = app.state.store
        try:
            manifest,_ = app.state.registry.safe_load()
            version = manifest["model_version"]
        except Exception:
            version = None
        return dict(roll_no=app.state.settings.roll_no,last_event_id=store.get("last_event_id"),
                    state=store.get("state","STARTING"),last_action=store.get("last_action"),
                    model_version=version,drift_detected=store.get("drift_detected",False),
                    last_receipt_id=store.get("last_receipt_id"))

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app,host="0.0.0.0",port=int(os.getenv("PORT", "8000")))
