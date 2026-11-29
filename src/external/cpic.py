"""Fetch fixed CPIC queries for a source snapshot."""
import json
from hashlib import sha256
from src.shared.source_snapshot import URLS, digest


def fetch_records(transport):
    snapshot = {}
    for key, url in URLS.items():
        try:
            raw = transport(url)
            data = json.loads(raw)
            if not isinstance(data, list) or not data: raise ValueError('Empty or malformed source')
            snapshot[key] = {'status': 'FETCHED', 'url': url, 'data': data, 'data_sha256': digest(data),
                             'response_sha256': sha256(raw).hexdigest(), 'license_review': 'PENDING'}
        except Exception as exc:
            snapshot[key] = {'status': 'FETCH_FAILED', 'url': url, 'error': str(exc)[:300]}
    return snapshot
