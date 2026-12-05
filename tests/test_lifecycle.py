"""Lifecycle integration checks using fabricated bars, never replay outcomes."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import httpx
import joblib
from sklearn.dummy import DummyClassifier

from src.adaptation import observe
from src.api import create_app
from src.data import snapshot_sha256
from src.runtime import Agent, Registry, Settings, Store
from test_data import synthetic_bars


def dummy_manifest(folder, version):
    path = Path(folder) / (version + '.joblib')
    joblib.dump(DummyClassifier(strategy='prior').fit([[0]*10, [1]*10], [0, 1]), path)
    return dict(model_version=version, model_path=str(path),
                model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                model_family='logistic', trained_through='2020-01-01')


def alternating_bars(count):
    bars = synthetic_bars(count)
    for i, bar in enumerate(bars):
        close = 100 + i % 2
        bar.update(open=close, close=close, high=close+1, low=close-1)
    return bars


class LifecycleTests(unittest.TestCase):
    def test_rollback_recovers_corrupt_artifact_and_survives_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings('00123', 'offline', evidence=Path(folder))
            store = Store(settings)
            registry = Registry(store)
            previous = dummy_manifest(folder, 'previous')
            current = dummy_manifest(folder, 'current')
            registry.promote(previous)
            registry.promote(current)
            Path(current['model_path']).write_bytes(b'corrupted artifact')
            self.assertEqual(registry.safe_load()[0]['model_version'], 'previous')
            self.assertEqual(Registry(Store(settings)).load()[0]['model_sha256'], previous['model_sha256'])
            self.assertIn('ROLLBACK', (Path(folder)/'agent_events.jsonl').read_text())

    def test_rollback_recovers_corrupt_serving_pointer(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings('00123', 'offline', evidence=Path(folder))
            registry = Registry(Store(settings))
            registry.promote(dummy_manifest(folder, 'previous'))
            registry.promote(dummy_manifest(folder, 'current'))
            registry.pointer.write_text('{interrupted pointer')
            self.assertEqual(registry.safe_load()[0]['model_version'], 'previous')
            self.assertEqual(registry.store.get('previous_model')['model_version'], 'previous')

    def test_blocked_retraining_resumes_after_restart_and_promoted_model_serves(self):
        bars = alternating_bars(141)
        outcomes = [dict(label=0, probability=.9, baseline=.1)] * 30
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings('00123', 'offline', evidence=Path(folder))
            registry = Registry(Store(settings))
            registry.promote(dummy_manifest(folder, 'incumbent'))
            uri = 'sqlite:///' + str(Path(folder)/'mlflow.db')
            with patch.dict('os.environ', {'MLFLOW_TRACKING_URI': uri}), patch('src.adaptation.settle', return_value=outcomes):
                first = Agent(settings, registry.store, registry)
                try:
                    observe(first, bars[:-1], 'trigger-event', snapshot_sha256(bars[:-1]))
                    first.training.result(timeout=120)
                    pending = first.store.get('retrain_pending')
                    self.assertIsNotNone(pending)
                    self.assertIn('BLOCKED', (Path(folder)/'agent_events.jsonl').read_text())
                finally:
                    first.pool.shutdown(); first.client.close()
                # New process state: same durable trigger, one newly matured label.
                store = Store(settings)
                second = Agent(settings, store, Registry(store))
                try:
                    observe(second, bars, 'next-event', snapshot_sha256(bars))
                    second.training.result(timeout=120)
                    self.assertIsNone(store.get('retrain_pending'))
                    deployed = second.registry.load()[0]
                    self.assertNotEqual(deployed['model_version'], 'incumbent')
                    traces = [json.loads(line) for line in (Path(folder)/'agent_events.jsonl').read_text().splitlines()]
                    requests = [row for row in traces if row['action'] == 'RETRAIN_REQUESTED']
                    self.assertEqual(len(requests), 1)
                    completed = [row for row in traces if row['action']=='TRAIN' and row['outcome']=='COMPLETED']
                    self.assertEqual(completed[0]['details']['trigger_evidence_id'], pending['trigger'])
                    with TestClient(create_app(settings)) as client:
                        response = client.post('/predict', json={'bars': bars[-21:]})
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(response.json()['model_version'], deployed['model_version'])
                finally:
                    second.pool.shutdown(); second.client.close()

    def test_new_events_are_submitted_while_retraining_is_running(self):
        bars = synthetic_bars(171)
        entered, release = threading.Event(), threading.Event()
        session = dict(session_id='s', symbol='NVDA', phase='OPEN', event_id='e1',
                       as_of=bars[-2]['date'], next_session=bars[-1]['date'],
                       deadline_utc=(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat())
        submitted = []
        def train(*args):
            entered.set()
            if not release.wait(15):
                raise TimeoutError('test did not release trainer')
        def handler(request):
            if request.url.path == '/v1/session':
                return httpx.Response(200, json=session)
            if request.url.path == '/v1/bars':
                visible = bars[:-1] if session['event_id']=='e1' else bars
                return httpx.Response(200, json={**{k:session[k] for k in ('session_id','event_id','as_of')}, 'bars':visible})
            if request.url.path == '/v1/predictions':
                submitted.append(json.loads(request.content))
            return httpx.Response(201, json=dict(receipt_id='r'+str(len(submitted)), accepted_at='2026-12-05T00:00:00Z', status='ACCEPTED'))
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings('00123','replay','https://market.test','secret','s',evidence=Path(folder))
            store = Store(settings)
            with httpx.Client(base_url=settings.url, transport=httpx.MockTransport(handler)) as client:
                agent = Agent(settings, store, Registry(store), client)
                try:
                    with patch('src.adaptation.drift_check',return_value=(True,dict(statistic=.8,threshold=.3))), patch('src.adaptation.retrain',side_effect=train):
                        agent.step()
                        self.assertTrue(entered.wait(2))
                        self.assertFalse(agent.training.done())
                        session.update(event_id='e2',as_of=bars[-1]['date'],next_session='2025-08-29')
                        agent.step()
                        self.assertEqual([p['event_id'] for p in submitted], ['e1','e2'])
                        self.assertTrue(all(p['status']=='PREDICTED' for p in submitted))
                        self.assertFalse(agent.training.done())
                finally:
                    release.set(); agent.pool.shutdown()

    def test_evidence_receipt_recovery_uses_identical_payload_after_restart(self):
        received = []
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings('00123','replay','https://market.test','secret','s',evidence=Path(folder))
            store = Store(settings)
            registry = Registry(store)
            def handler(request):
                received.append(json.loads(request.content))
                if len(received)==1:
                    raise httpx.ReadTimeout('lost evidence receipt',request=request)
                return httpx.Response(200,json=dict(receipt_id='evidence-receipt',accepted_at='2026-12-05T00:00:00Z',status='ACCEPTED'))
            with httpx.Client(base_url=settings.url,transport=httpx.MockTransport(handler)) as client:
                first = Agent(settings,store,registry,client)
                try: first.flush_evidence()
                finally: first.pool.shutdown()
                second_store = Store(settings)
                second = Agent(settings,second_store,Registry(second_store),client)
                try:
                    second.flush_evidence()
                    second.flush_evidence()
                finally: second.pool.shutdown()
            self.assertEqual(len(received),2)
            self.assertEqual(received[0],received[1])
            rows=[json.loads(line) for line in (Path(folder)/'agent_receipts.jsonl').read_text().splitlines()]
            self.assertIsNone(rows[0]['receipt'])
            self.assertEqual(rows[1]['receipt']['receipt_id'],'evidence-receipt')


if __name__ == '__main__':
    unittest.main()
