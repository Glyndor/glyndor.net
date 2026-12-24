"""Retired products do not appear on the site, except in posts older than their removal."""

import json
import os
import re
from pathlib import Path

NAMES = ("klyradb", "unitpm", "specio", "viden")
WORD = re.compile(r"(?<![a-z0-9])(" + "|".join(NAMES) + r")(?![a-z0-9])")
NAME_BYTES = re.compile(
    rb"(?<![a-z0-9])(" + b"|".join(name.encode() for name in NAMES) + rb")(?![a-z0-9])", re.IGNORECASE
)
REMOVED_ON = "2026-12-24"
POST_FOLDERS = ("blog/", "es/blog/")  # the English and Spanish blog folders of the built site
CHUNK = 1 << 20  # bytes read at a time
KEEP = max(len(name) for name in NAMES) + 1  # the end of a chunk: a name, and the byte before it


def objects(text):
    """The objects of a JSON-LD block: the block, each item of a top-level array, and each item of their @graph arrays.

    Text that is not JSON yields nothing, so a page with broken structured data is judged by its text.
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


def is_old_post(page):
    """Whether a page is a blog post, under the blog folder of either locale, dated before its removal."""
    if not page.name.startswith(POST_FOLDERS):
        return False
    for tag, attrs, text in page.blocks:
        if tag == "script" and attrs.get("type") == "application/ld+json":
            for data in objects(text):
                if data.get("@type") == "BlogPosting":
                    date = data.get("datePublished", REMOVED_ON)
                    return isinstance(date, str) and date < REMOVED_ON
    return False


def files_in(dist):
    """Every regular file under the built folder, with its name relative to it. A symbolic link is not followed."""
    root = Path(dist)
    found = []
    for folder, _, names in os.walk(root):
        for name in names:
            path = Path(folder, name)
            if not path.is_symlink() and path.is_file():
                found.append((path.relative_to(root).as_posix(), path))
    return sorted(found)


def names_in(path):
    """The retired names in one file, each once, in the spelling it first has. The file is read in chunks."""
    found = {}
    tail = b""  # the last bytes read, carried into the next chunk
    start = 0  # the offset in the file of tail[0]
    done = -1  # matches that end at or before this offset are already taken
    with path.open("rb") as handle:
        while True:
            data = handle.read(CHUNK)
            window = tail + data
            # A match needs the byte after it to end the word: unless the file has ended, the last byte waits.
            last = len(window) - 1 if data else len(window)
            for match in NAME_BYTES.finditer(window):
                if match.end() > last or start + match.end() <= done:
                    continue
                found.setdefault(match.group(1).lower(), match.group(1).decode("ascii"))
            if not data:
                return found
            done = start + last
            tail = window[-KEEP:]
            start += len(window) - len(tail)


def check(dist, built):
    old = {page.name for page in built if is_old_post(page)}
    errors = []
    for name, path in files_in(dist):
        match = WORD.search(name.lower())
        if match:
            errors.append(f"{name}: path names a retired product")
        elif name not in old:  # a post older than its removal may name a product in its text
            try:
                found = names_in(path)
            except OSError:
                errors.append(f"{name}: could not be read")
                continue
            errors += [f"{name}: names the retired product {spelling}" for spelling in found.values()]
    return errors
