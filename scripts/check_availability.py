"""Record an actual read-only availability probe; never fabricate uptime."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def check(base_url):
    results=[]
    for path in ('/health','/ready'):
        started=time.monotonic()
        status=None
        error=None
        payload=None
        try:
            with urlopen(base_url.rstrip('/')+path,timeout=90) as response:
                status=response.status
                payload=json.load(response)
        except HTTPError as failure:
            status=failure.code
            error='HTTP error'
        except (URLError,TimeoutError,ValueError) as failure:
            error=type(failure).__name__
        healthy=status==200 and isinstance(payload,dict) and (payload.get('status')=='ok' if path=='/health' else payload.get('ready') is True)
        results.append(dict(path=path,http_status=status,healthy=healthy,error=error,latency_seconds=round(time.monotonic()-started,4)))
    return dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),base_url=base_url,
                available=all(row['healthy'] for row in results),checks=results)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',required=True)
    parser.add_argument('--output',type=Path,default=Path('evidence/availability.jsonl'))
    args=parser.parse_args()
    report=check(args.url)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(report)+'\n')
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report['available'] else 1)
