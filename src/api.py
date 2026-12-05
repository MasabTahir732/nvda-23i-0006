"""Start with python -m src.api. Replay listening starts automatically."""

from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI, HTTPException, Response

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
    uvicorn.run(app,host="0.0.0.0",port=8000)
