"""Small persistent replay worker shared by the inspection API."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import os
import pickle
from pathlib import Path
import sqlite3
import threading
import time
import uuid

import httpx
import joblib

from src.data import InvalidData, canonical_snapshot, feature_rows, validate_bars
from src.model import matrix, probability_up

ROOT = Path(__file__).resolve().parent.parent


def utcnow():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def encode(value):
    return json.dumps(value, allow_nan=False, separators=(",", ":"), ensure_ascii=False)


def deadline(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


@dataclass
class Settings:
    roll_no: str
    mode: str
    url: str = ""
    token: str = field(default="", repr=False)
    session: str = ""
    poll_seconds: float = 5
    bars_limit: int = 750
    evidence: Path = ROOT / "evidence/runtime"

    @classmethod
    def from_env(cls):
        url, token, session = (os.getenv(key, "") for key in
                               ("MARKET_API_URL", "MARKET_API_TOKEN", "SESSION_ID"))
        mode = os.getenv("DATA_MODE") or ("replay" if all((url, token, session)) else "offline")
        settings = cls(os.getenv("ROLL_NO", "UNCONFIGURED"), mode, url.rstrip("/"), token, session,
                       float(os.getenv("POLL_SECONDS", "5")), int(os.getenv("BARS_LIMIT", "750")),
                       Path(os.getenv("EVIDENCE_PATH", str(ROOT / "evidence/runtime"))))
        if mode not in ("offline", "replay") or settings.poll_seconds <= 0 or not 1 <= settings.bars_limit <= 1500:
            raise ValueError("invalid mode, poll interval or bars limit")
        if mode == "replay" and (not all((url, token, session)) or settings.roll_no == "UNCONFIGURED"):
            raise ValueError("replay requires ROLL_NO, MARKET_API_URL, MARKET_API_TOKEN and SESSION_ID")
        if mode == "offline" and any((url, token, session)) and not os.getenv("DATA_MODE"):
            raise ValueError("partial replay credentials; supply all connection keys or explicit offline mode")
        return settings


class Store:
    def __init__(self, settings):
        self.settings = settings
        self.path = settings.evidence
        self.path.mkdir(parents=True, exist_ok=True)
        self.db = self.path / "state.sqlite"
        self.log_lock = threading.Lock()
        with self.connect() as connection:
            connection.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS decisions (
                  id INTEGER PRIMARY KEY, session TEXT, event TEXT, payload TEXT, receipt TEXT,
                  attempts INTEGER DEFAULT 0, terminal INTEGER DEFAULT 0, retry_at REAL DEFAULT 0,
                  baseline REAL, UNIQUE(session,event));
                CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT);
                CREATE TABLE IF NOT EXISTS metrics (key TEXT PRIMARY KEY, value REAL);
                CREATE TABLE IF NOT EXISTS outbox (id TEXT PRIMARY KEY, payload TEXT, receipt TEXT,
                  terminal INTEGER DEFAULT 0, retry_at REAL DEFAULT 0);
            """)

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.db, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def get(self, key, default=None):
        key = self.settings.session + ":" + key
        with self.connect() as connection:
            row = connection.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        key = self.settings.session + ":" + key
        with self.connect() as connection:
            connection.execute("INSERT OR REPLACE INTO state VALUES (?,?)", (key, encode(value)))

    def increment(self, key, amount=1, connection=None):
        sql = "INSERT INTO metrics VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=value+excluded.value"
        if connection is not None:
            connection.execute(sql, (key, amount))
        else:
            with self.connect() as connection:
                connection.execute(sql, (key, amount))

    def append(self, filename, record):
        with self.log_lock, (self.path / filename).open("a", encoding="utf-8") as stream:
            stream.write(encode(record) + "\n")
            stream.flush()

    def trace(self, action, outcome, event=None, model=None, **details):
        record = dict(timestamp_utc=utcnow(), roll_no=self.settings.roll_no,
                      session_id=self.settings.session or None, event_id=event,
                      action=action, outcome=outcome, model_version=model, details=details)
        self.append("agent_events.jsonl", record)
        self.set("last_action", action)
        if self.settings.mode == "replay":
            payload = {"schema_version": "1.0", **record, "evidence_id": uuid.uuid4().hex}
            with self.connect() as connection:
                connection.execute("INSERT INTO outbox(id,payload) VALUES (?,?)",
                                   (payload["evidence_id"], encode(payload)))
            return payload
        return record

    def decision(self, session, event):
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM decisions WHERE session=? AND event=?", (session, event)).fetchone()
        return dict(row) if row else None

    def pending(self, payload, baseline=None):
        with self.connect() as connection:
            connection.execute("INSERT OR IGNORE INTO decisions(session,event,payload,baseline) VALUES (?,?,?,?)",
                               (payload["session_id"], payload["event_id"], encode(payload), baseline))
        return self.decision(payload["session_id"], payload["event_id"])

    def latest(self):
        with self.connect() as connection:
            row = connection.execute("SELECT payload FROM decisions ORDER BY id DESC LIMIT 1").fetchone()
        return json.loads(row[0]) if row else None

    def accepted(self, row, receipt):
        if receipt.get("status") != "ACCEPTED" or not receipt.get("receipt_id") or not receipt.get("accepted_at"):
            raise ValueError("acceptance response lacks receipt")
        with self.connect() as connection:
            updated = connection.execute("UPDATE decisions SET receipt=? WHERE id=? AND receipt IS NULL",
                                         (encode(receipt), row["id"])).rowcount
            if updated:
                status = json.loads(row["payload"])["status"]
                self.increment(f'nvda_predictions_total{{status="{status}"}}', connection=connection)
        self.set("last_receipt_id", receipt["receipt_id"])

    def metrics(self):
        with self.connect() as connection:
            values = dict(connection.execute("SELECT key,value FROM metrics").fetchall())
        names = ['nvda_predictions_total{status="PREDICTED"}', 'nvda_predictions_total{status="ABSTAINED"}',
                 "nvda_data_validation_failures_total", "nvda_submission_failures_total"]
        names += [f'nvda_model_retrains_total{{outcome="{outcome}"}}' for outcome in ("promoted", "rejected", "failed")]
        lines = [f"{name} {values.get(name, 0)}" for name in names]
        lines += [f"nvda_drift_detected {int(bool(self.get('drift_detected', False)))}"]
        lines += ["# TYPE nvda_prediction_latency_seconds histogram"]
        for bucket in ("0.1", "0.5", "1", "5", "10", "30", "60", "+Inf"):
            key = f'nvda_prediction_latency_seconds_bucket{{le="{bucket}"}}'
            lines.append(f"{key} {values.get(key, 0)}")
        for suffix in ("sum", "count"):
            key = "nvda_prediction_latency_seconds_" + suffix
            lines.append(f"{key} {values.get(key, 0)}")
        return "\n".join(lines) + "\n"

    def latency(self, elapsed):
        for bucket in ("0.1", "0.5", "1", "5", "10", "30", "60", "+Inf"):
            if bucket == "+Inf" or elapsed <= float(bucket):
                self.increment(f'nvda_prediction_latency_seconds_bucket{{le="{bucket}"}}')
        self.increment("nvda_prediction_latency_seconds_sum", elapsed)
        self.increment("nvda_prediction_latency_seconds_count")


class Registry:
    def __init__(self, store):
        self.store = store
        self.pointer = store.path / "serving-model.json"
        self.lock = threading.RLock()
        if not self.pointer.exists() and (ROOT / "evidence/model-manifest.json").exists():
            manifest = json.loads((ROOT / "evidence/model-manifest.json").read_text(encoding="utf-8"))
            self.promote(manifest)
            self.store.trace("PROMOTE","BOOTSTRAP",model=manifest["model_version"],
                             new_model_sha256=manifest["model_sha256"],reason="load packaged evaluated model")

    def load(self):
        with self.lock:
            manifest = json.loads(self.pointer.read_text(encoding="utf-8"))
            path = ROOT / manifest["model_path"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["model_sha256"]:
                raise ValueError("serving model checksum mismatch")
            return manifest, joblib.load(path)

    def promote(self, manifest, *, remember_previous=True):
        with self.lock:
            path = ROOT / manifest["model_path"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["model_sha256"]:
                raise ValueError("candidate checksum mismatch")
            joblib.load(path)
            if remember_previous and self.pointer.exists():
                self.store.set("previous_model", json.loads(self.pointer.read_text(encoding="utf-8")))
            temporary = self.pointer.with_suffix(".tmp")
            temporary.write_text(encode(manifest), encoding="utf-8")
            temporary.replace(self.pointer)

    def safe_load(self):
        # Keep validation and rollback under the same lock as model promotion.
        with self.lock:
            try:
                return self.load()
            except (OSError, ValueError, EOFError, KeyError, TypeError, pickle.UnpicklingError):
                previous = self.store.get("previous_model")
                if previous:
                    # The failed pointer/artifact must not overwrite the fallback.
                    self.promote(previous, remember_previous=False)
                    self.store.trace("PROMOTE", "ROLLBACK", model=previous["model_version"], reason="load failure")
                    return self.load()
                raise


class Agent:
    def __init__(self, settings, store, registry, client=None):
        self.settings, self.store, self.registry = settings, store, registry
        self.client = client or httpx.Client(base_url=settings.url, headers={"Authorization": "Bearer " + settings.token}, timeout=5)
        self.stop = threading.Event()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.training = None
        self.interval = settings.poll_seconds

    def flush_evidence(self):
        with self.store.connect() as connection:
            rows = connection.execute("SELECT * FROM outbox WHERE receipt IS NULL AND terminal=0 AND retry_at<=? AND json_extract(payload,'$.session_id')=? LIMIT 20",
                                      (time.time(),self.settings.session)).fetchall()
        for row in rows:
            status, receipt, error = None, None, None
            try:
                response = self.client.post("/v1/agent-events", json=json.loads(row["payload"]))
                status = response.status_code
                if status in (200, 201):
                    receipt = response.json()
                    if receipt.get("status") != "ACCEPTED" or not receipt.get("receipt_id"):
                        raise ValueError("invalid evidence receipt")
                with self.store.connect() as connection:
                    connection.execute("UPDATE outbox SET receipt=?,terminal=?,retry_at=? WHERE id=?",
                                       (encode(receipt) if receipt else None, int(status in (401,403,409,413,422)),
                                        time.time() + self.retry_after(response), row["id"]))
            except (httpx.HTTPError, ValueError):
                error = "transport or receipt error"
            self.store.append("agent_receipts.jsonl", dict(payload=json.loads(row["payload"]), http_status=status,
                                                         receipt=receipt, timestamp_utc=utcnow(), error=error))

    @staticmethod
    def retry_after(response):
        value = response.headers.get("Retry-After", "5")
        try:
            return max(1, float(value))
        except ValueError:
            from email.utils import parsedate_to_datetime
            try:
                return max(1, parsedate_to_datetime(value).timestamp() - time.time())
            except (ValueError, TypeError):
                return 5

    def submit(self, row, limit):
        if row["receipt"] or row["terminal"] or row["retry_at"] > time.time() or time.time() >= limit:
            return
        payload, status, receipt, error = json.loads(row["payload"]), None, None, None
        with self.store.connect() as connection:
            connection.execute("UPDATE decisions SET attempts=attempts+1 WHERE id=?", (row["id"],))
        try:
            response = self.client.post("/v1/predictions", json=payload, timeout=min(5, max(0.05, limit-time.time())))
            status = response.status_code
            if status in (200, 201):
                receipt = response.json()
                self.store.accepted(row, receipt)
            else:
                error = f"HTTP {status}"
                self.store.increment("nvda_submission_failures_total")
            with self.store.connect() as connection:
                connection.execute("UPDATE decisions SET terminal=?,retry_at=? WHERE id=?",
                                   (int(status in (401,403,409,422)), time.time()+self.retry_after(response), row["id"]))
        except (httpx.HTTPError, ValueError):
            error = "transport or receipt error"
            receipt = None
            self.store.increment("nvda_submission_failures_total")
        self.store.append("predictions.jsonl", dict(timestamp_utc=utcnow(),roll_no=self.settings.roll_no,
                          session_id=self.settings.session,event_id=payload["event_id"],attempt_no=row["attempts"]+1,
                          payload=payload,http_status=status,receipt=receipt,error=error))
        self.store.trace("SUBMIT", "ACCEPTED" if receipt else "FAILED", payload["event_id"], payload["model_version"], http_status=status)

    def process(self, session):
        event = session["event_id"]
        row = self.store.decision(self.settings.session, event)
        if row:
            self.submit(row, deadline(session["deadline_utc"]))
            return
        started = time.monotonic()
        response = self.client.get("/v1/bars", params={"limit": self.settings.bars_limit})
        response.raise_for_status()
        snapshots = self.store.path / "snapshots"
        snapshots.mkdir(exist_ok=True)
        raw_path = snapshots / (uuid.uuid4().hex + ".json")
        raw_path.write_bytes(response.content)
        snapshot = response.json()
        if any(snapshot.get(key) != session.get(key) for key in ("session_id", "event_id", "as_of")):
            self.store.trace("ERROR", "EVENT_RACE", event, snapshot_path=str(raw_path))
            return
        self.store.trace("FETCH", "OK", event, snapshot_path=str(raw_path))
        digest, manifest, probability, reason, baseline = None, None, None, "OK", None
        drift = False
        try:
            digest = hashlib.sha256(canonical_snapshot(snapshot["bars"])).hexdigest()
            bars = validate_bars(snapshot["bars"])
            if bars[-1]["date"] != session["as_of"]:
                raise InvalidData("snapshot does not end at as_of")
            self.store.trace("VALIDATE", "OK", event, rows=len(bars))
            from src.adaptation import observe
            drift, baseline = observe(self, bars, event, digest)
            rows = feature_rows(bars)
            if not rows:
                reason = "INSUFFICIENT_DATA"
            else:
                try:
                    manifest, model = self.registry.safe_load()
                    if manifest["trained_through"] > session["as_of"]:
                        raise ValueError("model fitted after event as_of")
                    probability = float(probability_up(model, matrix(rows[-1:]))[0])
                except Exception:
                    manifest = None
                    reason = "MODEL_UNAVAILABLE"
        except (InvalidData, KeyError, TypeError, ValueError, OverflowError):
            reason = "INVALID_DATA"
            self.store.increment("nvda_data_validation_failures_total")
            self.store.trace("VALIDATE", "FAILED", event, reason=reason, snapshot_path=str(raw_path))
            self.store.trace("DRIFT_CHECK", "INVALID_DATA", event, threshold=0.30, window=30)
        except (OSError, EOFError):
            reason = "MODEL_UNAVAILABLE"
        payload = dict(schema_version="1.0", roll_no=self.settings.roll_no, session_id=self.settings.session,
                       event_id=event,symbol="NVDA",as_of=session["as_of"],target_date=session["next_session"],
                       status="PREDICTED" if probability is not None else "ABSTAINED",
                       direction=("UP" if probability > .5 else "DOWN") if probability is not None else None,
                       probability_up=probability,model_version=manifest["model_version"] if manifest else None,
                       model_sha256=manifest["model_sha256"] if manifest else None,
                       trained_through=manifest["trained_through"] if manifest else None,
                       data_sha256=digest,drift_detected=drift,reason_code=reason)
        self.store.trace("PREDICT" if probability is not None else "ABSTAIN", reason, event, payload["model_version"])
        row = self.store.pending(payload, baseline)
        self.submit(row, deadline(session["deadline_utc"]))
        self.store.latency(time.monotonic()-started)

    def step(self):
        finished_cutoff = self.store.get("finished_cutoff")
        if finished_cutoff:
            self.flush_evidence()
            if time.time() >= finished_cutoff:
                self.stop.set()
            return
        response = self.client.get("/v1/session")
        response.raise_for_status()
        session = response.json()
        if session["session_id"] != self.settings.session or session.get("symbol") != "NVDA":
            raise ValueError("instructor session/symbol mismatch")
        self.interval = max(.1, float(session.get("poll_seconds") or self.settings.poll_seconds))
        phase = session["phase"]
        self.store.set("state", phase)
        if phase == "OPEN":
            self.store.set("last_event_id", session["event_id"])
            self.process(session)
        elif phase == "CLOSED" and session.get("event_id"):
            row = self.store.decision(self.settings.session, session["event_id"])
            if row and row["attempts"] and not row["receipt"]:
                # Identical recovery only: the server rejects an unaccepted stale payload.
                self.submit(row, time.time()+5)
        elif phase == "FINISHED":
            response = self.client.get("/v1/bars", params={"limit": self.settings.bars_limit})
            response.raise_for_status()
            snapshot = response.json()
            if snapshot.get("session_id") == self.settings.session and snapshot.get("as_of") == session["as_of"]:
                from src.adaptation import settle
                settle(self, validate_bars(snapshot["bars"]))
            cutoff = session.get("evidence_deadline_utc")
            self.store.set("finished_cutoff", deadline(cutoff) if cutoff else time.time()+600)
        self.flush_evidence()

    def run(self):
        while not self.stop.is_set():
            try:
                self.step()
            except httpx.HTTPStatusError as error:
                status = error.response.status_code
                self.store.set("state", "ERROR")
                self.store.trace("ERROR", "HTTP_ERROR", http_status=status)
                if status in (401,403):
                    self.stop.set()
                elif status in (429,503):
                    self.interval = self.retry_after(error.response)
            except Exception as error:
                self.store.set("state", "ERROR")
                self.store.trace("ERROR", type(error).__name__, reason="worker cycle failed; no secret logged")
            self.stop.wait(self.interval)
