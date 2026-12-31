"""Canonical URLs, language alternates, structured data and the sitemap."""

import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pages
from list_pages import counterpart
from pages import SITE, internal_path, resolve

LANGUAGES = {"en", "es", "x-default"}
PRODUCT = re.compile(r"(?:/projects|/es/proyectos)/([a-z0-9]+(?:-[a-z0-9]+)*)")
# What the sitemaps hold, and nothing else: the urlset of sitemap-0.xml with its xhtml:link alternates and the
# lastmod of a blog post, and the sitemapindex of an index with its lastmod. A name written without a namespace, as the fixtures write it, is read as the same name.
SITEMAP = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML = "http://www.w3.org/1999/xhtml"
URLSET_NAMES = {(SITEMAP, "urlset"), (SITEMAP, "url"), (SITEMAP, "loc"), (SITEMAP, "lastmod"), (XHTML, "link")}
INDEX_NAMES = {(SITEMAP, "sitemapindex"), (SITEMAP, "sitemap"), (SITEMAP, "loc"), (SITEMAP, "lastmod")}
URLSET_NAMES |= {("", local) for _, local in URLSET_NAMES if local != "link"}
INDEX_NAMES |= {("", local) for _, local in INDEX_NAMES}
LINK_ATTRIBUTES = frozenset({"rel", "hreflang", "href"})
PREDEFINED_ENTITY = re.compile(r"&(?:amp|lt|gt|quot|apos);")
DECLARATION = '<?xml version="1.0" encoding="UTF-8"?>'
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
    own = "es" if page.url == "/es" or page.url.startswith("/es/") else "en"
    # A list page that the other language did not build names no alternate for it.
    missing = counterpart(page.url, "en" if own == "es" else "es")
    expected = {own, "x-default"} if missing and missing not in by_url else LANGUAGES
    if set(other) != expected:
        errors.append(f"{name}: hreflang set is {sorted(other)}")
        return errors + check_data(page, canonical)
    if other[own] != canonical:
        errors.append(f"{name}: hreflang {own} does not point at this page")
    if other["x-default"] != other.get("en", other[own]):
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
        text, problem = pages.read_text(Path(dist), file)
        if problem:
            errors.append(f"{file.name}: {problem}")
            continue
        # The text is judged before any parser sees it, so that no entity is expanded and no instruction is run.
        markup = _markup_findings(file.name, text)
        if markup:
            errors += markup
            continue
        try:
            root = ET.fromstring(text.encode("utf-8"))
        except ET.ParseError:
            errors.append(f"{file.name}: is not well-formed XML")
            continue
        names = INDEX_NAMES if file.name == "sitemap-index.xml" else URLSET_NAMES
        shape, addresses = _shape_findings(file.name, root, names)
        errors += shape
        for url in addresses:
            path = internal_path(url, "/")
            if path is None or resolve(dist, path) is None:
                errors.append(f"{file.name}: {url} is not served")
    return errors


def _markup_findings(name, text):
    """What a sitemap may not hold, judged on its text: a DOCTYPE, an entity, a comment, a CDATA section, any
    instruction but the XML declaration at the start, and any character reference or entity but the five of XML."""
    errors = []
    if re.search(r"<!DOCTYPE", text, re.I):
        errors.append(f"{name}: a DOCTYPE is not allowed")
    if re.search(r"<!ENTITY", text, re.I):
        errors.append(f"{name}: an entity declaration is not allowed")
    if "<!--" in text:
        errors.append(f"{name}: a comment is not allowed")
    if "<![" in text:
        errors.append(f"{name}: a CDATA section is not allowed")
    if re.search(r"<!(?!--|\[|doctype|entity)", text, re.I):
        errors.append(f"{name}: a declaration is not allowed")
    if text.startswith("<?xml") and not text.startswith(DECLARATION):
        errors.append(f"{name}: the XML declaration is not the one of the site")
    elif text.count("<?") != (1 if text.startswith(DECLARATION) else 0):
        errors.append(f"{name}: a processing instruction other than the XML declaration is not allowed")
    if any(not PREDEFINED_ENTITY.match(text, match.start()) for match in re.finditer("&", text)):
        errors.append(f"{name}: an entity reference other than the five of XML is not allowed")
    return list(dict.fromkeys(errors))


def _shape_findings(name, root, names):
    """The elements and attributes that the sitemap holds, its addresses, and the ones that are not this site's."""
    errors, addresses = [], []
    for element in root.iter():
        namespace, local = _split(element.tag)
        if (namespace, local) not in names:
            errors.append(f"{name}: element {_qname(namespace, local)} is not in the list of the site")
            continue
        is_link = (namespace, local) == (XHTML, "link")
        for key, value in element.attrib.items():
            key_namespace, key_local = _split(key)
            if is_link and key_namespace == "" and key_local in LINK_ATTRIBUTES:
                continue
            errors.append(f"{name}: attribute {_qname(key_namespace, key_local)} on <{_qname(namespace, local)}> "
                          "is not in the list of the site")
        if is_link and element.get("rel") not in (None, "alternate"):
            errors.append(f"{name}: rel {element.get('rel')} on <xhtml:link> is not in the list of the site")
        if (namespace, local) in {(SITEMAP, "loc"), ("", "loc")}:
            addresses += _address(name, "<loc>", element.text or "", errors)
        if is_link and element.get("href") is not None:
            addresses += _address(name, "href", element.get("href"), errors)
    return errors, addresses


def _address(name, where, url, errors):
    if is_canonical_location(url):
        return [url]
    errors.append(f"{name}: {where} is not this site's canonical address: {url}")
    return []


def _split(tag):
    if tag.startswith("{"):
        namespace, local = tag[1:].split("}", 1)
        return namespace, local
    return "", tag


def _qname(namespace, local):
    if namespace == XHTML:
        return f"xhtml:{local}"
    if namespace == SITEMAP or namespace == "":
        return local
    return f"{{{namespace}}}{local}"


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
