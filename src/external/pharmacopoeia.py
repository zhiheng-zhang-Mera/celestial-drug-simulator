"""Offline-first drug name search with an optional Mayo cloud update.

Design boundaries:

* The embedded `data/pharmacopoeia/index.json` always works offline. It is built
  from the curated profiles, the interaction catalog and reviewed aliases.
* Mayo is the only cloud provider (per product requirement). Requests carry the
  drug name only — never dose, physiology, genetics or identity. The site blocks
  automated access from some networks (HTTP 403); that is reported as a real
  error and the local index stays usable.
* Successful cloud responses are cached under `data/cache/pharmacopoeia/` with
  URL, retrieval time and a content hash. The cache is runtime state, not a
  source of clinical claims.
"""
from __future__ import annotations

from src.infrastructure.filesystem.paths import INSTALL_ROOT
import json
from pathlib import Path
from src.external.cache import CACHE_DIR, cache_path, read_cache, write_cache
from src.external.mayo import MayoClient, PharmacopoeiaError, parse_page, search_url
from src.external.normalization import _clean, normalize

ROOT = INSTALL_ROOT
INDEX_PATH = ROOT / 'data' / 'pharmacopoeia' / 'index.json'

SOURCE_LABELS = {
    'local_profile': '本地药典 · 来源档案',
    'local_evidence': '本地药典 · 文献关联',
    'local_index': '本地药典',
    'mayo_cache': '本地缓存 · Mayo',
}


def load_entries(cache_dir=None, include_cache=True):
    """Embedded entries plus (optionally) cached Mayo records."""
    cache_dir = Path(cache_dir) if cache_dir else CACHE_DIR
    entries = []
    if INDEX_PATH.exists():
        payload = json.loads(INDEX_PATH.read_text(encoding='utf-8'))
        entries.extend(payload.get('entries', []))
    if include_cache and cache_dir.is_dir():
        known = {entry['identity'] for entry in entries}
        for path in sorted(cache_dir.glob('*.json')):
            try:
                record = json.loads(path.read_text(encoding='utf-8'))
            except (OSError, ValueError):
                continue
            identity = str(record.get('identity') or path.stem)
            if identity in known:
                continue
            names = [name for name in (record.get('query'), record.get('title')) if name]
            if not names:
                continue
            entries.append({
                'identity': identity,
                'display': record.get('title') or record.get('query') or identity,
                'names': list(dict.fromkeys(names)),
                'source': 'mayo_cache',
                'status': 'mayo_cache',
                'has_profile': False,
                'has_label_cache': False,
                'catalog_present': False,
                'note': 'Mayo 缓存记录 · 仅名称与摘要，未做临床校验',
                'label_url': record.get('url', ''),
                'cached_at': record.get('retrieved_at'),
            })
    return entries


def search(query, entries=None, limit=8):
    query = _clean(query)
    if not query:
        return []
    key = query.casefold()
    scored = []
    for entry in entries if entries is not None else load_entries():
        best = None
        for name in entry.get('names', []):
            name_key = str(name).casefold()
            if name_key == key:
                best = 0 if best is None else min(best, 0)
            elif name_key.startswith(key):
                best = 1 if best is None else min(best, 1)
            elif key in name_key:
                best = 2 if best is None else min(best, 2)
        if best is not None:
            scored.append((best, entry.get('display', ''), entry))
    scored.sort(key=lambda item: (item[0], item[1]))
    return [entry for _score, _display, entry in scored[:limit]]


def resolve(name, entries=None):
    query = _clean(name)
    if not query:
        return None
    exact = []
    for entry in entries if entries is not None else load_entries():
        for candidate in entry.get('names', []):
            if str(candidate).casefold() == query.casefold():
                exact.append(entry)
                break
    if len(exact) == 1:
        return exact[0]
    matches = search(query, entries=entries, limit=2)
    return matches[0] if len(matches) == 1 else None


def source_label(entry):
    return SOURCE_LABELS.get(entry.get('source', ''), entry.get('source', '本地药典'))
