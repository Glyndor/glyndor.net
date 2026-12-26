"""The redirects of the built site are a list, and only the rules below may be in _redirects.

A redirect is applied before the files of the site are looked up, so each one is a decision that somebody reads.
A rule that is not in RULES is refused, and so is a rule of RULES that is missing or written twice.
"""

import re
from pathlib import Path

# The redirects of the site, each as it reads in _redirects with its blanks folded to one space.
RULES = ("/security.txt /.well-known/security.txt 301",)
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
