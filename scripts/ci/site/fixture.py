"""A small built site that passes every check, to be broken by each test."""

import base64
import hashlib
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.sax.saxutils import escape

import pages

PUBLIC = Path(__file__).resolve().parents[3] / "public"
SITE = "https://glyndor.net"
SCRIPT = "console.log(1)"
DIGEST = base64.b64encode(hashlib.sha256(SCRIPT.encode()).digest()).decode()
CSP = (
    "default-src 'self'; img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
    f"script-src 'self' 'sha256-{DIGEST}'; style-src 'self';"
)


def page(path, lang, english, spanish, body="", noindex=False):
    if noindex:
        head = '<meta name="robots" content="noindex">'
    else:
        head = (
            f'<link rel="canonical" href="{SITE}{path}">'
            f'<link rel="alternate" hreflang="en" href="{SITE}{english}">'
            f'<link rel="alternate" hreflang="es" href="{SITE}{spanish}">'
            f'<link rel="alternate" hreflang="x-default" href="{SITE}{english}">'
            f'<meta property="og:url" content="{SITE}{path}">'
            '<meta name="robots" content="index, follow">'
        )
    return (
        f'<!DOCTYPE html><html lang="{lang}"><head>'
        f'<meta http-equiv="content-security-policy" content="{CSP}">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'{head}'
        '<link rel="stylesheet" href="/_astro/a.B2Fu0zNf.css">'
        "</head><body><h1>Title</h1>"
        f'{body}<a href="/">home</a><script type="module">{SCRIPT}</script></body></html>'
    )


def sitemap(*paths):
    # Escaped so that a path with "&" or "<" still gives well-formed XML.
    locations = "".join(f"<url><loc>{escape(SITE + p)}</loc></url>" for p in paths)
    return f"<urlset>{locations}</urlset>"


def _stays_inside(name):
    """Whether a file name, joined to the site folder, stays in that folder."""
    normal = os.path.normpath(name)
    return (
        not os.path.isabs(name)
        and normal not in (os.curdir, os.pardir)
        and not normal.startswith(os.pardir + os.sep)
    )


def security_txt():
    """The site's security.txt, with an Expires 200 days from now: the file is current whenever the tests run."""
    expires = (datetime.now(timezone.utc) + timedelta(days=200)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        "Contact: https://github.com/Glyndor/glyndor.net/security/advisories/new\n"
        "Policy: https://github.com/Glyndor/.github/blob/main/SECURITY.md\n"
        "Preferred-Languages: en, es\n"
        "Canonical: https://glyndor.net/.well-known/security.txt\n"
        f"Expires: {expires}\n"
    )


def with_metadata(path, text):
    """The page with a title and a description unique to its path, placed before the end of its head."""
    title = f"Glyndor test page {path}"
    description = f"Test page for {path} of the Glyndor fixture site, which passes every check."
    return text.replace("</head>", f"<title>{title}</title><meta name=\"description\" content=\"{description}\"></head>", 1)


def files():
    return {
        "index.html": with_metadata("/", page("/", "en", "/", "/es")),
        "es.html": with_metadata("/es", page("/es", "es", "/", "/es")),
        "404.html": with_metadata("/404", page("/404", "en", "", "", noindex=True)),
        "es/404.html": with_metadata("/es/404", page("/es/404", "es", "", "", noindex=True)),
        "_astro/a.B2Fu0zNf.css": ("@view-transition{navigation:auto}.anim-at-60{animation-delay:60ms}body{font-variant-ligatures:none}"
            ".rise:has([id]){animation-name:fade}"),
        "sitemap-0.xml": sitemap("", "/es"),
        ".well-known/security.txt": security_txt(),
    }


def public_bytes():
    """The files of the repository's public/, as the build copies them into the site."""
    paths = sorted(PUBLIC.rglob("*"))
    return {path.relative_to(PUBLIC).as_posix(): path.read_bytes() for path in paths if path.is_file()}


def script_file(source):
    """The refusal of a script whose source is a file of this site."""
    return [f"index.html: script {source} is a file of this site; the site ships no script as a file"]


def build(test, changes=None):
    """Write the site to a temporary directory; a None value drops the file, and bytes are written as they are."""
    content = files()
    content.update(public_bytes())
    content.update(changes or {})
    # Every name is checked before the first write, so a refused name leaves nothing behind.
    for name in content:
        if not _stays_inside(name):
            raise ValueError(f"file name leaves the site folder: {name}")
    directory = tempfile.TemporaryDirectory()
    test.addCleanup(directory.cleanup)
    for name, text in content.items():
        if text is None:
            continue
        target = Path(directory.name, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(text, bytes):
            target.write_bytes(text)
        else:
            target.write_text(text, encoding="utf-8")
    return Path(directory.name)


# The inline script and the pages of the fixture site, and the list of its scripts: the digests of the scripts of
# the pages that the test builds, so that each test passes its own list. The list rule has its own test.
SCRIPTS = frozenset({"sha256-" + DIGEST})
SITE_PAGES = frozenset({"index.html", "es.html", "404.html", "es/404.html"})


def page_scripts(built):
    return frozenset(
        "sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()
        for page in built
        for tag, attrs, text in page.blocks
        if tag == "script" and text and attrs.get("type") != "application/ld+json"
    )


def report(test, module, changes=None):
    """What one check module says about the site with these changes."""
    dist = build(test, changes)
    built = pages.load(dist)
    if module.__name__ == "check_csp":
        return module.check(dist, built, page_scripts(built))
    return module.check(dist, built)
