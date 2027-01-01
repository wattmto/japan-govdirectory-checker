"""Minimal requests-compatible shim for check-expected-results-count.py.
Only implements what the official script uses: requests.post(url, headers=, data=)
and requests.RequestException."""
import json as _json
import urllib.error
import urllib.request
from urllib.parse import urlencode


class RequestException(Exception):
    pass


def post(url, headers=None, data=None, timeout=120):
    body = data.encode() if isinstance(data, str) else urlencode(data or {}).encode()
    req = urllib.request.Request(url, data=body, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode()

        class R:
            def __init__(self, body):
                self._body = body

            def json(self):
                return _json.loads(self._body)

            def raise_for_status(self):
                pass

        return R(body)
    except urllib.error.URLError as e:
        raise RequestException(str(e))
