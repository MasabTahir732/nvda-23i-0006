"""Run seed/recover in separate containers on one volume; local instructor mock only."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from unittest.mock import patch

import httpx

from src.data import load_csv
from src.runtime import Agent, Registry, ROOT, Settings, Store, encode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['seed', 'recover'])
    parser.add_argument('--state', type=Path, default=Path('/verification-state'))
    args = parser.parse_args()
    settings = Settings('00123','replay','https://local-instructor.test','fixture-token','persistence-test',evidence=args.state)
    args.state.mkdir(parents=True,exist_ok=True)
    server_path = args.state/'mock-server.json'
    if args.phase=='seed':
        if server_path.exists():
            raise RuntimeError('seed requires an empty dedicated test volume')
        server = dict(accepted_payload=None,receipt=None,prediction_requests=[],evidence={})
    else:
        server = json.loads(server_path.read_text())
    bars = load_csv(ROOT/'data/nvda.csv')[-750:]
    session = dict(session_id=settings.session,symbol='NVDA',phase='OPEN',event_id='fixture-event',
                   as_of=bars[-1]['date'],next_session='2018-02-08',poll_seconds=1,
                   deadline_utc=(datetime.now(timezone.utc)+timedelta(minutes=2)).isoformat())
    def persist_server():
        server_path.write_text(encode(server),encoding='utf-8')
    def handler(request):
        assert request.headers['Authorization']=='Bearer fixture-token'
        if request.url.path=='/v1/session':
            return httpx.Response(200,json=session)
        if request.url.path=='/v1/bars':
            return httpx.Response(200,json={**{k:session[k] for k in ('session_id','event_id','as_of')},'bars':bars})
        payload=json.loads(request.content)
        if request.url.path=='/v1/predictions':
            server['prediction_requests'].append(payload)
            if server['accepted_payload'] is None:
                server['accepted_payload']=payload
                server['receipt']=dict(receipt_id='fixture-receipt',accepted_at='2026-12-05T00:00:00Z',status='ACCEPTED')
                persist_server()
                raise httpx.ReadTimeout('fixture: response lost after acceptance',request=request)
            assert payload==server['accepted_payload'], 'restart changed the exact decision'
            persist_server()
            return httpx.Response(200,json=server['receipt'])
        assert request.url.path=='/v1/agent-events'
        key=payload['evidence_id']
        if key in server['evidence']:
            assert payload==server['evidence'][key]
        server['evidence'][key]=payload
        persist_server()
        return httpx.Response(201,json=dict(receipt_id=key,accepted_at='2026-12-05T00:00:00Z',status='ACCEPTED'))
    store=Store(settings)
    with httpx.Client(base_url=settings.url,headers={'Authorization':'Bearer fixture-token'},transport=httpx.MockTransport(handler)) as client:
        agent=Agent(settings,store,Registry(store),client)
        try:
            with patch('src.adaptation.observe',return_value=(False,.5)):
                agent.step()
                if args.phase=='recover':
                    agent.step()
        finally:
            agent.pool.shutdown()
    decision=store.decision(settings.session,'fixture-event')
    assert decision['payload']==encode(server['accepted_payload'])
    assert list((args.state/'snapshots').glob('*.json'))
    if args.phase=='seed':
        assert decision['receipt'] is None
        assert len(server['prediction_requests'])==1
    else:
        assert json.loads(decision['receipt'])==server['receipt']
        assert decision['attempts']==2
        assert len(server['prediction_requests'])==2
        assert server['prediction_requests'][0]==server['prediction_requests'][1]
        assert 'nvda_predictions_total{status="PREDICTED"} 1' in store.metrics()
        logs=[json.loads(line) for line in (args.state/'predictions.jsonl').read_text().splitlines()]
        assert [row['attempt_no'] for row in logs]==[1,2]
        assert logs[0]['receipt'] is None and logs[1]['receipt']==server['receipt']
        assert (args.state/'agent_receipts.jsonl').is_file()
    summary=dict(phase=args.phase,passed=True,attempts=decision['attempts'],
                 receipt_persisted=decision['receipt'] is not None,
                 model_version=agent.registry.load()[0]['model_version'],
                 snapshot_archived=True,mock_only=True)
    (args.state/(args.phase+'-result.json')).write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
