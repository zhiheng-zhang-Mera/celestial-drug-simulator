import re


def _clean(text):
    return re.sub(r'\s+', ' ', text or '').strip()


def normalize(text):
    return _clean(str(text or '')).casefold()
