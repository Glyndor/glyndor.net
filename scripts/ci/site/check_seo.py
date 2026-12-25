"""Canonical URLs, language alternates, structured data and the sitemap."""

import json
import re
from collections import Counter
from pathlib import Path

from pages import SITE, internal_path, resolve

LANGUAGES = {"en", "es", "x-default"}
PRODUCT = re.compile(r"(?:/projects|/es/proyectos)/([a-z0-9]+(?:-[a-z0-9]+)*)")
SITEMAP_URL = re.compile(r'<loc>([^<]*)</loc>|href="([^"]*)"')
ROBOT_NAMES = frozenset(("robots", "googlebot", "bingbot", "googlebot-news", "slurp", "duckduckbot"))
NOT_INDEXED = frozenset(("noindex", "none"))


def links(page, rel):
    return [a for a in page.find("link") if a.get("rel") == rel]


def meta(page, key):
    return [a.get("content", "") for a in page.find("meta") if key in (a.get("name"), a.get("property"))]


def alternates(page):
    return {a["hreflang"]: a.get("href", "") for a in links(page, "alternate") if "hreflang" in a}


def blocking_robots(page):
    """The names of the robots <meta> tags whose content asks search engines not to index the page.

    A name counts when it is robots, one of the main crawlers, or any name ending in "bot". The content
    is split on commas and spaces and compared without case.
    """
    found = []
    for attrs in page.find("meta"):
        name = (attrs.get("name") or "").lower()
        if name in ROBOT_NAMES or name.endswith("bot"):
            tokens = set(re.split(r"[\s,]+", (attrs.get("content") or "").lower()))
            if tokens & NOT_INDEXED:
                found.append(name)
    return found


def is_canonical_location(url):
    """Whether a <loc> is this site's own https address, with a path and no query or fragment."""
    if not url.startswith(SITE):
        return False
    rest = url[len(SITE):]
    return (rest == "" or rest.startswith("/")) and "?" not in rest and "#" not in rest


def repeated_hreflang(page):
    """One finding for each hreflang, compared without case, that more than one alternate link gives."""
    counts = Counter(a["hreflang"].lower() for a in links(page, "alternate") if "hreflang" in a)
    return [
        f"{page.name}: more than one alternate for hreflang {language}"
        for language, count in counts.items()
        if count > 1
    ]


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def objects(text):
    """The objects of a JSON-LD block: the block, each item of a top-level array, and each item of their @graph arrays.

    Text that is not JSON yields nothing; check_data reports it.
    """
    try:
        value = json.loads(text)
    except (ValueError, RecursionError):
        return []
    found = []
    for item in value if isinstance(value, list) else [value]:
        if not isinstance(item, dict):
            continue
        found.append(item)
        graph = item.get("@graph")
        if isinstance(graph, list):
            found += [node for node in graph if isinstance(node, dict)]
    return found


def check_data(page, canonical):
    errors = []
    for tag, attrs, text in page.blocks:
        if tag != "script" or attrs.get("type") != "application/ld+json":
            continue
        try:
            value = json.loads(text)
        except (ValueError, RecursionError):
            value = None
        if not isinstance(value, (dict, list)):
            errors.append(f"{page.name}: structured data is not valid JSON")
            continue
        for item in strings(value):
            if item.startswith(SITE) and ".html" in item:
                errors.append(f"{page.name}: structured data URL {item}")
        for data in objects(text):
            if data.get("@type") in ("SoftwareApplication", "BlogPosting") and data.get("url") != canonical:
                errors.append(f"{page.name}: structured data url is not the canonical URL")
    return errors


def check_page(page, by_url):
    name = page.name
    canonical = SITE + page.url
    errors = []
    found = [a.get("href") for a in links(page, "canonical")]
    if found != [canonical]:
        errors.append(f"{name}: canonical is {found}, expected {canonical}")
    if meta(page, "og:url") != [canonical]:
        errors.append(f"{name}: og:url is not the canonical URL")
    errors += repeated_hreflang(page)
    other = alternates(page)
    if set(other) != LANGUAGES:
        errors.append(f"{name}: hreflang set is {sorted(other)}")
        return errors + check_data(page, canonical)
    own = "es" if page.url == "/es" or page.url.startswith("/es/") else "en"
    if other[own] != canonical:
        errors.append(f"{name}: hreflang {own} does not point at this page")
    if other["x-default"] != other["en"]:
        errors.append(f"{name}: x-default is not the English page")
    for language, href in other.items():
        target = by_url.get(internal_path(href, page.url))
        if target is None:
            errors.append(f"{name}: hreflang {language} target {href} does not exist")
        elif alternates(target) != other:
            errors.append(f"{name}: hreflang {language} target {href} does not link back")
    product = PRODUCT.fullmatch(page.url)
    if product:
        images = meta(page, "og:image")
        if not images or not images[0].rsplit("/", 1)[-1].startswith(product.group(1) + "."):
            errors.append(f"{name}: og:image is not the product banner")
    return errors + check_data(page, canonical)


def check_sitemap(dist):
    errors = []
    files = sorted(Path(dist).glob("sitemap-*.xml"))
    if not files:
        return ["sitemap: no sitemap was built"]
    for file in files:
        try:
            text = file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"{file.name}: not valid UTF-8")
            continue
        for found in SITEMAP_URL.finditer(text):
            location, href = found.groups()
            if location is not None and not is_canonical_location(location):
                errors.append(f"{file.name}: <loc> is not this site's canonical address: {location}")
                continue
            url = location if location is not None else href
            path = internal_path(url, "/")
            if path is None or resolve(dist, path) is None:
                errors.append(f"{file.name}: {url} is not served")
    return errors


def check(dist, built):
    by_url = {page.url: page for page in built}
    errors = []
    for required in ("404.html", "es/404.html"):
        if required not in {page.name for page in built}:
            errors.append(f"{required}: missing")
    for page in built:
        if page.name.rsplit("/", 1)[-1] == "404.html":
            if meta(page, "robots") != ["noindex"] or links(page, "canonical"):
                errors.append(f"{page.name}: must be noindex and have no canonical")
        else:
            errors += [f"{page.name}: must not be noindex (meta name {name})" for name in blocking_robots(page)]
            errors += check_page(page, by_url)
    return errors + check_sitemap(dist)
