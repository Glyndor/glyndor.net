"""The closed lists below are the markup a built page may use; an element, attribute, meta name or link
relation outside them is refused. To allow one, add its name here in the change that uses it, after the
other checks know how to read it.
"""

import re

# The elements the site uses today, and the plain text elements a post may need. style is not one of them.
ELEMENTS = frozenset(
    """
    a article body button code dd details div dl dt footer h1 h2 head header html img li link main meta
    nav p path pre rect script section span strong summary svg table tbody td th thead title tr ul
    h3 h4 ol em b i blockquote br hr kbd time figure figcaption small sup sub del ins caption noscript
    """.split()
)
# The attributes any element may carry. Every aria-* name made of lower case letters is allowed too.
ANY = frozenset({"id", "class", "lang", "dir", "hidden", "title", "tabindex", "role"})
ARIA = re.compile(r"aria-[a-z]+")
SVG = frozenset(
    {
        "viewbox",
        "width",
        "height",
        "fill",
        "stroke",
        "stroke-width",
        "stroke-linecap",
        "stroke-linejoin",
        "d",
        "x",
        "y",
        "rx",
    }
)
CELL = frozenset({"colspan", "rowspan", "scope"})
# The attributes of each element beyond ANY. data-* names sit on the one element that carries them.
ATTRIBUTES = {
    "a": {"href", "hreflang", "rel", "target"},
    "button": {"type", "data-chart-tab", "data-copy", "data-install-tab", "data-section-tab"},
    "details": {"data-language-menu"},
    "img": {"src", "alt", "width", "height", "sizes", "srcset", "loading", "decoding", "fetchpriority"},
    "link": {"rel", "href", "hreflang", "type", "sizes", "crossorigin", "as", "media"},
    "meta": {"charset", "name", "content", "property", "http-equiv"},
    "ol": {"start"},
    "path": SVG,
    "rect": SVG,
    "script": {"src", "type", "defer", "integrity", "crossorigin", "data-cf-beacon"},
    "span": {"data-phrases"},
    "svg": SVG,
    "td": CELL,
    "th": CELL,
    "time": {"datetime"},
}
# The values that are allowed where a value is listed. A relation is one token of a rel value.
LINK_RELS = frozenset({"alternate", "apple-touch-icon", "canonical", "icon", "stylesheet"})
ANCHOR_RELS = frozenset({"noopener", "noreferrer", "nofollow"})
ANCHOR_TARGETS = frozenset({"_blank"})
META_NAMES = frozenset(
    {
        "viewport",
        "theme-color",
        "robots",
        "generator",
        "description",
        "twitter:card",
        "twitter:title",
        "twitter:description",
        "twitter:image",
    }
)
META_PROPERTIES = frozenset(
    {
        "og:locale",
        "og:locale:alternate",
        "og:title",
        "og:description",
        "og:type",
        "og:site_name",
        "og:image",
        "og:image:width",
        "og:image:height",
        "og:image:alt",
        "og:url",
    }
)
HTTP_EQUIV = frozenset({"content-security-policy"})

# Patterns over the raw text, for what the reader does not see: comments, scripts and start tags.
COMMENT = re.compile(r"<!--.*?-->", re.S)
BLOCK = re.compile(r"<(script|style)\b.*?</\1\b[^>]*>", re.I | re.S)
START_TAG = re.compile(r"<([A-Za-z][^\s/>]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>")
# The one camel-case attribute the site uses: an svg carries viewBox, which the html parser reads in any case.
SVG_CASE = ("svg", "viewBox")


def check(dist, built):
    """One finding for each kind of markup, and each raw form, that a page uses outside the lists."""
    errors = []
    for page in built:
        messages = _list_findings(page) + _raw_findings(page)
        errors.extend(f"{page.name}: {message}" for message in dict.fromkeys(messages))
    return errors


def _list_findings(page):
    messages = []
    for tag, attrs in page.tags:
        if tag not in ELEMENTS:
            messages.append(f"element <{tag}> is not in the list of the site")
        for name in attrs:
            if not _allowed(tag, name):
                messages.append(f"attribute {name} on <{tag}> is not in the list of the site")
        messages.extend(_value_findings(tag, attrs))
    return messages


def _allowed(tag, name):
    return name in ANY or ARIA.fullmatch(name) is not None or name in ATTRIBUTES.get(tag, ())


def _value_findings(tag, attrs):
    messages = []
    if tag == "a":
        if "target" in attrs and attrs["target"] not in ANCHOR_TARGETS:
            messages.append(f'target "{attrs["target"]}" on <a> is not in the list of the site')
        messages.extend(_relations(attrs, "a", ANCHOR_RELS))
    if tag == "link":
        messages.extend(_relations(attrs, "link", LINK_RELS))
    if tag == "meta":
        for name, allowed in (("name", META_NAMES), ("property", META_PROPERTIES), ("http-equiv", HTTP_EQUIV)):
            if name in attrs and attrs[name] not in allowed:
                messages.append(f'meta {name} "{attrs[name]}" is not in the list of the site')
    return messages


def _relations(attrs, tag, allowed):
    if "rel" not in attrs:
        return []
    tokens = [token for token in re.split(r"[ \t\n\f\r]+", attrs["rel"]) if token]
    return [f'rel "{token}" on <{tag}> is not in the list of the site' for token in tokens if token not in allowed]


def _raw_findings(page):
    messages = []
    text = page.text
    if "<![" in text:
        messages.append("markup declaration <![ is not allowed")
    if "<?" in text:
        messages.append("processing instruction <? is not allowed")
    if "--!>" in text:
        messages.append("comment closed by --!> is not allowed")
    if "<!-->" in text:
        messages.append("comment opened by <!--> is not allowed")
    if "<!--->" in text:
        messages.append("comment opened by <!---> is not allowed")
    messages.extend(_case_findings(page.text))
    return messages


def _case_findings(text):
    """Names written in upper case: the reader lower-cases them, so they are read from the raw text."""
    text = BLOCK.sub(" ", COMMENT.sub(" ", text))
    messages = []
    for match in START_TAG.finditer(text):
        tag, rest = match.group(1), match.group(2)
        if tag != tag.lower():
            messages.append(f"element <{tag}> is not in lower case")
        for name in _attribute_names(rest):
            if name != name.lower() and (tag.lower(), name) != SVG_CASE:
                messages.append(f"attribute {name} on <{tag}> is not in lower case")
    return messages


def _attribute_names(rest):
    """The attribute names of one start tag, with quoted and unquoted values taken out."""
    bare = re.sub(r"\"[^\"]*\"|'[^']*'", '""', rest)
    bare = re.sub(r"=\s*[^\s\"'>]+", '=""', bare)
    return re.findall(r"[^\s\"'>/=]+", bare)
