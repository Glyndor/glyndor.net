import os
import tempfile
import unittest
from pathlib import Path

import check_files
import fixture
import pages

ROOT = Path(__file__).resolve().parents[3]
ICON = Path(fixture.PUBLIC, "icon.png").read_bytes()
NOTHING = "nothing accounts for this file"
NAME = "is not a name the deploy accepts"
SCRIPT = "is a script or module, which the site ships none of"
OUTSIDE = "holds a character outside [A-Za-z0-9._/-]"
PAGE = fixture.page("/", "en", "/", "/es")
POLICY = Path(fixture.PUBLIC, ".well-known", "mta-sts.txt").read_bytes()
POLICY_FILE = ".well-known/mta-sts.txt"
POLICY_NOT_PUBLIC = [
    f"{POLICY_FILE}: {NOTHING}",
    f"{POLICY_FILE}: is a file of public/ and differs from it",
]


def check(test, changes):
    dist = fixture.build(test, changes)
    return check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES)


def css_link(name):
    return fixture.page("/", "en", "/", "/es", f'<img src="/_astro/{name}" alt="">')


CASES = {
    "a js file in _astro": (
        {
            "index.html": fixture.page("/", "en", "/", "/es", '<script src="/_astro/evil.js"></script>'),
            "_astro/evil.js": "x",
        },
        ["_astro/evil.js: " + SCRIPT],
    ),
    "a js file at the root": ({"evil.js": "x"}, ["evil.js: " + SCRIPT]),
    "an mjs file": ({"_astro/evil.mjs": "x"}, ["_astro/evil.mjs: " + SCRIPT]),
    "a wasm file": ({"_astro/evil.B2Fu0zNf.wasm": "x"}, ["_astro/evil.B2Fu0zNf.wasm: " + SCRIPT]),
    "a map file": ({"_astro/a.B2Fu0zNf.css.map": "x"}, ["_astro/a.B2Fu0zNf.css.map: " + NOTHING]),
    "a page in upper case": (
        {"INDEX.HTML": PAGE},
        ["INDEX.HTML: " + NOTHING, "index.html: differs from INDEX.HTML only by case"],
    ),
    "a page with a segment in upper case": (
        {"Blog/post.html": PAGE},
        [
            'Blog/post.html: is not in the list of the site\'s pages; '
            'add the line "Blog/post.html" to PAGES in site_pages.py'
        ],
    ),
    "a file without an extension": ({"privacy": PAGE}, ["privacy: " + NOTHING]),
    "a public file changed by one byte": (
        {"icon.png": ICON[:-1] + bytes([ICON[-1] ^ 1])},
        ["icon.png: " + NOTHING, "icon.png: is a file of public/ and differs from it"],
    ),
    "a public file missing": ({"icon.png": None}, ["icon.png: is a file of public/ and is missing from the build"]),
    "an Astro component style name": (
        {
            "_astro/Header.astro_astro_type_style_index_0_lang.Dk2Mq9Zx.css": "x",
            "index.html": css_link("Header.astro_astro_type_style_index_0_lang.Dk2Mq9Zx.css"),
        },
        [],
    ),
    "an avif image that a page refers to": (
        {"_astro/hero.Ab12Cd34.avif": "x", "index.html": css_link("hero.Ab12Cd34.avif")},
        [],
    ),
    "an svg elsewhere in _astro": ({"_astro/x.Ab12Cd34.svg": "x"}, ["_astro/x.Ab12Cd34.svg: " + NOTHING]),
    "an extra page in both languages": (
        {"evil.html": PAGE, "es/evil.html": PAGE},
        [
            "es/evil.html: is not in the list of the site's pages; "
            'add the line "es/evil.html" to PAGES in site_pages.py',
            "evil.html: is not in the list of the site's pages; "
            'add the line "evil.html" to PAGES in site_pages.py',
        ],
    ),
    "a page of the list that is removed": (
        {"es.html": None},
        [
            "es.html: is in the list of the site's pages and missing from the build; "
            'remove the line "es.html" from PAGES in site_pages.py'
        ],
    ),
    "an asset named only in a comment": (
        {
            "_astro/evil.Ab12Cd34.webp": "x",
            "index.html": fixture.page("/", "en", "/", "/es", "<!-- /_astro/evil.Ab12Cd34.webp -->"),
        },
        ["_astro/evil.Ab12Cd34.webp: " + NOTHING],
    ),
    "a gif, which the site does not use": (
        {"_astro/a.Ab12Cd34.gif": "x", "index.html": css_link("a.Ab12Cd34.gif")},
        ["_astro/a.Ab12Cd34.gif: " + NOTHING],
    ),
    "an asset name with two dots in a row": (
        {"_astro/a..b.Ab12Cd34.css": "x"},
        ["_astro/a..b.Ab12Cd34.css: " + NOTHING],
    ),
    "an asset that no page refers to": ({"_astro/gone.B2Fu0zNf.webp": "x"}, ["_astro/gone.B2Fu0zNf.webp: " + NOTHING]),
    "an asset in a folder of _astro": (
        {"_astro/sub/x.B2Fu0zNf.webp": "x"},
        ["_astro/sub/x.B2Fu0zNf.webp: " + NOTHING],
    ),
    "a case twin of a page": (
        {"ES.html": fixture.page("/es", "es", "/", "/es")},
        [
            'ES.html: is not in the list of the site\'s pages; add the line "ES.html" to PAGES in site_pages.py',
            "es.html: differs from ES.html only by case",
        ],
    ),
    "a page that is not valid UTF-8": ({"bad.html": b"<html>\xff</html>"}, ["bad.html: " + NOTHING]),
    "a name with a blank": ({"my page.html": PAGE}, [f"my page.html: {OUTSIDE}"]),
    "a name with %2e": ({"a%2eb.html": PAGE}, [f"a%2eb.html: {OUTSIDE}"]),
    "a page that starts with a byte order mark": (
        {"index.html": b"\xef\xbb\xbf" + PAGE.encode("utf-8")},
        ["index.html: " + NOTHING],
    ),
    "a file named like a worker": (
        {"_worker.js": "x", "_routes.json": "{}", ".assetsignore": "x"},
        [
            ".assetsignore: " + NAME,
            "_routes.json: " + NAME,
            "_worker.js: " + NAME,
        ],
    ),
    "a file inside .well-known": ({".well-known/evil.txt": "x"}, [".well-known/evil.txt: " + NAME]),
    "a regular file named .well-known": (
        {".well-known/security.txt": None, ".well-known/mta-sts.txt": None, ".well-known": "x"},
        [".well-known: " + NAME, ".well-known/mta-sts.txt: is a file of public/ and is missing from the build"],
    ),
    "_headers as a folder": (
        {"_headers": None, "_headers/x": "y"},
        [
            "_headers: " + NAME,
            "_headers/x: " + NAME,
            "_headers: is a file of public/ and is missing from the build",
        ],
    ),
    "the generated sitemap index": ({"sitemap-index.xml": "x"}, []),
    "the generated security.txt": ({".well-known/security.txt": "x"}, []),
    "the generated llms.txt": ({"llms.txt": "x"}, []),
    "the generated rss.xml": ({"rss.xml": "x"}, []),
    "the generated es/rss.xml": ({"es/rss.xml": "x"}, []),
    "an unknown file beside the generated feeds": (
        {"rss.xml": "x", "es/rss.xml": "x", "llms-extra.txt": "x"},
        ["llms-extra.txt: " + NOTHING],
    ),
    "an asset that a page refers to": (
        {"_astro/b.C3Hk9Lm2.webp": "x", "index.html": css_link("b.C3Hk9Lm2.webp")},
        [],
    ),
}


class Files(unittest.TestCase):
    def test_the_fixture_site_passes(self):
        self.assertEqual(check(self, {}), [])

    def test_the_table_of_hostile_and_accepted_files(self):
        for label, (changes, expected) in CASES.items():
            with self.subTest(label):
                self.assertEqual(check(self, changes), expected)

    def test_an_empty_folder_fails(self):
        dist = fixture.build(self, {})
        (dist / "empty").mkdir()
        self.assertEqual(
            check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES),
            ["empty: is an empty folder"],
        )

    def test_an_empty_folder_inside_well_known_fails(self):
        dist = fixture.build(self, {})
        (dist / ".well-known" / "sub").mkdir(parents=True)
        self.assertEqual(
            check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES),
            [".well-known/sub: is not a name the deploy accepts"],
        )

    def test_a_link_fails(self):
        dist = fixture.build(self, {})
        os.symlink(dist / "index.html", dist / "link.html")
        self.assertEqual(
            check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES),
            ["link.html: is a link, which is not allowed"],
        )

    def test_a_link_to_a_folder_fails(self):
        dist = fixture.build(self, {"_astro/a.B2Fu0zNf.css": None})
        (dist / "realdir").mkdir()
        os.symlink(dist / "realdir", dist / "_astro", target_is_directory=True)
        self.assertEqual(
            check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES),
            ["_astro: is a link, which is not allowed", "realdir: is an empty folder"],
        )

    def test_a_link_to_a_file_outside_the_site_fails(self):
        dist = fixture.build(self, {})
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name, "secret.txt")
        target.write_text("x", encoding="utf-8")
        (dist / ".well-known" / "security.txt").unlink()
        os.symlink(target, dist / ".well-known" / "security.txt")
        self.assertEqual(
            check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES),
            [".well-known/security.txt: is a link, which is not allowed"],
        )

    def test_a_public_file_outside_the_list_is_refused_although_dist_holds_the_same_bytes(self):
        cases = {
            "_worker.js": NAME,
            "_routes.json": NAME,
            ".assetsignore": NAME,
            "x.js": SCRIPT,
            "X.JS": SCRIPT,
            "new.txt": NOTHING,
            ".well-known/other": NAME,
            "_astro/a.12345678.css": NOTHING,
        }
        for name, dist_message in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as public:
                for source in fixture.PUBLIC.rglob("*"):
                    if source.is_file():
                        target = Path(public, source.relative_to(fixture.PUBLIC))
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(source.read_bytes())
                Path(public, name).parent.mkdir(parents=True, exist_ok=True)
                Path(public, name).write_bytes(b"same bytes")
                dist = fixture.build(self, {name: b"same bytes"})
                self.assertEqual(
                    check_files.check(dist, pages.load(dist), Path(public), fixture.SITE_PAGES),
                    [
                        f"{name}: {dist_message}" if dist_message != NOTHING else f"{name}: {NOTHING}",
                        f"{name}: is a file of public/ that is not in the list of the site; add it to PUBLIC_FILES",
                    ],
                )

    def public_with(self, name, data):
        """A copy of the repository's public/ with one file replaced."""
        public = tempfile.TemporaryDirectory()
        self.addCleanup(public.cleanup)
        for source in fixture.PUBLIC.rglob("*"):
            if source.is_file():
                target = Path(public.name, source.relative_to(fixture.PUBLIC))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(source.read_bytes())
        Path(public.name, name).write_bytes(data)
        return Path(public.name)

    def test_a_flag_with_a_script_is_refused_in_public_and_in_dist(self):
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        dist = fixture.build(self, {"flags/en.svg": svg})
        self.assertEqual(
            check_files.check(dist, pages.load(dist), self.public_with("flags/en.svg", svg), fixture.SITE_PAGES),
            [
                "flags/en.svg: " + NOTHING,
                "flags/en.svg: has other bytes than its pinned sha256; look at it and put its digest in the list",
            ],
        )

    def test_a_changed_flag_is_refused_in_public_and_in_dist(self):
        real = Path(fixture.PUBLIC, "flags/en.svg").read_bytes()
        changed = real[:-1] + bytes([real[-1] ^ 1])
        dist = fixture.build(self, {"flags/en.svg": changed})
        self.assertEqual(
            check_files.check(dist, pages.load(dist), self.public_with("flags/en.svg", changed), fixture.SITE_PAGES),
            [
                "flags/en.svg: " + NOTHING,
                "flags/en.svg: has other bytes than its pinned sha256; look at it and put its digest in the list",
            ],
        )

    def test_the_real_flags_pass(self):
        dist = fixture.build(self, {})
        self.assertEqual(check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES), [])

    def test_the_real_build_passes(self):
        if not (ROOT / "dist").is_dir():
            self.skipTest("the build is not in the repository")
        self.assertEqual(
            check_files.check(ROOT / "dist", pages.load(ROOT / "dist"), fixture.PUBLIC),
            [],
        )


    def test_an_asset_that_a_linked_stylesheet_refers_to_is_accounted(self):
        changes = {
            "_astro/a.B2Fu0zNf.css": "@view-transition{navigation:auto}a{background:url(/_astro/img.Ab12Cd34.webp)}",
            "_astro/img.Ab12Cd34.webp": "x",
        }
        self.assertEqual(check(self, changes), [])

    def test_an_asset_that_an_unlinked_stylesheet_refers_to_is_refused(self):
        changes = {
            "_astro/d.Ab12Cd34.css": "a{background:url(/_astro/img2.Ab12Cd34.webp)}",
            "_astro/img2.Ab12Cd34.webp": "x",
        }
        self.assertEqual(
            check(self, changes),
            ["_astro/d.Ab12Cd34.css: " + NOTHING, "_astro/img2.Ab12Cd34.webp: " + NOTHING],
        )

    def test_the_favicon_is_required(self):
        dist = fixture.build(self, {"favicon.ico": None})
        self.assertEqual(
            check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES),
            ["favicon.ico: is a file of public/ and is missing from the build"],
        )

    def test_the_policy_is_required(self):
        dist = fixture.build(self, {POLICY_FILE: None})
        self.assertEqual(
            check_files.check(dist, pages.load(dist), fixture.PUBLIC, fixture.SITE_PAGES),
            [f"{POLICY_FILE}: is a file of public/ and is missing from the build"],
        )

    def test_a_policy_in_testing_mode_is_refused(self):
        changes = {POLICY_FILE: POLICY.replace(b"mode: enforce", b"mode: testing")}
        self.assertEqual(check(self, changes), POLICY_NOT_PUBLIC)

    def test_a_policy_without_the_mx_line_is_refused(self):
        changes = {POLICY_FILE: POLICY.replace(b"mx: *.mx.cloudflare.net\n", b"")}
        self.assertEqual(check(self, changes), POLICY_NOT_PUBLIC)

    def test_a_policy_with_another_host_is_refused(self):
        changes = {POLICY_FILE: POLICY.replace(b"*.mx.cloudflare.net", b"*.mx.example.net")}
        self.assertEqual(check(self, changes), POLICY_NOT_PUBLIC)

    def test_a_renamed_png_as_the_favicon_is_refused(self):
        dist = fixture.build(self, {"favicon.ico": ICON})
        self.assertEqual(
            check_files.check(dist, pages.load(dist), self.public_with("favicon.ico", ICON), fixture.SITE_PAGES),
            ["favicon.ico: is not an icon, its first four bytes are not 00 00 01 00"],
        )


if __name__ == "__main__":
    unittest.main()
