"""Fetching, with the standard library only. Public web addresses, GET or a JSON POST."""
import gzip
import html
import ipaddress
import json
import os
import re
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

AGENT = "Mozilla/5.0 (compatible; open-leads/0.1)"
MAX_BYTES = 8_000_000
TRIES = 3


class FetchError(Exception):
    pass


def guard(url):
    """Refuse anything that is not a public http(s) address: pages we read can contain hostile links."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise FetchError(f"not a web address: {url[:120]}")
    try:
        found = socket.getaddrinfo(parts.hostname, None)
    except (OSError, UnicodeError) as e:
        raise FetchError(f"cannot find {parts.hostname}") from e
    for row in found:
        if not ipaddress.ip_address(row[4][0].split("%")[0]).is_global:
            raise FetchError(f"{parts.hostname} is not a public address")


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        guard(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_open = urllib.request.build_opener(_Redirects()).open


def _headers(url):
    host = urllib.parse.urlsplit(url).hostname or ""
    if host == "sec.gov" or host.endswith(".sec.gov"):
        contact = os.environ.get("SEC_CONTACT", "").strip()
        if not contact:
            raise FetchError("the SEC asks every caller for a contact. Copy .env.example to .env and put "
                             "your own company and email on the SEC_CONTACT line")
        return {"User-Agent": contact, "Accept-Encoding": "gzip"}
    return {"User-Agent": AGENT, "Accept-Encoding": "gzip",
            "Accept": "text/html,application/json;q=0.9,*/*;q=0.8", "Accept-Language": "en"}


def fetch(url, body=None, timeout=25):
    """The response text. Retries a rate limit or a server error; never hides a failure."""
    guard(url)
    headers = _headers(url)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    last = ""
    for attempt in range(TRIES):
        try:
            with _open(urllib.request.Request(url, data=data, headers=headers), timeout=timeout) as r:
                raw = r.read(MAX_BYTES)
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                return raw.decode(r.headers.get_content_charset() or "utf-8", "replace")
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code != 429 and e.code < 500:
                break
        except (OSError, EOFError, ValueError) as e:
            last = str(getattr(e, "reason", e)) or type(e).__name__
            if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
                break
        if attempt + 1 < TRIES:
            time.sleep(2 * (attempt + 1))
    raise FetchError(f"{last} from {url[:160]}")


def fetch_json(url, body=None):
    text = fetch(url, body)
    try:
        return json.loads(text)
    except ValueError as e:
        raise FetchError(f"no JSON from {url[:160]}") from e


def text_of(page):
    """A page's readable text. Content hidden in scripts and styles is dropped."""
    page = re.sub(r"(?is)<(script|style|noscript|svg|template)\b.*?</\1\s*>", " ", page)
    page = re.sub(r"(?s)<!--.*?-->", " ", page)
    page = re.sub(r"(?i)</?(p|div|li|br|h[1-6]|tr|section|article)\b[^>]*>", "\n", page)
    page = html.unescape(re.sub(r"(?s)<[^>]+>", " ", page))
    page = re.sub(r"[ \t\r\f\v\xa0]+", " ", page)
    return re.sub(r"\s*\n\s*", "\n", page).strip()
