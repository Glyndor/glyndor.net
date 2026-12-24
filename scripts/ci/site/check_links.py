"""Every reference into the site is served directly: no 404 and no redirect."""

from urllib.parse import urlsplit

from pages import internal_path, own_host, resolve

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


def check(dist, built):
    # Files that cannot be read as pages never reach `built`; this check runs on
    # every run, so it reports them here.
    errors = list(built.unreadable)
    for page in built:
        for reference in references(page):
            finding = problem(dist, page, reference)
            if finding:
                errors.append(finding)
    return errors
