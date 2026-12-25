"""Wait for the deployed home page to answer and to be this build.

Usage: python3 -I -B scripts/ci/site/check_deployed.py https://example.org dist COMMIT
The served home page must be the built dist/index.html, byte for byte: every
page of a build links the same hashed stylesheet, so a link proves nothing.
The served /build.json must also name COMMIT, the 40 lower-case hex characters
of the commit that was built. It is read with ?c=COMMIT, which makes the request
distinct for each commit. No Cache-Control rule of the repository gives the marker
a lifetime; the policy test holds that. The check does not rely on it: an older
build's marker names another commit, so a stale answer fails. A build that changes
no page keeps its home page, so the home page alone does not prove the build;
both must hold.

Bound: the whole wait ends within 230 seconds of its start, whatever the server
does. Each attempt runs in a worker thread that is abandoned when the deadline
passes, so a server that trickles headers or body cannot hold the wait longer.
Each request also has a 10 second socket timeout, the body is read in 64 KiB
pieces, and an answer over 2 MiB is a failed attempt. There are at most 12
attempts, 10 seconds apart.
Bases: https:// only, or http://127.0.0.1:<port> for the tests. A base with
user info, another scheme, no host or port 0 is refused before any request,
with exit 2.
Redirects are followed only within the same scheme, host and effective port (the default
port counts, and a trailing dot on the host does not change it). A redirect to another host,
on the home page or on the marker, ends the wait at once, with exit 1; so does a redirect whose
address cannot be read.
Exit status: 0 when this build answers, 1 otherwise, 2 for a refused base, a
commit that is not 40 lower-case hex characters, or a wrong number of arguments.
"""

import hashlib
import http.client
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlsplit

AGENT = "glyndor-deploy-check"
BASE_RULE = "the base must be https://, or http://127.0.0.1:<port> for tests"
USAGE = "usage: python3 -I -B scripts/ci/site/check_deployed.py BASE_URL DIST COMMIT"
COMMIT = re.compile(r"[0-9a-f]{40}")
DEADLINE = 230
CAP = 2 * 1024 * 1024
CHUNK = 64 * 1024


class RedirectRefused(Exception):
    """A redirect that is not followed: the wait ends at once."""


class CrossHost(RedirectRefused):
    """A redirect to a host other than the one asked for."""

    def __init__(self, host):
        super().__init__(host)
        self.host = host


class UnreadableRedirect(RedirectRefused):
    """A redirect whose address cannot be read."""


class TooLarge(Exception):
    """An answer longer than the cap."""


class DeadlineReached(Exception):
    """The deadline passed while an attempt was still running."""


DEFAULT_PORTS = {"https": 443, "http": 80}


def origin(url):
    """The scheme, the host without a trailing dot, and the effective port of a URL. ValueError when the URL
    cannot be read."""
    parts = urlsplit(url)
    return parts.scheme, (parts.hostname or "").rstrip("."), parts.port or DEFAULT_PORTS.get(parts.scheme)


class SameHostRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to the same scheme, host and effective port as the request."""

    def redirect_request(self, request, fp, code, message, headers, newurl):
        try:
            before = origin(request.full_url)
            target = urljoin(request.full_url, newurl)
            after = origin(target)
        except ValueError as error:
            fp.close()
            raise UnreadableRedirect() from error
        if after != before:
            fp.close()
            # Only the host and port are named: user info, path and query stay out.
            raise CrossHost(urlsplit(target).netloc.rpartition("@")[2])
        return super().redirect_request(request, fp, code, message, headers, newurl)

    def http_error_302(self, req, fp, code, msg, headers):
        # urllib parses the Location before redirect_request runs; an unreadable one ends here.
        try:
            urlsplit(headers.get("location") or headers.get("uri") or "")
        except ValueError as error:
            fp.close()
            raise UnreadableRedirect() from error
        return super().http_error_302(req, fp, code, msg, headers)

    http_error_301 = http_error_303 = http_error_307 = http_error_308 = http_error_302


OPENER = urllib.request.build_opener(SameHostRedirects)


def base_problem(url):
    """Why the base URL must be refused, or None when it may be used."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return BASE_RULE
    if "@" in parts.netloc:
        return "the base must not carry user info"
    if port == 0:
        return "the base must not use the port 0"
    if parts.scheme == "https" and parts.hostname:
        return None
    if parts.scheme == "http" and parts.hostname == "127.0.0.1" and port:
        return None
    return BASE_RULE


def read_body(response, cap, chunk):
    body = bytearray()
    while True:
        # read1 returns as soon as some bytes arrive, so a trickle is seen piece by piece.
        piece = response.read1(chunk)
        if not piece:
            return bytes(body)
        body += piece
        if len(body) > cap:
            raise TooLarge()


def fetch(url, cap, chunk):
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with OPENER.open(request, timeout=10) as response:
        return response.status, read_body(response, cap, chunk)


def fetch_within(url, seconds, cap, chunk):
    """Run fetch in a worker thread that is given up after seconds."""
    outcome = {}

    def run():
        try:
            outcome["result"] = fetch(url, cap, chunk)
        except Exception as error:
            outcome["error"] = error

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        raise DeadlineReached()
    if "error" in outcome:
        raise outcome["error"]
    return outcome["result"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def shown(value):
    """The first 60 characters of value, with control characters shown escaped."""
    head = "".join(ch if ch.isprintable() else ch.encode("unicode_escape").decode("ascii") for ch in value[:60])
    return head + "..." if len(value) > 60 else head


def marker_commit(url, seconds, cap, chunk):
    """The commit the build marker the site serves names, or None when it names none."""
    try:
        status, body = fetch_within(url, seconds, cap, chunk)
        marker = json.loads(body.decode("utf-8"))
    except RedirectRefused:
        raise
    except Exception:
        return None
    if status != 200 or not isinstance(marker, dict) or not isinstance(marker.get("commit"), str):
        return None
    return marker["commit"]


def wait(url, built, commit="", attempts=12, pause=10, deadline=DEADLINE, cap=CAP, chunk=CHUNK):
    end = time.monotonic() + deadline
    built_digest = digest(built)
    for attempt in range(1, attempts + 1):
        remaining = end - time.monotonic()
        if remaining <= 0:
            print(f"deadline of {deadline} seconds reached before this build answered")
            return False
        try:
            status, body = fetch_within(url, remaining, cap, chunk)
            served_digest = digest(body)
            if status == 200 and served_digest == built_digest:
                named = marker_commit(url + "build.json?c=" + commit, end - time.monotonic(), cap, chunk) if commit else commit
                if named != commit:
                    # The served commit is shown escaped and cut, as a refused argument is.
                    named_text = f"commit {shown(named)}" if named is not None else "no commit"
                    print(f"attempt {attempt}: the home page answers, but the build marker is not this build: it names {named_text}, built {commit}")
                else:
                    print(f"{url} answers with this build (attempt {attempt})")
                    return True
            elif status == 200:
                print(f"attempt {attempt}: not this build: served {served_digest[:12]}, built {built_digest[:12]}")
            else:
                print(f"attempt {attempt}: status {status}, this build is not served yet")
        except CrossHost as error:
            print(f"redirect to another host refused: {error.host}")
            return False
        except UnreadableRedirect:
            print("redirect to an address that cannot be read refused")
            return False
        except DeadlineReached:
            print(f"deadline of {deadline} seconds reached before this build answered")
            return False
        except TooLarge:
            print(f"attempt {attempt}: the answer is over {cap} bytes")
        except (urllib.error.URLError, http.client.HTTPException, OSError) as error:
            print(f"attempt {attempt}: {error}")
            if isinstance(error, urllib.error.HTTPError):
                error.close()
        if attempt < attempts:
            time.sleep(max(0, min(pause, end - time.monotonic())))
    return False


def main(arguments):
    if len(arguments) != 3:
        print(USAGE, file=sys.stderr)
        return 2
    url, dist, commit = arguments
    if not COMMIT.fullmatch(commit):
        print(f'refused: the commit "{shown(commit)}" must be 40 lower-case hex characters')
        return 2
    problem = base_problem(url)
    if problem:
        print(f"refused: {problem}")
        return 2
    index = Path(dist, "index.html")
    if not index.is_file():
        print("dist has no built home page")
        return 1
    if not Path(dist, "build.json").is_file():
        print("dist has no build marker")
        return 1
    return 0 if wait(url.rstrip("/") + "/", index.read_bytes(), commit) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
