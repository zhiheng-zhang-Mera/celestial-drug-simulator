from src.infrastructure.filesystem.paths import INSTALL_ROOT
from src.infrastructure.filesystem.json_storage import write_json
import json
from pathlib import Path
import re
from src.external.normalization import _clean

CACHE_DIR = INSTALL_ROOT / 'data' / 'cache' / 'pharmacopoeia'


def cache_path(identity, cache_dir=None):
    key = _clean(identity) or 'entry'
    slug = re.sub(r'[^a-z0-9._-]+', '-', key.casefold()).strip('-') or 'entry'
    return (Path(cache_dir) if cache_dir else CACHE_DIR) / (slug + '.json')


def read_cache(identity, cache_dir=None):
    path = cache_path(identity, cache_dir)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def write_cache(record, cache_dir=None):
    path = cache_path(record.get('identity') or record.get('query'), cache_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, record, newline=True)
    return path
