"""Read a built site the way the static host serves it."""

import os
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

SITE = "https://glyndor.net"
SITE_HOST = urlsplit(SITE).netloc


# Elements that are not void: a slash after their name does not close them.
OPEN_ON_SLASH = ("head", "body", "template", "noscript", "title")
# The start tags a browser keeps in head. Any other start tag ends head.
HEAD_ELEMENTS = ("html", "head", "meta", "link", "title", "base", "style", "script", "noscript", "template")
# ASCII whitespace: the only character data that does not count as content.
HTML_SPACE = " \t\n\f\r"
# A browser that reads a comment start and then a script start inside a script keeps that script
# open past the next </script>, which the parser does not do. Once both are in the text, where a
# browser ends the script is unknown, so head is over.
ESCAPE_START = "<!--"
SCRIPT_START = "<script"
# The start tags that a browser reads as HTML inside an svg, which ends the svg context they sit in (HTML standard,
# foreign content). A font tag does so only with a presentation attribute, which breaks_out checks.
BREAKOUT_TAGS = (
    "b", "big", "blockquote", "body", "br", "center", "code", "dd", "div", "dl", "dt", "em", "embed", "h1", "h2", "h3",
    "h4", "h5", "h6", "head", "hr", "i", "img", "li", "listing", "menu", "meta", "nobr", "ol", "p", "pre", "ruby", "s",
    "small", "span", "strong", "strike", "sub", "sup", "table", "tt", "u", "ul", "var",
)


def breaks_out(tag, attrs):
    """Whether a start tag ends the svg context around it, as a browser reads it in foreign content."""
    return tag in BREAKOUT_TAGS or (tag == "font" and any(name in attrs for name in ("color", "face", "size")))


class _Tags(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.blocks = []
        self.startend = []
        # One flag per tag: True where a browser reads a content policy from it, which is in head
        # and outside any template, noscript or title.
        self.in_head = []
        # One flag per tag: True where the tag sits inside an <svg>, where a script reads href as its file.
        self.svg_flags = []
        self.repeated = []
        self._open = None
        # Head is "before" the first head element, "open", or "over". Once over it never reopens:
        # a browser ends head at the first thing that cannot be in it, and so does this reader.
        self._head = "before"
        self._template = 0
        self._noscript = 0
        self._svg = 0
        # The svg depth at each open template, so that closing a template ends an svg opened inside it.
        self._template_svg = []
        self._title = False
        # Where the script text stands on the ESCAPE_START then SCRIPT_START search: 0 before the
        # comment start, 1 after it, 2 once both were seen. _tail keeps the last characters of the text.
        self._escape = 0
        self._tail = ""

    def _head_start(self, tag):
        """Update the head state for a start tag outside a title; True when the tag is in head."""
        if tag == "head":
            if self._head == "before":
                self._head = "open"
            return False
        if tag not in HEAD_ELEMENTS:
            self._head = "over"
            return False
        if tag == "html":
            return False
        if self._head == "before":
            self._head = "open"
        return self._head == "open" and not (self._template or self._noscript or self._title)

    def handle_starttag(self, tag, attrs):
        values = {}
        for name, value in attrs:
            # A browser keeps the first occurrence of an attribute and drops the rest.
            if name in values:
                self.repeated.append((tag, name))
            values.setdefault(name, value or "")
        self.tags.append((tag, values))
        if self._svg and not self._title and breaks_out(tag, values):
            self._svg = 0
        self.svg_flags.append(self._svg > 0)
        if self._title:
            # Inside a title every tag is text to a browser: it is not in head and does not end head.
            self.in_head.append(False)
        else:
            self.in_head.append(self._head_start(tag))
            if tag == "template":
                self._template += 1
                self._template_svg.append(self._svg)
            elif tag == "noscript":
                self._noscript += 1
            elif tag == "svg":
                self._svg += 1
            elif tag == "title":
                self._title = True
        if tag in ("script", "style"):
            # The text arrives in chunks; it is joined once, when the block closes.
            self._open = [tag, values, []]
            self._escape = 0
            self._tail = ""

    def handle_startendtag(self, tag, attrs):
        self.startend.append(tag)
        if tag in ("script", "style"):
            # A browser ignores the slash and reads the rest as this element's text, which the
            # parser does not do: head is over.
            self._head = "over"
        if tag in OPEN_ON_SLASH:
            # The parser ignores the slash on these elements, so they open and stay open
            # until their end tag, as the non-self-closing form does.
            self.handle_starttag(tag, attrs)
        else:
            super().handle_startendtag(tag, attrs)

    def handle_endtag(self, tag):
        if self._title:
            # Inside a title only its own end tag is seen; any other end tag is text.
            if tag == "title":
                self._title = False
        elif tag == "p":
            # A </p> in foreign content breaks out of the svg, as a browser reads it.
            self._svg = 0
        elif tag in ("head", "body", "html", "br"):
            # </head> ends head. A browser treats </body>, </html> and </br> as the start of the body,
            # so head is over too. Inside a template or noscript a browser may ignore them; ending head
            # is the safe side. Any other end tag is a parse error that a browser ignores in head.
            self._head = "over"
            if tag == "br":
                self._svg = 0
        elif tag == "template":
            self._template = max(0, self._template - 1)
            # A template closed while an svg opened inside it is still open ends that svg: the parser breaks out.
            if self._template_svg and self._template_svg.pop() == 0:
                self._svg = 0
        elif tag == "noscript":
            self._noscript = max(0, self._noscript - 1)
        elif tag == "svg":
            self._svg = max(0, self._svg - 1)
        if self._open and self._open[0] == tag:
            open_tag, values, parts = self._open
            self.blocks.append((open_tag, values, "".join(parts)))
            self._open = None

    def handle_data(self, data):
        if self._open:
            self._open[2].append(data)
            if self._open[0] == "script" and self._escape != 2:
                self._scan_escape(data)
        elif not (self._title or self._template or self._noscript) and data.strip(HTML_SPACE):
            # Text ends head, except inside the elements that hold text without ending it.
            self._head = "over"

    def _scan_escape(self, data):
        """Look for ESCAPE_START and then SCRIPT_START in a script's text, reading each chunk once.

        A match is at most seven characters, so between chunks only the last six are kept: a
        SCRIPT_START can start in them, but never before the ESCAPE_START it follows.
        """
        window = self._tail + data.lower()
        self._tail = window[-6:]
        if self._escape == 0:
            start = window.find(ESCAPE_START)
            if start < 0:
                return
            self._escape = 1
            window = window[start + len(ESCAPE_START):]
        if SCRIPT_START in window:
            self._escape = 2
            self._head = "over"

    def unknown_decl(self, data):
        # A browser reads a marked section outside foreign content as a bogus comment that ends at
        # the first '>', so the rest of it is text: head is over.
        self._head = "over"

    @property
    def svg_depth(self):
        """The number of svg elements still open at the end of the page."""
        return self._svg

    def handle_pi(self, data):
        # A browser reads a processing instruction as a bogus comment; the reader does not follow
        # that, so head is over (the safe side).
        self._head = "over"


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
        self._unclosed_svg = parser.svg_depth > 0
        self.startend = list(parser.startend)
        self.in_head = list(parser.in_head)
        self.repeated_attributes = list(parser.repeated)
        # The attributes of each element inside an <svg>, by identity, as block_text matches a block to its tag.
        self._svg_attrs = {id(attrs) for (_, attrs), inside in zip(parser.tags, parser.svg_flags) if inside}

    def find(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]

    @property
    def unclosed_svg(self):
        """Whether an svg is still open at the end of the page: a browser reads the rest of it as svg."""
        return self._unclosed_svg

    def in_svg(self, attrs):
        """Whether the element with these attributes sits inside an <svg>."""
        return id(attrs) in self._svg_attrs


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


# The characters a browser and the reader could read differently: control characters other than tab, newline and
# carriage return, the byte order marks, and the two noncharacters. Every text file of the site is read through
# read_text, so a check and the browser see the same characters.
REFUSED_CHARACTERS = frozenset(
    [chr(code) for code in range(0x00, 0x09)]
    + [chr(0x0B), chr(0x0C)]
    + [chr(code) for code in range(0x0E, 0x20)]
    + [chr(code) for code in range(0x7F, 0xA0)]
    + [chr(0xFEFF), chr(0xFFFE), chr(0xFFFF)]
)
BYTE_ORDER_MARKS = (b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")


def read_text(root, path):
    """The text of a built file, or the reason it cannot be read as one."""
    if not _inside(root, path):
        return None, "a link that leaves the built folder"
    try:
        data = path.read_bytes()
    except OSError:
        return None, "could not be read"
    if any(data.startswith(mark) for mark in BYTE_ORDER_MARKS):
        return None, "starts with a byte order mark, which is not allowed"
    if b"\x00" in data:
        return None, "holds a NUL byte, which is not allowed"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None, "not valid UTF-8"
    found = list(dict.fromkeys(f"U+{ord(char):04X}" for char in text if char in REFUSED_CHARACTERS))
    if found:
        return None, f"holds {', '.join(found)}, which is not allowed"
    return text, None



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
    try:
        parts = urlsplit(reference)
    except ValueError:
        # A reference that does not parse, such as an unclosed IPv6 host, is not this site's.
        return False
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
    try:
        parts = urlsplit(reference)
    except ValueError:
        # Not this site's, as for any other reference that leaves it.
        return None
    if parts.scheme or parts.netloc:
        return (parts.path or "/") if own_host(reference) else None
    return urlsplit(urljoin(SITE + page_url, reference)).path
