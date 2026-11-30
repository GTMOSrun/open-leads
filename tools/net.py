"""Fetching, with the standard library only. Public web addresses, GET or a JSON POST, robots.txt obeyed."""
import html
import http.client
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
import zlib

AGENT = "Mozilla/5.0 (compatible; open-leads/1.0; +https://github.com/GTMOSrun/open-leads)"
NAME = "open-leads"
MAX_BYTES = 8_000_000
MAX_URL = 500
TRIES = 3
PAUSE = 0.5
NEVER = re.compile(r"(^|\.)(linkedin\.com|lnkd\.in)$")


class FetchError(Exception):
    """`gone` means the page or site does not exist, as opposed to one that would not answer us."""

    def __init__(self, message, gone=False):
        super().__init__(message)
        self.gone = gone


def guard(url):
    """Refuse anything that is not a public http(s) address: pages we read can contain hostile links."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
        raise FetchError(f"not a web address: {url[:120]}", gone=True)
    if NEVER.search(parts.hostname.lower().rstrip(".")):
        raise FetchError(f"open-leads does not read {parts.hostname}")
    try:
        found = socket.getaddrinfo(parts.hostname, None)
    except (OSError, UnicodeError) as e:
        raise FetchError(f"cannot find {parts.hostname}", gone=True) from e
    for row in found:
        if not ipaddress.ip_address(row[4][0].split("%")[0]).is_global:
            raise FetchError(f"{parts.hostname} is not a public address")


class _Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        guard(newurl)
        if getattr(req, "robots", False):
            obey_robots(newurl)
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.add_header("User-Agent", _headers(newurl)["User-Agent"])  # the SEC contact stays with the SEC
            new.robots = getattr(req, "robots", False)
        return new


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


def allowed(rules, path):
    """RFC 9309: the group naming us, else the * group. The longest matching rule wins, and a tie allows."""
    groups, agents, fresh = {}, [], True
    for line in rules.splitlines():
        key, _, value = line.partition("#")[0].partition(":")
        key, value = key.strip().lower(), value.strip()
        if key == "user-agent":
            agents = [value.lower()] if fresh else agents + [value.lower()]
            fresh = False
            groups.setdefault(value.lower(), [])
        elif key in ("allow", "disallow"):
            fresh = True
            for agent in agents:
                groups[agent].append((key, value))
    best = (0, True)
    for key, value in groups.get(NAME, groups.get("*", [])):
        pattern = re.escape(value).replace(r"\*", ".*")
        pattern = pattern[:-2] + "$" if pattern.endswith(r"\$") else pattern
        if value and re.match(pattern, path):
            best = max(best, (len(value), key == "allow"))
    return best[1]


_robots, _last = {}, {}


def _wait(url):
    """A pause between requests to one host."""
    host = urllib.parse.urlsplit(url).hostname
    time.sleep(max(0, _last.get(host, 0) + PAUSE - time.monotonic()))
    _last[host] = time.monotonic()


def obey_robots(url):
    parts = urllib.parse.urlsplit(url)
    root = f"{parts.scheme}://{parts.netloc}"
    if root not in _robots:
        try:
            _wait(url)
            with _open(urllib.request.Request(root + "/robots.txt", headers=_headers(url)), timeout=10) as r:
                _robots[root] = _text(r)
        except urllib.error.HTTPError as e:
            _robots[root] = "" if e.code < 500 else "User-agent: *\nDisallow: /"
        except (OSError, EOFError, ValueError, zlib.error, http.client.HTTPException) as e:
            raise FetchError(f"no answer from {parts.hostname}") from e
    if not allowed(_robots[root], (parts.path or "/") + (f"?{parts.query}" if parts.query else "")):
        raise FetchError(f"robots.txt at {parts.hostname} says no")


def _text(r):
    raw = r.read(MAX_BYTES)
    if r.headers.get("Content-Encoding") == "gzip":
        raw = zlib.decompressobj(31).decompress(raw, MAX_BYTES)  # bounded, so a small file cannot fill memory
    return raw.decode(r.headers.get_content_charset() or "utf-8", "replace")


def fetch(url, body=None, timeout=25, robots=True):
    """The response text. Retries a rate limit or a server error; never hides a failure. Pages obey robots.txt;
    the documented public APIs in sources.py are called as APIs."""
    if robots and len(url) > MAX_URL:
        raise FetchError("that address is too long")
    guard(url)
    if robots:
        obey_robots(url)
    headers = _headers(url)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    last = ""
    for attempt in range(TRIES):
        try:
            _wait(url)
            request = urllib.request.Request(url, data=data, headers=headers)
            request.robots = robots
            with _open(request, timeout=timeout) as r:
                return _text(r)
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (404, 410):
                raise FetchError(f"{last} from {url[:160]}", gone=True) from e
            if e.code != 429 and e.code < 500:
                break
        except (OSError, EOFError, ValueError, zlib.error, http.client.HTTPException) as e:
            last = str(getattr(e, "reason", e)) or type(e).__name__
            if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
                break
        if attempt + 1 < TRIES:
            time.sleep(2 * (attempt + 1))
    raise FetchError(f"{last} from {url[:160]}")


def fetch_json(url, body=None):
    text = fetch(url, body, robots=False)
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


def dates_of(page):
    """Dates a page states in its markup (<time>, article metadata, JSON-LD), which text_of drops."""
    return " ".join(re.findall(r'(?:datetime|content|"date\w*"|"uploadDate")\s*[=:]\s*"(\d{4}-\d{2}-\d{2})', page))
