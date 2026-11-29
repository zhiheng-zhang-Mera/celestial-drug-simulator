"""Bounded transport for public FDA label queries."""
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_RESPONSE_BYTES = 1_000_000
TIMEOUT_SECONDS = 8


def _validate_api_url(url):
    parsed = urlparse(url)
    if (parsed.scheme != 'https' or parsed.netloc != 'api.fda.gov'
            or parsed.path != '/drug/label.json' or parsed.fragment):
        raise ValueError('非授权公共标签地址')


class _OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_api_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, opener_factory=build_opener):
    """Bounded HTTPS fetch; redirects are checked before any redirected request."""
    _validate_api_url(url)
    request = Request(url, headers={'User-Agent': 'CelestialDrugResearch/0.5',
                                    'Accept': 'application/json'})
    with opener_factory(_OfficialRedirect()).open(request, timeout=TIMEOUT_SECONDS) as response:
        _validate_api_url(response.geturl())
        raw = response.read(MAX_RESPONSE_BYTES + 1)
    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError('标签响应超过大小上限')
    return raw
