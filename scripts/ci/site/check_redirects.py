"""The redirects of the built site are a list, and only the rules below may be in _redirects.

A redirect is applied before the files of the site are looked up, so each one is a decision that somebody reads.
A rule that is not in RULES is refused, and so is a rule of RULES that is missing or written twice.
"""

import re
from pathlib import Path

# The podup versions whose short note had a page of its own; each now redirects to its place on the page of changes.
NOTE_VERSIONS = (
    "3.5.0", "3.4.1", "3.4.0", "3.3.0", "3.2.1", "3.2.0", "3.1.0", "3.0.2", "3.0.1", "3.0.0", "2.1.0",
    "2.0.0", "1.13.0", "1.12.0", "1.11.1", "1.11.0", "1.10.1", "1.10.0", "1.9.3", "1.9.2", "1.9.1",
    "1.9.0", "1.8.0", "1.7.1", "1.7.0", "1.6.0", "1.5.2", "1.5.1", "1.5.0", "1.4.0", "1.3.0", "1.2.0",
    "1.1.1", "1.1.0", "1.0.0",
)
LANGUAGES = (("", "changes"), ("/es", "cambios"))


def _blog_rules():
    for prefix, changes in LANGUAGES:
        for version in NOTE_VERSIONS:
            dashed = version.replace(".", "-")
            yield f"{prefix}/blog/podup-{dashed} {prefix}/{changes}/podup#v{dashed} 301"
        # The numbered and filtered lists the blog had.
        for page in (2, 3, 4):
            yield f"{prefix}/blog/{page} {prefix}/blog 301"
        for program, pages in (("podup", 4), ("epistle", 1)):
            for page in range(1, pages + 1):
                suffix = "" if page == 1 else f"/{page}"
                yield f"{prefix}/blog/project/{program}{suffix} {prefix}/{changes}/{program} 301"


# The redirects of the site, each as it reads in _redirects with its blanks folded to one space.
RULES = ("/security.txt /.well-known/security.txt 301", *_blog_rules())
BLANKS = re.compile(r"[ \t]+")
NOT_ASCII = re.compile(rb"[\x80-\xff]")
# A tab is a blank, and a newline ends a line; any other control character, a carriage return included, is refused.
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def check(dist, built):
    path = Path(dist, "_redirects")
    try:
        data = path.read_bytes() if path.exists() else b""
    except OSError:
        return ["_redirects: could not be read"]
    if NOT_ASCII.search(data):
        return ["_redirects: holds a character that is not plain ASCII"]
    text = data.decode("ascii")
    controls = sorted({char for char in text if CONTROL.match(char)})
    if controls:
        return [f"_redirects: holds control character U+{ord(char):04X}, which is not allowed" for char in controls]
    errors = []
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        rule = BLANKS.sub(" ", line).strip(" ")
        if not rule or rule.startswith("#"):
            continue
        if rule in RULES:
            found.append(rule)
        else:
            errors.append(f"_redirects:{number}: not in the list of the site; add it to RULES in check_redirects.py")
    for rule in RULES:
        if found.count(rule) == 0:
            errors.append(f"_redirects: the rule {rule} is missing")
        elif found.count(rule) > 1:
            errors.append(f"_redirects: the rule {rule} is there {found.count(rule)} times, not once")
    return errors
