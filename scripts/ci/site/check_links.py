"""Every reference into the site is served directly: no 404 and no redirect.

An install command (a curl or wget line) that fetches from a Glyndor host must name an
address the site serves: a file of the built site, a redirect the zone has, or a package
host's install script or key.
"""

import re
from html import unescape
from urllib.parse import urlsplit

from pages import internal_path, own_host, resolve

# The text of an install command in the page source; it stops at a tag or a quote.
INSTALL_COMMAND = re.compile(r"\b(?:curl|wget)\b[^<>\"]*")
URL = re.compile(r"[a-z][a-z0-9+.-]*://[^\s'\"|;&<>()`]+", re.IGNORECASE)
PACKAGE_HOSTS = ("apt.glyndor.net", "rpm.glyndor.net", "pacman.glyndor.net")
INSTALL_PATH = re.compile(r"/install/[a-z0-9-]+")
KEY_PATHS = (
    "/glyndor-archive-keyring.deb",
    "/glyndor-archive-keyring.deb.asc",
    "/glyndor-rpm-key.asc",
    "/glyndor-pacman-key.asc",
)
REDIRECT_PATH = re.compile(r"/[a-z0-9-]+/install/(?:unix|windows|apt)")

ATTRIBUTES = {
    "a": "href",
    "area": "href",
    "link": "href",
    "img": "src",
    "script": "src",
    "source": "src",
    "iframe": "src",
    "video": "src",
    "audio": "src",
    "track": "src",
    "embed": "src",
    "object": "data",
}
IMAGE_META = (
    "og:image",
    "og:image:url",
    "og:image:secure_url",
    "twitter:image",
    "twitter:image:src",
)


# References written as SVG or XLink attributes, which the table above does not hold.
EXTRA_ATTRIBUTES = {"use": ("href", "xlink:href"), "image": ("href", "xlink:href"), "a": ("xlink:href",)}


def references(page):
    for tag, attrs in page.tags:
        attribute = ATTRIBUTES.get(tag)
        if attribute and attribute in attrs:
            yield attrs[attribute]
        for extra in EXTRA_ATTRIBUTES.get(tag, ()):
            if extra in attrs:
                yield attrs[extra]
        if tag == "video" and "poster" in attrs:
            yield attrs["poster"]
        if "srcset" in attrs:
            for candidate in attrs["srcset"].split(","):
                if candidate.split():
                    yield candidate.split()[0]
        if tag == "meta" and (attrs.get("property") or attrs.get("name")) in IMAGE_META:
            yield attrs.get("content", "")


def over_http(reference):
    """A link to this site written with http://, which the host answers with a redirect."""
    return urlsplit(reference).scheme == "http" and own_host(reference)


def problem(dist, page, reference):
    """The finding for one reference of a page, or None when it is served directly."""
    try:
        if over_http(reference):
            return f"{page.name}: link to the site over http {reference}"
        path = internal_path(reference, page.base)
        if path is not None and resolve(dist, path) is None:
            return f"{page.name}: broken link {reference}"
    except ValueError:
        # A reference urlsplit cannot read (for example an unclosed IPv6 host)
        # is one the host cannot serve, so it is reported like a broken link.
        return f"{page.name}: broken link {reference}"
    return None


def _is_glyndor(host):
    return host == "glyndor.net" or host.endswith(".glyndor.net")


def _served_install(dist, parts):
    """True when an https address of a Glyndor host is one an install command may fetch."""
    netloc = parts.netloc.lower()
    if netloc == "glyndor.net":
        return resolve(dist, parts.path) is not None or REDIRECT_PATH.fullmatch(parts.path) is not None
    if netloc in PACKAGE_HOSTS:
        return INSTALL_PATH.fullmatch(parts.path) is not None or parts.path in KEY_PATHS
    return False


def install_problem(dist, page, url):
    """The finding for one address of an install command, or None when it is served."""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
    except ValueError:
        return f"{page.name}: install command to an address the site does not serve {url}"
    if not _is_glyndor(host):
        return None
    if parts.scheme == "http":
        return f"{page.name}: install command over http {url}"
    if parts.scheme != "https" or not _served_install(dist, parts):
        return f"{page.name}: install command to an address the site does not serve {url}"
    return None


def install_urls(page):
    """The distinct addresses named by the install commands of a page, in order."""
    urls = []
    for match in INSTALL_COMMAND.finditer(page.text):
        urls.extend(URL.findall(unescape(match.group(0))))
    return list(dict.fromkeys(urls))


def check(dist, built):
    # Files that cannot be read as pages never reach `built`; this check runs on
    # every run, so it reports them here.
    errors = list(built.unreadable)
    for page in built:
        for reference in references(page):
            finding = problem(dist, page, reference)
            if finding:
                errors.append(finding)
        for url in install_urls(page):
            finding = install_problem(dist, page, url)
            if finding:
                errors.append(finding)
    return errors
