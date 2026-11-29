"""HTTPS transport constrained to the source host across redirects."""
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener


class SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        origin, target = urlsplit(request.full_url), urlsplit(newurl)
        if target.scheme != 'https' or target.netloc != origin.netloc:
            raise URLError('来源重定向超出当前站点范围。')
        return super().redirect_request(request, fp, code, message, headers, newurl)


def open_source(request, timeout):
    return build_opener(SameHostRedirect()).open(request, timeout=timeout)
