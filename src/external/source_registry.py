"""Bounded public-source adapters. No patient parameters accepted or transmitted."""
from src.infrastructure.filesystem.paths import INSTALL_ROOT
from src.infrastructure.filesystem.json_storage import write_json
from datetime import datetime, timezone
from hashlib import sha256
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request
from src.external.transport import open_source

ROOT = INSTALL_ROOT
CACHE = ROOT / 'data' / 'cache' / 'sources.json'
MAYO_URL = 'https://www.mayoclinic.org/drugs-supplements/atomoxetine-oral-route/description/drg-20066904'
from src.shared.source_snapshot import URLS, digest, validate_snapshot
from src.external.cpic import fetch_records
from src.external.mayo import mayo_facts

def fetch(url):
    # URLs are fixed constants, never derived from a genetic/profile input.
    if url not in (*URLS.values(), MAYO_URL):
        raise ValueError('未登记的公共来源地址。')
    request = Request(url, headers={'User-Agent': 'CelestialDrugResearch/0.4', 'Accept': 'application/json,text/html'})
    with open_source(request, timeout=15) as response:
        if response.url.split('/')[2] != url.split('/')[2]: raise ValueError('Unexpected source redirect host')
        body = response.read(2_000_001)
        if len(body) > 2_000_000: raise ValueError('Source response exceeds limit')
        return body

def refresh_sources(path=CACHE, transport=fetch):
    snapshot = {'schema': 1, 'retrieved_at': datetime.now(timezone.utc).isoformat()}
    snapshot.update(fetch_records(transport))
    try:
        raw = transport(MAYO_URL)
        text = raw.decode('utf-8', errors='replace')
        facts = mayo_facts(text)
        # Store transport/identity metadata, never republish the copyrighted full article.
        snapshot['mayo'] = {'status': 'FACTS_FETCHED', 'url': MAYO_URL, 'facts': facts,
                            'facts_sha256': digest(facts),
                            'response_sha256': sha256(raw).hexdigest(), 'content_import': 'NOT_LICENSED',
                            'role': 'educational reference only; not numeric model input'}
    except Exception as exc:
        snapshot['mayo'] = {'status': 'FETCH_FAILED', 'url': MAYO_URL, 'error': str(exc)[:300]}
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, snapshot)
    return snapshot

def load_snapshot(path=CACHE):
    try: snapshot = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc: raise ValueError('缺少可读来源快照；请刷新公共资料。') from exc
    validate_snapshot(snapshot)
    return snapshot
