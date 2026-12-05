"""Verify the deployed prediction backend using HTTP and no extra dependencies."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.data import load_csv


def verify(base_url):
    def request(path, payload=None):
        body = None if payload is None else json.dumps(payload).encode()
        req = Request(base_url.rstrip('/') + path, data=body,
                      headers={"Content-Type": "application/json"})
        try:
            with urlopen(req, timeout=60) as response:
                return response.status, json.load(response)
        except HTTPError as error:
            return error.code, json.load(error)

    manifest = json.loads((ROOT / 'evidence/model-manifest.json').read_text())
    data_path = ROOT / 'artifacts/dvc-store/files/md5/42/b763422347afac23e5491c4f9b03a7'
    bars = load_csv(data_path)[-21:]
    checks = []

    def check(name, condition):
        if not condition:
            raise AssertionError(name)
        checks.append(name)

    status, health = request('/health')
    check('health', status == 200 and health['status'] == 'ok')
    status, ready = request('/ready')
    check('ready_and_expected_model', status == 200 and ready['ready'] is True
          and ready['model_version'] == manifest['model_version'])
    status, example = request('/predict')
    check('historical_example', status == 200 and 'historical' in example['example'])
    status, posted = request('/predict', {'bars': bars})
    check('prediction_contract', status == 200 and posted['as_of'] == bars[-1]['date']
          and posted['model_version'] == manifest['model_version']
          and math.isfinite(posted['probability_up'])
          and 0 <= posted['probability_up'] <= 1
          and posted['direction'] == ('UP' if posted['probability_up'] > 0.5 else 'DOWN'))
    check('post_matches_packaged_example', all(posted[k] == example[k] for k in posted))
    check('model_matches_verified_artifact',
          math.isclose(posted['probability_up'], manifest['reload_probability_check'], abs_tol=1e-12))
    for name, payload in (
        ('insufficient_history', {'bars': bars[:-1]}),
        ('invalid_close', {'bars': bars[:-1] + [{**bars[-1], 'close': -1}]}),
        ('duplicate_date', {'bars': bars + [bars[-1]]}),
        ('missing_bars', {'wrong': bars}),
        ('null_bars', {'bars': None}),
    ):
        status, _ = request('/predict', payload)
        check(name, status == 422)
    status, schema = request('/openapi.json')
    check('openapi', status == 200 and '/predict' in schema['paths'])
    return {'base_url': base_url, 'checks_passed': checks, 'prediction': posted,
            'model_sha256': hashlib.sha256((ROOT / manifest['model_path']).read_bytes()).hexdigest()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://localhost:8000')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = verify(args.base_url)
    serialized = json.dumps(result, indent=2) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(serialized, encoding='utf-8')
    print(serialized, end='')
