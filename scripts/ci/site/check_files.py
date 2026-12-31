"""Every file of the built site is accounted for by one rule of this module, or it is refused by its path.

The names come first: a name at the root that starts with _ or . is one the deploy reads, and only the ones listed in
SPECIAL may be there. A script or a module is refused by its name. The rules that account for a file: one of the
PUBLIC_FILES, with the bytes of public/; a page, named in lower case and loaded by pages.py; a generated file named in
GENERATED; and a stylesheet, font or image directly in _astro, under the name the build gives, which a page or a
stylesheet refers to. The site ships no script as a file: a script file would need its digest in the page.
Out of scope: a file written into dist between the build and this check, since both run in the same job.
"""

import hashlib
import re
from pathlib import Path

from pages import internal_path
from site_pages import PAGES

# The files of public/, each with the sha256 of its bytes when a browser can run something from them: an svg can carry a
# script, so its bytes are pinned, and a change needs someone to read the file and put its new digest here.
PUBLIC_FILES = {
    "apple-icon.png": None,
    "favicon.ico": None,
    "flags/en.svg": "7f3012f520e4aefcff6acbb8cc7198fee604f3f806fd228f59c94077437bda82",
    "flags/es.svg": "d390a4acd9ed3a2568311c5e45eb58c5a48bbd7bca7849106cf316d1c7d9fee3",
    "_headers": None,
    "_redirects": None,
    "icon-48.png": None,
    "icon.png": None,
    ".well-known/mta-sts.txt": "1160b5375154620ed8c8504049377a714b3fa4c7aa97a3b5238040981fada00e",
    "logo.webp": None,
    "robots.txt": None,
}
# The first four bytes of a file of the list that must be an icon: a renamed PNG is not one.
ICONS = {"favicon.ico": b"\x00\x00\x01\x00"}
# The names under .well-known that the deploy reads: the one the build generates and the one of public/.
WELL_KNOWN = frozenset({".well-known/security.txt", ".well-known/mta-sts.txt"})
SPECIAL = frozenset({"_astro", ".well-known", "_headers", "_redirects"})
FOLDERS = frozenset({"_astro", ".well-known"})
GENERATED = frozenset({
    "sitemap-index.xml",
    "sitemap-0.xml",
    ".well-known/security.txt",
    "llms.txt",
    "rss.xml",
    "es/rss.xml",
})
SCRIPTS = (".js", ".mjs", ".cjs", ".wasm", ".jsx", ".ts")
# The attributes of a page through which it refers to a file: an asset counts only when one of them names it.
ATTRIBUTE_REFERENCES = ("src", "href", "srcset", "poster", "content")
PAGE_SEGMENT = re.compile(r"[a-z0-9][a-z0-9-]*")
ASSET = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\.[A-Za-z0-9_-]{8,}\.(?:css|woff2|webp|png|jpg|jpeg|avif)")
CHARACTERS = re.compile(r"[A-Za-z0-9._/-]+")


def check(dist, built, public, site_pages=PAGES):
    root = Path(dist)
    pages = {page.name for page in built}
    referenced = _referenced(root, built)
    sources = {path.relative_to(public).as_posix(): path for path in Path(public).rglob("*") if path.is_file()}
    errors = []
    names = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if not CHARACTERS.fullmatch(rel):
            errors.append(f"{rel}: holds a character outside [A-Za-z0-9._/-]")
            continue
        if path.is_symlink():
            errors.append(f"{rel}: is a link, which is not allowed")
            continue
        if _name_refused(rel, path.is_dir()):
            errors.append(f"{rel}: is not a name the deploy accepts")
            continue
        if rel.lower().endswith(SCRIPTS):
            errors.append(f"{rel}: is a script or module, which the site ships none of")
            continue
        twin = names.setdefault(rel.lower(), rel)
        if twin != rel:
            errors.append(f"{rel}: differs from {twin} only by case")
            continue
        if path.is_dir():
            if not any(path.iterdir()):
                errors.append(f"{rel}: is an empty folder")
            continue
        data = path.read_bytes()
        if rel.endswith(".html") and rel in pages and rel not in site_pages:
            errors.append(
                f'{rel}: is not in the list of the site\'s pages; add the line "{rel}" to PAGES in site_pages.py'
            )
            continue
        accounts = [
            rel in PUBLIC_FILES and rel in sources and sources[rel].read_bytes() == data and _pinned(rel, data),
            rel.endswith(".html") and rel in pages and all(PAGE_SEGMENT.fullmatch(s) for s in rel[:-5].split("/")),
            rel in GENERATED,
            _asset(rel, referenced),
        ]
        if sum(accounts) == 0:
            errors.append(f"{rel}: nothing accounts for this file")
        elif sum(accounts) > 1:
            errors.append(f"{rel}: is accounted for by more than one rule")
    present = {path.relative_to(root).as_posix() for path in root.rglob("*.html")}
    for rel in sorted(site_pages - present):
        errors.append(
            f'{rel}: is in the list of the site\'s pages and missing from the build; '
            f'remove the line "{rel}" from PAGES in site_pages.py'
        )
    for rel in sorted(sources):
        if rel not in PUBLIC_FILES:
            errors.append(f"{rel}: is a file of public/ that is not in the list of the site; add it to PUBLIC_FILES")
    for rel in sorted(PUBLIC_FILES):
        source, target = Path(public, rel), root / rel
        if not source.is_file():
            errors.append(f"{rel}: is in the list of the site and missing from public/")
        elif not _pinned(rel, source.read_bytes()):
            errors.append(f"{rel}: has other bytes than its pinned sha256; look at it and put its digest in the list")
        elif rel in ICONS and not source.read_bytes().startswith(ICONS[rel]):
            errors.append(f"{rel}: is not an icon, its first four bytes are not {ICONS[rel].hex(' ')}")
        elif not target.is_file():
            errors.append(f"{rel}: is a file of public/ and is missing from the build")
        elif target.read_bytes() != source.read_bytes():
            errors.append(f"{rel}: is a file of public/ and differs from it")
    return errors


def _pinned(rel, data):
    """Whether the bytes are the ones the list pins: any bytes for a file that the list does not pin."""
    digest = PUBLIC_FILES.get(rel)
    return digest is None or hashlib.sha256(data).hexdigest() == digest


def _name_refused(rel, is_dir):
    """Whether a name is one the deploy does not read: a special name, in the kind the build writes it as."""
    first = rel.split("/")[0]
    if first[:1] not in ("_", "."):
        return False
    if first not in SPECIAL:
        return True
    if first == rel:
        return is_dir != (first in FOLDERS)
    if first == "_astro":
        return False
    if first == ".well-known":
        return rel not in WELL_KNOWN
    return True


def _referenced(root, built):
    """The names of the files of _astro that a page refers to from an attribute, and that a stylesheet refers to from
    url() or @import: a stylesheet counts only when a page links it, and text or a comment does not count."""
    names, stylesheets = set(), set()
    for page in built:
        for tag, attrs in page.tags:
            for key in ATTRIBUTE_REFERENCES:
                names.update(_page_name(token, page) for token in re.split(r"[\s,]+", attrs.get(key, "")))
            if tag == "link" and "stylesheet" in attrs.get("rel", "").split():
                stylesheets.add(_page_name(attrs.get("href", ""), page))
    names.update(stylesheets)
    for name in stylesheets:
        path = root / "_astro" / (name or "")
        if name and path.is_file():
            names.update(_css_name(token) for token in _css_tokens(path.read_bytes().decode("utf-8", "replace")))
    return {name for name in names if name}


def _page_name(token, page):
    """The name of the _astro file that a reference of a page names, or None."""
    path = internal_path(token, page.url)
    return path.removeprefix("/_astro/") if path and path.startswith("/_astro/") else None


def _css_tokens(text):
    return re.findall(r"url\(\s*[\"']?([^\"')\s]*)", text, re.I) + re.findall(
        r"@import\s+(?:url\()?\s*[\"']?([^\"')\s;]*)", text, re.I
    )


def _css_name(token):
    """The name of the _astro file that a url() or @import of a stylesheet names, or None."""
    if token.startswith("/_astro/"):
        return token.removeprefix("/_astro/")
    return token if token and "/" not in token and ":" not in token else None


def _asset(rel, referenced):
    """A stylesheet, font or image directly in _astro, under the name the build gives, and referred to."""
    name = rel.removeprefix("_astro/")
    return (
        rel != name
        and "/" not in name
        and ".." not in name
        and ASSET.fullmatch(name) is not None
        and name in referenced
    )
