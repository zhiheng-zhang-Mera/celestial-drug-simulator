"""Mayo lookup, response parsing and cached summaries."""
import hashlib
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import Request
from src.external.transport import open_source

from src.external.cache import CACHE_DIR, write_cache
from src.external.normalization import _clean, normalize

MAYO_SEARCH = 'https://www.mayoclinic.org/search/drugs-supplements?q={query}'

USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
    '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
)


class PharmacopoeiaError(RuntimeError):
    """Readable failure with a stable code for the UI."""

    def __init__(self, code, message, status=None):
        super().__init__(message)
        self.code = code
        self.status = status


class _PageParser(HTMLParser):
    """Small extractor: title, meta description, headings, paragraph text and links."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ''
        self.meta_description = ''
        self.sections = []
        self.links = []
        self._heading = None
        self._buffer = []
        self._in_title = False
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'style'):
            self._skip += 1
            return
        if tag == 'title':
            self._in_title = True
        elif tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])
        elif tag == 'meta' and attrs.get('name', '').lower() in ('description', 'og:description'):
            self.meta_description = (attrs.get('content') or '').strip()
        elif tag in ('h1', 'h2', 'h3'):
            self._flush()
            self._heading = ''
        elif tag in ('p', 'li') and not self._heading:
            self._buffer.append('')

    def handle_endtag(self, tag):
        if tag in ('script', 'style') and self._skip:
            self._skip -= 1
            return
        if tag == 'title':
            self._in_title = False
        elif tag in ('h1', 'h2', 'h3') and self._heading is not None:
            heading = _clean(self._heading)
            if heading:
                self.sections.append({'heading': heading, 'text': ''})
            self._heading = None
        elif tag in ('p', 'li'):
            self._flush()

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title += data
        elif self._heading is not None:
            self._heading += data
        else:
            self._buffer.append(data)

    def _flush(self):
        if not self._buffer:
            return
        text = _clean(''.join(self._buffer))
        self._buffer = []
        if not text:
            return
        if self.sections:
            existing = self.sections[-1]['text']
            self.sections[-1]['text'] = (existing + ' ' + text).strip()[:1200]
        else:
            self.sections.append({'heading': '摘要', 'text': text[:1200]})


def search_url(name):
    return MAYO_SEARCH.format(query=quote(_clean(name)))


def _default_transport(url, timeout):
    target = urlsplit(url)
    if target.scheme != 'https' or target.netloc != 'www.mayoclinic.org':
        raise PharmacopoeiaError('MAYO_SOURCE', '链接超出 Mayo 来源范围。')
    request = Request(url, headers={
        'User-Agent': USER_AGENT,
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'en-US,en;q=0.9',
    })
    try:
        with open_source(request, timeout=timeout) as response:
            raw = response.read(4_000_001)
            if len(raw) > 4_000_000:
                raise PharmacopoeiaError('MAYO_RESPONSE_SIZE', 'Mayo 响应超过读取上限。')
            return response.status, raw.decode('utf-8', 'replace')
    except HTTPError as error:
        return error.code, ''
    except URLError as error:
        raise PharmacopoeiaError('MAYO_UNREACHABLE', '无法连接 Mayo：' + str(error.reason)) from error
    except TimeoutError as error:
        raise PharmacopoeiaError('MAYO_TIMEOUT', 'Mayo 请求超时。') from error


def parse_page(html, url=''):
    parser = _PageParser()
    parser.feed(html or '')
    title = _clean(parser.title) or ''
    excerpt = _clean(parser.meta_description)
    sections = []
    for section in parser.sections:
        text = _clean(section.get('text'))
        if text and text.casefold() != title.casefold():
            sections.append({'heading': section.get('heading') or '摘要', 'text': text})
    if not sections and excerpt:
        sections = [{'heading': '摘要', 'text': excerpt}]
    return {
        'url': url,
        'title': title,
        'excerpt': excerpt,
        'sections': sections[:10],
        'links': parser.links,
    }


def _drug_detail_link(links, base_url):
    """Pick the first Mayo drug monograph link from a search result page."""
    for href in links:
        target = urljoin(base_url, href)
        if urlsplit(target).scheme != 'https' or urlsplit(target).netloc != urlsplit(base_url).netloc:
            continue
        if '/drugs-supplements/' in target and '/description/drg-' in target:
            return target
    return None


class MayoClient:
    """Fetch a Mayo drug page and cache the parsed summary.

    `transport(url, timeout) -> (status, html)` is injectable for tests.
    """

    def __init__(self, transport=None, timeout=12, cache_dir=None):
        self.transport = transport or _default_transport
        self.timeout = timeout
        self.cache_dir = Path(cache_dir) if cache_dir else CACHE_DIR

    def update(self, query, identity=None):
        query = _clean(query)
        if not query:
            raise PharmacopoeiaError('MAYO_QUERY_EMPTY', '请先输入药物名称。')
        search_page = search_url(query)
        status, html = self.transport(search_page, self.timeout)
        if status == 403:
            raise PharmacopoeiaError('MAYO_FORBIDDEN', 'Mayo 拒绝自动访问（HTTP 403）；本地药典仍可用。', status=403)
        if status >= 400:
            raise PharmacopoeiaError('MAYO_HTTP_ERROR', f'Mayo 返回 HTTP {status}；本地药典仍可用。', status=status)
        page = parse_page(html, search_page)
        page_url = search_page
        detail_url = _drug_detail_link(page.get('links', []), search_page)
        if detail_url:
            detail_status, detail_html = self.transport(detail_url, self.timeout)
            if detail_status < 400 and detail_html:
                detail_page = parse_page(detail_html, detail_url)
                if detail_page['title'] or detail_page['sections']:
                    page = detail_page
                    page_url = detail_url
        if not page['title'] and not page['sections']:
            raise PharmacopoeiaError('MAYO_PARSE_EMPTY', 'Mayo 页面没有可解析的药物摘要。', status=status)
        record = {
            'schema': 1,
            'identity': _clean(identity) or _slug(query),
            'query': query,
            'url': page_url,
            'search_url': search_page,
            'status': 'mayo_cache',
            'retrieved_at': datetime.now(timezone.utc).isoformat(),
            'title': page['title'] or query,
            'excerpt': page['excerpt'],
            'sections': page['sections'],
            'content_sha256': hashlib.sha256((html or '').encode('utf-8')).hexdigest(),
            'not_clinically_validated': True,
        }
        write_cache(record, self.cache_dir)
        return record


def _slug(text):
    slug = re.sub(r'[^a-z0-9]+', '-', normalize(text)).strip('-')
    return slug or 'entry'


def mayo_facts(html):
    class Text(HTMLParser):
        def __init__(self): super().__init__(); self.parts = []
        def handle_data(self, data): self.parts.append(data)
    parser = Text(); parser.feed(html)
    text = ' '.join(' '.join(parser.parts).split())
    if 'Atomoxetine (oral route)' not in text or 'Description' not in text:
        raise ValueError('Mayo page identity/section missing')
    description = text.split('Description', 1)[1].split('Before Using', 1)[0]
    if 'selective norepinephrine reuptake inhibitors' not in description:
        raise ValueError('Mayo mechanism fact unavailable; parser requires review')
    return {'compound_id': 'atomoxetine', 'route': 'oral',
            'mechanism_class': 'selective norepinephrine reuptake inhibitor',
            'source_section': 'Description', 'extraction_status': 'FACT_EXTRACTED_REVIEW_PENDING'}
