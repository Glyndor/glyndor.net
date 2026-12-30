"""The closed lists below are the markup a built page may use; an element, attribute, meta name or link
relation outside them is refused. To allow one, add its name here in the change that uses it, after the
other checks know how to read it.
"""

import re
from collections import namedtuple

# The elements the site uses today, and the plain text elements a post may need. style and noscript are not
# among them: a browser reads their content as raw text, which the reader does not.
ELEMENTS = frozenset(
    """
    a article body button code dd details div dl dt footer h1 h2 head header html img li link main meta
    nav p path pre rect script section span strong summary svg table tbody td th thead title tr ul
    fieldset legend label input
    h3 h4 ol em b i blockquote br wbr hr kbd time figure figcaption small sup sub del ins caption
    """.split()
)
# The only elements an svg may hold: a browser reads the content of any other one in foreign content.
SVG_CHILDREN = frozenset({"path", "rect"})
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
    "details": {"data-language-menu", "open"},
    "div": {"data-program"},
    "input": {"type", "name", "value", "checked"},
    "label": {"for"},
    "img": {"src", "alt", "width", "height", "sizes", "srcset", "loading", "decoding", "fetchpriority"},
    "link": {"rel", "href", "hreflang", "type", "sizes", "crossorigin", "as", "media"},
    "meta": {"charset", "name", "content", "property", "http-equiv"},
    "ol": {"start"},
    "p": {"data-copied", "data-copy-failed", "data-program"},
    "path": SVG,
    "rect": SVG,
    "script": {"src", "type", "defer", "integrity", "crossorigin", "data-cf-beacon"},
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
# The content of the meta names whose value the site fixes. A viewport that is not the one the site
# uses can fix the width of the page or take the zoom away from the reader.
META_CONTENT = {
    "viewport": "width=device-width, initial-scale=1",
}

# One scanner over the raw text, read from left to right as a browser reads it: at each position the first
# alternative that matches takes the piece. A comment runs to its first --> or --!> (or to the end), and
# <!--> and <!---> are complete comments of their own. A script or
# style element runs to its end tag, with its body. A start or end tag runs to its >, and a quoted value is
# consumed whole, as a browser reads it, so a < or a comment opener inside it is part of the tag. A stray < and
# any other text are pieces of their own.
PIECE = re.compile(
    r"(?P<comment><!--(?:-?>)|<!--.*?(?:-->|--!>|\Z))"
    r"|(?P<element><(?P<name>script|style)\b(?:[^<>\"']|\"[^\"]*\"|'[^']*'|[\"'])*>)"
    r"(?P<body>.*?)(?P<end></(?P=name)\b[^>]*>|\Z)"
    r"|(?P<tag><[A-Za-z/](?:[^<>\"']|\"[^\"]*\"|'[^']*'|[\"'])*>?)"
    r"|(?P<stray><)"
    r"|(?P<text>[^<]+)",
    re.I | re.S,
)
Piece = namedtuple("Piece", "kind text body end name")
# The one camel-case attribute the site uses: an svg carries viewBox, which the html parser reads in any case.
SVG_CASE = ("svg", "viewBox")
START_TAG = re.compile(r"<([A-Za-z][^\s/>]*)((?:[^>\"']|\"[^\"]*\"|'[^']*')*)>")
TITLE = re.compile(r"<title\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*>(.*?)</title", re.I | re.S)
TITLE_START = re.compile(r"<title\b", re.I)
QUOTED = re.compile(r"\"[^\"]*\"|'[^']*'")
SLASH_AFTER_NAME = re.compile(r"<[A-Za-z][^\s/>]*/(?!>)")
BOGUS_DECLARATION = re.compile(r"<!(?!--|doctype\b|\[)", re.I)
BAD_END_TAG = re.compile(r"</(?![A-Za-z])")
CONTROL = re.compile(r"[\x00-\x08\x0b\x0e-\x1f\x7f]")


def check(dist, built):
    """One finding for each kind of markup, and each raw form, that a page uses outside the lists."""
    errors = []
    for page in built:
        messages = _list_findings(page) + _raw_findings(page)
        errors.extend(f"{page.name}: {message}" for message in dict.fromkeys(messages))
    return errors


def _list_findings(page):
    messages = []
    if page.unclosed_svg:
        messages.append("svg is never closed")
    for tag, attrs in page.tags:
        if tag not in ELEMENTS:
            messages.append(f"element <{tag}> is not in the list of the site")
        if page.in_svg(attrs) and tag not in SVG_CHILDREN:
            messages.append(f"element <{tag}> is not allowed inside <svg>")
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
        if "charset" in attrs and attrs["charset"].lower() != "utf-8":
            messages.append(f'meta charset "{attrs["charset"]}" is not UTF-8')
        for name, allowed in (("name", META_NAMES), ("property", META_PROPERTIES), ("http-equiv", HTTP_EQUIV)):
            if name in attrs and attrs[name] not in allowed:
                messages.append(f'meta {name} "{attrs[name]}" is not in the list of the site')
        name = attrs.get("name")
        if name in META_CONTENT and attrs.get("content") != META_CONTENT[name]:
            messages.append(f'meta name "{name}" has another content')
    return messages


def _relations(attrs, tag, allowed):
    if "rel" not in attrs:
        return []
    tokens = [token for token in re.split(r"[ \t\n\f\r]+", attrs["rel"]) if token]
    return [f'rel "{token}" on <{tag}> is not in the list of the site' for token in tokens if token not in allowed]


def _raw_findings(page):
    text = page.text
    pieces = _pieces(text)
    stripped = "".join(_kept(piece) for piece in pieces)
    messages = _declaration_findings(text) + _piece_findings(pieces)
    messages += _structure_findings(page, stripped)
    messages += _case_findings(stripped)
    return messages


def _pieces(text):
    """The pieces of the raw text, left to right: comments, script and style with their bodies, tags and text."""
    pieces = []
    for match in PIECE.finditer(text):
        if match.group("comment") is not None:
            pieces.append(Piece("comment", match.group("comment"), "", "", ""))
        elif match.group("element") is not None:
            name = match.group("name").lower()
            pieces.append(Piece("element", match.group("element"), match.group("body"), match.group("end"), name))
        elif match.group("tag") is not None:
            pieces.append(Piece("tag", match.group("tag"), "", "", ""))
        else:
            pieces.append(Piece("text", match.group(0), "", "", ""))
    return pieces


def _kept(piece):
    """The text a piece keeps for the structure and case checks: tags and text, but no comment and no body."""
    if piece.kind == "comment":
        return ""
    if piece.kind == "element":
        return piece.text + piece.end
    return piece.text


def _declaration_findings(text):
    messages = []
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
    messages += [f"control character U+{ord(char):04X} is not allowed" for char in CONTROL.findall(text)]
    return messages


def _piece_findings(pieces):
    """What a browser reads differently in one piece: a comment, a script or style, and a tag."""
    messages = []
    for piece in pieces:
        if piece.kind == "comment" and not piece.text.endswith(("-->", "--!>")):
            messages.append("comment that is not closed is not allowed")
        if piece.kind == "element":
            messages += _element_findings(piece)
        if piece.kind in ("tag", "element"):
            if any("<" in value for value in QUOTED.findall(piece.text)):
                messages.append("attribute value with a < in the source is not allowed; write &lt;")
            if _open_quote(piece.text):
                messages.append("quote in a start tag that is not closed inside that tag is not allowed")
    return messages


def _element_findings(piece):
    messages = []
    if piece.name == "script":
        body = piece.body.lower()
        if "<!--" in body:
            messages.append("script text holds <!--, which a browser and the reader read differently")
        if "<script" in body:
            messages.append("script text holds <script, which a browser and the reader read differently")
    if not piece.end:
        messages.append(f"{piece.name} that is not closed is not allowed")
    elif not re.fullmatch(rf"</{piece.name}>", piece.end, re.I):
        messages.append("end tag </script or </style followed by a character other than > is not allowed")
    if piece.text.endswith("/>"):
        messages.append("script or style start tag ending in /> is not allowed")
    return messages


def _structure_findings(page, stripped):
    """Markup a browser and the reader split differently, read from the text without comments and bodies."""
    messages = []
    if any("<" in match.group(1) for match in TITLE.finditer(stripped)):
        messages.append("text of <title> holds <, which a browser and the reader read differently")
    if len(TITLE_START.findall(stripped)) != len(TITLE.findall(stripped)):
        messages.append("title that is not closed is not allowed")
    if "title" in page.startend:
        messages.append("title start tag ending in /> is not allowed")
    if SLASH_AFTER_NAME.search(stripped):
        messages.append("slash after a tag name is not allowed")
    if BOGUS_DECLARATION.search(stripped):
        messages.append("declaration <! other than a comment or the doctype is not allowed")
    if BAD_END_TAG.search(stripped):
        messages.append("end tag without a letter after </ is not allowed")
    return messages


def _open_quote(tag):
    """Whether a start tag holds a quote that its own text does not close."""
    rest = re.sub(r"\"[^\"]*\"", "", tag)
    rest = re.sub(r"'[^']*'", "", rest)
    return '"' in rest or "'" in rest


def _case_findings(stripped):
    """Names written in upper case: the reader lower-cases them, so they are read from the raw text."""
    messages = []
    for match in START_TAG.finditer(stripped):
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
