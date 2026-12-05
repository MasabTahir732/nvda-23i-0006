from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import httpx
import joblib
from sklearn.dummy import DummyClassifier

from src.api import create_app
from src.adaptation import drift_check, quality_gate, retrain
from src.data import load_csv
from src.runtime import Agent, Registry, ROOT, Settings, Store


class RuntimeTests(unittest.TestCase):
    def test_offline_api_boot_and_required_routes(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings("00123","offline",evidence=Path(folder))
            with TestClient(create_app(settings)) as client:
                self.assertEqual(client.get('/health').json(),{'status':'ok','roll_no':'00123'})
                self.assertEqual(client.get('/ready').status_code,200)
                self.assertEqual(client.get('/prediction/latest').status_code,404)
                self.assertEqual(client.get('/agent/status').json()['state'],'OFFLINE')
                text=client.get('/metrics').text
                for metric in ('nvda_predictions_total','nvda_drift_detected','nvda_model_retrains_total',
                               'nvda_prediction_latency_seconds','nvda_submission_failures_total','nvda_data_validation_failures_total'):
                    self.assertIn(metric,text)

    def test_four_key_config_and_partial_credentials(self):
        with patch.dict('os.environ',dict(ROLL_NO='00123',MARKET_API_URL='https://market.test',MARKET_API_TOKEN='secret',SESSION_ID='s'),clear=True):
            self.assertEqual(Settings.from_env().mode,'replay')
        with patch.dict('os.environ',dict(MARKET_API_TOKEN='secret'),clear=True):
            with self.assertRaises(ValueError): Settings.from_env()

    def test_restart_retries_identical_payload_and_counts_acceptance_once(self):
        bars=load_csv(ROOT/'data/nvda.csv')[-750:]
        session=dict(session_id='s',symbol='NVDA',phase='OPEN',event_id='e1',as_of=bars[-1]['date'],
                     next_session='2018-02-08',deadline_utc=(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat(),poll_seconds=1)
        posted=[]
        def handler(request):
            self.assertEqual(request.headers['Authorization'],'Bearer secret')
            if request.url.path=='/v1/session': return httpx.Response(200,json=session)
            if request.url.path=='/v1/bars': return httpx.Response(200,json={**{k:session[k] for k in ('session_id','event_id','as_of')},'bars':bars})
            if request.url.path=='/v1/predictions':
                posted.append(json.loads(request.content))
                if len(posted)==1: raise httpx.ReadTimeout('lost receipt',request=request)
            return httpx.Response(200,json=dict(receipt_id='receipt',accepted_at='2026-12-05T00:00:00Z',status='ACCEPTED'))
        with tempfile.TemporaryDirectory() as folder:
            settings=Settings('00123','replay','https://market.test','secret','s',evidence=Path(folder))
            with patch('src.adaptation.observe',return_value=(False,.5)):
                for _ in range(3):
                    store=Store(settings)
                    with httpx.Client(base_url=settings.url,headers={'Authorization':'Bearer secret'},transport=httpx.MockTransport(handler)) as client:
                        agent=Agent(settings,store,Registry(store),client)
                        agent.step()
                        agent.pool.shutdown()
            self.assertEqual(len(posted),2)
            self.assertEqual(posted[0],posted[1])
            self.assertEqual(posted[0]['status'],'PREDICTED')
            self.assertIn('nvda_predictions_total{status="PREDICTED"} 1',store.metrics())
            self.assertNotIn('secret',(Path(folder)/'predictions.jsonl').read_text())

    def test_invalid_snapshot_abstains_and_archives_received_data(self):
        bars=load_csv(ROOT/'data/nvda.csv')[-50:]
        bars[-1]['volume']=-1
        session=dict(session_id='s',symbol='NVDA',phase='OPEN',event_id='bad',as_of=bars[-1]['date'],next_session='2018-02-08',
                     deadline_utc=(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat())
        def handler(request):
            if request.url.path=='/v1/session': return httpx.Response(200,json=session)
            if request.url.path=='/v1/bars': return httpx.Response(200,json=dict(session_id='s',event_id='bad',as_of=session['as_of'],bars=bars))
            return httpx.Response(201,json=dict(status='ACCEPTED',receipt_id='r',accepted_at='2026-12-05T00:00:00Z'))
        with tempfile.TemporaryDirectory() as folder:
            settings=Settings('00123','replay','https://market.test','secret','s',evidence=Path(folder))
            store=Store(settings)
            with httpx.Client(base_url=settings.url,transport=httpx.MockTransport(handler)) as client:
                agent=Agent(settings,store,Registry(store),client);agent.step();agent.pool.shutdown()
            self.assertEqual(store.latest()['reason_code'],'INVALID_DATA')
            self.assertEqual(store.latest()['status'],'ABSTAINED')
            self.assertTrue(list((Path(folder)/'snapshots').glob('*.json')))

    def test_drift_gate_and_real_retraining_promotes_then_rejects(self):
        # Clearly synthetic alternating prices create a learnable signal; not NVDA skill evidence.
        from test_data import synthetic_bars
        bars=synthetic_bars(220)
        for index,bar in enumerate(bars):
            close=100+index%2
            bar.update(open=close,close=close,high=close+1,low=close-1)
        detected,details=drift_check(bars)
        self.assertIn('checks',details)
        self.assertTrue(quality_gate(.1,.2,.25));self.assertFalse(quality_gate(.2,.2,.25))
        with tempfile.TemporaryDirectory() as folder:
            settings=Settings('00123','offline',evidence=Path(folder))
            store=Store(settings);registry=Registry(store)
            path=Path(folder)/'dummy.joblib'
            joblib.dump(DummyClassifier(strategy='prior').fit([[0]*10,[1]*10],[0,1]),path)
            registry.promote(dict(model_version='test-incumbent',model_path=str(path),model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                  model_family='logistic',trained_through='2020-01-01'))
            agent=Agent(settings,store,registry,httpx.Client(transport=httpx.MockTransport(lambda request:httpx.Response(500))))
            with patch.dict('os.environ',{'MLFLOW_TRACKING_URI':'sqlite:///'+(Path(folder)/'mlflow.db').as_posix()}):
                retrain(agent,bars,'test-snapshot',dict(event='test',trigger='synthetic-first'))
                promoted,_=registry.load()
                self.assertNotEqual(promoted['model_version'],'test-incumbent',(Path(folder)/'agent_events.jsonl').read_text())
                retrain(agent,bars,'test-snapshot',dict(event='test',trigger='synthetic-second'))
                self.assertEqual(registry.load()[0]['model_version'],promoted['model_version'])
            traces=(Path(folder)/'agent_events.jsonl').read_text()
            self.assertIn('"action":"PROMOTE"',traces)
            self.assertIn('"action":"REJECT"',traces)
            agent.client.close();agent.pool.shutdown()
            # MLflow retains pooled SQLite handles; release this test's DB on Windows.
            from mlflow.store.tracking.sqlalchemy_store import SqlAlchemyStore
            for uri,engine in list(SqlAlchemyStore._engine_map.items()):
                if folder.replace('\\','/') in uri:
                    engine.dispose()
                    SqlAlchemyStore._engine_map.pop(uri,None)

    def test_distribution_and_matured_performance_drift(self):
        from test_data import synthetic_bars
        bars=synthetic_bars(250)
        for index,bar in enumerate(bars):
            close=100 if index<200 else 100*1.05**(index-199)
            bar.update(open=close,close=close,high=close+1,low=close-1,volume=100 if index<200 else 100000)
        detected,details=drift_check(bars)
        self.assertTrue(detected)
        self.assertGreaterEqual(sum(check['statistic']>.30 and check['p_value']<.01 for check in details['checks']),2)
        short=bars[:25]
        self.assertFalse(drift_check(short)[0])
        outcomes=[dict(label=0,probability=.9,baseline=.1)]*30
        self.assertTrue(drift_check(short,outcomes)[0])


if __name__=='__main__': unittest.main()
