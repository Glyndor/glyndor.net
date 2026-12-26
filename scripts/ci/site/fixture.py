"""A small built site that passes every check, to be broken by each test."""

import base64
import hashlib
import os
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

import pages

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
        '<link rel="stylesheet" href="/_astro/a.css">'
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


def files():
    return {
        "index.html": page("/", "en", "/", "/es"),
        "es.html": page("/es", "es", "/", "/es"),
        "404.html": page("/404", "en", "", "", noindex=True),
        "es/404.html": page("/es/404", "es", "", "", noindex=True),
        "_astro/a.css": "@view-transition{navigation:auto}.anim-at-60{animation-delay:60ms}",
        "sitemap-0.xml": sitemap("", "/es"),
        "_redirects": "/security.txt /.well-known/security.txt 301\n",
    }


def build(test, changes=None):
    """Write the site to a temporary directory; a None value drops the file."""
    content = files()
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
        target.write_text(text, encoding="utf-8")
    return Path(directory.name)


def report(test, module, changes=None):
    """What one check module says about the site with these changes."""
    dist = build(test, changes)
    return module.check(dist, pages.load(dist))
