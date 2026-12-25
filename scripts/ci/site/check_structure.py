"""One h1 and no skipped heading level, the language, and complete images.

It also checks that the classes which carry animation timings have a rule:
the policy forbids `style` attributes, so a missing class fails silently.
"""

import re
from pathlib import Path

import pages

HEADING = re.compile(r"h[1-6]")
TIMING = re.compile(r"(anim-at|type)-\d+")
TRANSITION = re.compile(r"@view-transition\s*\{")
# An image size: one to five digits, no leading zero. The bound keeps the
# value short enough to read without any conversion.
DIMENSION = re.compile(r"[1-9][0-9]{0,4}")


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
        if problem:
            errors.append(f"{path.relative_to(root).as_posix()}: {problem}")
        else:
            # A rule that exists only inside a comment does not apply.
            texts.append(strip_comments(text))
    styles = "".join(texts)
    errors += [error for page in built for error in check_page(page, styles)]
    if not TRANSITION.search(styles):
        errors.append("css: no @view-transition rule")
    return errors
