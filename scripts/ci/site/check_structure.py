"""One h1 and no skipped heading level, the language, and complete images.

It also checks that the classes which carry animation timings have a rule:
the policy forbids `style` attributes, so a missing class fails silently.
"""

import hashlib
import re
from pathlib import Path

import pages

HEADING = re.compile(r"h[1-6]")
TIMING = re.compile(r"(anim-at|type)-\d+")
TRANSITION = re.compile(r"@view-transition\s*\{")
# An image size: one to five digits, no leading zero. The bound keeps the
# value short enough to read without any conversion.
DIMENSION = re.compile(r"[1-9][0-9]{0,4}")
# The stylesheet is judged on its raw text and on the same text with its escapes resolved, so that no spelling of a
# name slips past. What it may hold: an escape of one of the marks the build writes today (measured in dist:
# & . / : [ ]), one non-ASCII character the build writes, and three forms of url(). Everything else is refused with
# its position.
ESCAPE_MARKS = frozenset("&./:[]")
NON_ASCII = frozenset("›")
MARKERS = re.compile(
    r"@import|@namespace|expression\(|-moz-binding|image-set\(|image\(|src\(|cross-fade\(|element\(", re.I
)
BEHAVIOR = re.compile(r"(?<!scroll-)behavior:", re.I)
URL = re.compile(r"url\(", re.I)
ASTRO_URL = re.compile(r"url\(/_astro/([A-Za-z0-9._-]+)\)")
FONT_URL = re.compile(r"url\(data:font/woff2;base64,[A-Za-z0-9+/=]+\)")
SVG_URL = re.compile(r'url\("data:image/svg\+xml,([^"]*)"\)')
# The sha256 of the svg data the build writes today. Its characters are pinned, so the url(%23n) in it is part of it.
SVG_DIGEST = "9f248296dbf8f56de3fde4da81fc22ac3d5cabc2c18090eadd6f24a395d5c01f"


def _resolved(text):
    """The text with each escape resolved, and the position in the raw text of each of its characters."""
    chars, origins = [], []
    position = 0
    while position < len(text):
        if text[position] == "\\" and position + 1 < len(text):
            chars.append(text[position + 1])
            origins.append(position + 1)
            position += 2
        else:
            chars.append(text[position])
            origins.append(position)
            position += 1
    return "".join(chars), origins


def resource_findings(rel, text, root):
    """What a stylesheet may hold, judged on its raw text and resolved text, with the position of each thing refused."""
    errors = []

    def at(position, message):
        line = text.count("\n", 0, position) + 1
        errors.append(f"{rel}:{line}:{position - text.rfind(chr(10), 0, position)}: {message}")

    for position, char in enumerate(text):
        if (ord(char) < 32 and char != "\n") or ord(char) == 127:
            at(position, f"control character U+{ord(char):04X} is not allowed")
        elif ord(char) > 127 and char not in NON_ASCII:
            at(position, f"non-ASCII character U+{ord(char):04X} is not allowed")
    for match in re.finditer(r"\\", text):
        if text[match.start() + 1:match.start() + 2] not in ESCAPE_MARKS:
            at(match.start(), "backslash is not an escape the site writes")
    resolved, origins = _resolved(text)
    for match in MARKERS.finditer(resolved):
        at(origins[match.start()], f"{match.group(0).lower()} is not allowed")
    for match in BEHAVIOR.finditer(resolved):
        at(origins[match.start()], "behavior: is not allowed")
    svg = [m.span() for m in SVG_URL.finditer(text) if hashlib.sha256(m.group(1).encode()).hexdigest() == SVG_DIGEST]
    for match in URL.finditer(resolved):
        position = origins[match.start()]
        if any(start <= position < end for start, end in svg):
            continue
        astro = ASTRO_URL.match(text, position)
        if astro and _astro_file(root, astro.group(1)):
            continue
        if FONT_URL.match(text, position):
            continue
        at(position, "url() is not a form the site writes")
    return errors


def _astro_file(root, name):
    return "/" not in name and (root / "_astro" / name).is_file()




def strip_comments(text):
    """The stylesheet with its comments replaced by a space, read in one pass.

    Inside a single- or double-quoted string a backslash escapes the next
    character and nothing is a comment. Outside a string, a comment opens at
    slash-star and runs to the next star-slash, or to the end of the file when
    it has none. An unquoted url(...) is not parsed, so a slash-star inside one
    is taken as a comment start; that is rare in built stylesheets and is left
    as it is.
    """
    pieces = []
    index = 0
    kept = 0
    quote = ""
    length = len(text)
    while index < length:
        character = text[index]
        if quote:
            if character == "\\":
                index += 2
                continue
            if character == quote:
                quote = ""
        elif character in "\"'":
            quote = character
        elif text.startswith("/*", index):
            pieces.append(text[kept:index])
            pieces.append(" ")
            end = text.find("*/", index + 2)
            index = length if end == -1 else end + 2
            kept = index
            continue
        index += 1
    pieces.append(text[kept:])
    return "".join(pieces)



def is_dimension(value):
    """A positive whole number written in digits, as an image needs for its size."""
    return DIMENSION.fullmatch(value) is not None


def check_headings(page):
    levels = [int(tag[1]) for tag, _ in page.tags if HEADING.fullmatch(tag)]
    errors = []
    if levels.count(1) != 1:
        errors.append(f"{page.name}: {levels.count(1)} h1 elements, expected 1")
    previous = 0
    for level in levels:
        if level > previous + 1:
            errors.append(f"{page.name}: heading level h{level} follows h{previous}")
        previous = level
    return errors


def check_page(page, styles):
    errors = check_headings(page)
    expected = "es" if page.name == "es.html" or page.name.startswith("es/") else "en"
    for attrs in page.find("html"):
        if attrs.get("lang") != expected:
            errors.append(f"{page.name}: lang is not {expected}")
    for attrs in page.find("img"):
        missing = [
            name
            for name in ("alt", "width", "height")
            if name not in attrs or (name != "alt" and not is_dimension(attrs[name]))
        ]
        if missing:
            errors.append(f"{page.name}: img {attrs.get('src')} lacks {', '.join(missing)}")
    used = {c for _, a in page.tags for c in a.get("class", "").split() if TIMING.fullmatch(c)}
    for name in sorted(used):
        if not re.search(rf"\.{name}(?![0-9A-Za-z_-])", styles):
            errors.append(f"{page.name}: class {name} has no CSS rule")
    return errors


def check(dist, built):
    root = Path(dist)
    errors = []
    texts = []
    for path in sorted(root.rglob("*.css")):
        text, problem = pages.read_text(root, path)
        rel = path.relative_to(root).as_posix()
        if problem:
            errors.append(f"{rel}: {problem}")
        else:
            errors += resource_findings(rel, text, root)
            # A rule that exists only inside a comment does not apply.
            texts.append(strip_comments(text))
    styles = "".join(texts)
    errors += [error for page in built for error in check_page(page, styles)]
    if not TRANSITION.search(styles):
        errors.append("css: no @view-transition rule")
    return errors
