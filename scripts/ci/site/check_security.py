"""The security.txt of the site holds the lines written here, with the values of the site, and a current Expires.

A line of the file is one of LINES, and the four that name a contact or a page have the value the site uses, written
here: a change of one is a change of this module. Expires is a date in the form the build writes, later than 30 days
from now and at most a year from it, so that nobody publishes an expired file.
"""

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pages

PATH = ".well-known/security.txt"
# Each line the file may hold, and its value when the site fixes it. Expires has no fixed value: it is checked below.
LINES = {
    "Contact": "https://github.com/Glyndor/glyndor.net/security/advisories/new",
    "Policy": "https://github.com/Glyndor/.github/blob/main/SECURITY.md",
    "Preferred-Languages": "en, es",
    "Canonical": "https://glyndor.net/.well-known/security.txt",
    "Expires": None,
}
LINE = re.compile(r"([A-Za-z-]+): (.+)")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
SOON = timedelta(days=30)
LONGEST = timedelta(days=365)


def check(dist, built, now=None):
    root = Path(dist)
    if not (root / PATH).is_file():
        return [f"{PATH}: is missing"]
    text, problem = pages.read_text(root, root / PATH)
    if problem:
        return [f"{PATH}: {problem}"]
    now = now or datetime.now(timezone.utc)
    errors = []
    counts = {}
    for number, line in enumerate(text.split("\n"), 1):
        if not line:
            continue
        match = LINE.fullmatch(line)
        if not match:
            errors.append(f"{PATH}:{number}: not a 'Name: value' line")
            continue
        name, value = match.groups()
        counts[name] = counts.get(name, 0) + 1
        if name not in LINES:
            errors.append(f"{PATH}: {name} is not in the list of the site")
        elif name == "Expires":
            errors += _expires(value, now)
        elif value != LINES[name]:
            errors.append(f"{PATH}: {name} is not the value of the site")
    for name in LINES:
        count = counts.get(name, 0)
        if count > 1 or (count == 0 and name == "Expires"):
            errors.append(f"{PATH}: {name} appears {count} times, not once")
    return errors


def _expires(value, now):
    try:
        if not DATE.fullmatch(value):
            raise ValueError(value)
        expires = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return [f"{PATH}: Expires is not a date of the form 2027-12-25T04:01:34Z"]
    left = expires - now
    if left < timedelta(0):
        return [f"{PATH}: Expires has passed"]
    if left < SOON:
        return [f"{PATH}: Expires is less than 30 days away"]
    if left > LONGEST:
        return [f"{PATH}: Expires is more than a year away"]
    return []
