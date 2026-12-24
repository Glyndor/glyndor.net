"""Read a built site the way the static host serves it."""

import os
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

SITE = "https://glyndor.net"
SITE_HOST = urlsplit(SITE).netloc


class _Tags(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.blocks = []
        self.startend = []
        self._open = None

    def handle_starttag(self, tag, attrs):
        values = {name: value or "" for name, value in attrs}
        self.tags.append((tag, values))
        if tag in ("script", "style"):
            self._open = [tag, values, ""]

    def handle_startendtag(self, tag, attrs):
        self.startend.append(tag)
        super().handle_startendtag(tag, attrs)

    def handle_endtag(self, tag):
        if self._open and self._open[0] == tag:
            self.blocks.append(tuple(self._open))
            self._open = None

    def handle_data(self, data):
        if self._open:
            self._open[2] += data


class Page:
    """One built HTML file: its tags in order and its script and style blocks."""

    def __init__(self, name, text):
        parser = _Tags()
        parser.feed(text)
        parser.close()
        self.name = name
        self.text = text
        self.url = url_of(name)
        self.base = base_of(name)
        self.tags = parser.tags
        self.blocks = parser.blocks
        self.startend = list(parser.startend)

    def find(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


def url_of(name):
    """The path a built file is served at: es/index.html is /es."""
    path = "/" + name.removesuffix(".html")
    path = path.removesuffix("/index")
    return path or "/"


def base_of(name):
    """The address a relative reference resolves against: the directory of the page.

    The browser resolves against the address the page is served at, so
    es/index.html resolves in /es/ and es/page.html in /es/.
    """
    if name == "index.html" or name.endswith("/index.html"):
        return "/" + name.removesuffix("index.html")
    return "/" + name


class Loaded(list):
    """The built pages, and one finding for each .html file that was not read as a page."""

    def __init__(self, built=(), unreadable=()):
        super().__init__(built)
        self.unreadable = list(unreadable)


def read_text(root, path):
    """The text of a built file, or the reason it cannot be read as one."""
    if not _inside(root, path):
        return None, "a link that leaves the built folder"
    try:
        return path.read_text(encoding="utf-8"), None
    except UnicodeDecodeError:
        return None, "not valid UTF-8"
    except OSError:
        return None, "could not be read"


def load(dist):
    """The built pages, and the findings for the files that could not be read as pages."""
    root = Path(dist)
    built = []
    unreadable = []
    for path in sorted(root.rglob("*.html")):
        name = path.relative_to(root).as_posix()
        text, problem = read_text(root, path)
        if problem:
            unreadable.append(f"{name}: {problem}")
        else:
            built.append(Page(name, text))
    return Loaded(built, unreadable)


def _inside(root, candidate):
    """True when the real location of candidate is the folder or lies below it."""
    real_root = os.path.realpath(root)
    real = os.path.realpath(candidate)
    return real == real_root or real.startswith(real_root + os.sep)


def resolve(dist, path):
    """The file served for a URL path without a redirect, or None.

    Follows the host's auto-trailing-slash handling: /a is a.html, /a/ is
    a/index.html, and a path that names an .html file is redirected.
    A path that leaves the built folder, or whose real location does, is
    not served.
    """
    root = Path(dist)
    relative = unquote(path).lstrip("/")
    if "\0" in relative or "\\" in relative:
        return None
    if relative == "" or relative.endswith("/"):
        candidates = [root / relative / "index.html"]
    elif relative.endswith(".html"):
        candidates = []
    else:
        candidates = [root / relative, root / (relative + ".html")]
    for candidate in candidates:
        found = Path(os.path.normpath(candidate))
        try:
            if found.is_file() and _inside(root, found):
                return found
        except (OSError, ValueError):
            continue
    return None


DEFAULT_PORTS = {"https": 443, "http": 80}


def own_host(reference):
    """True when a reference names this site's host on its default port.

    A reference without a scheme (`//host/path`) is taken as https, as the
    site is served over https. A host is compared without regard to case.
    """
    parts = urlsplit(reference)
    scheme = parts.scheme or "https"
    if scheme not in DEFAULT_PORTS or parts.hostname != SITE_HOST:
        return False
    try:
        port = parts.port
    except ValueError:
        return False
    return port in (None, DEFAULT_PORTS[scheme])


def internal_path(reference, page_url):
    """The path of a reference into this site, or None when it leaves it."""
    if not reference or reference.startswith("#"):
        return None
    parts = urlsplit(reference)
    if parts.scheme or parts.netloc:
        return (parts.path or "/") if own_host(reference) else None
    return urlsplit(urljoin(SITE + page_url, reference)).path
