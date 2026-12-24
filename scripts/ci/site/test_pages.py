import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import fixture
import pages
import run


def guarded_site(test):
    """A built site in its own folder, with secret.txt written beside it, outside the site."""
    outer = tempfile.TemporaryDirectory()
    test.addCleanup(outer.cleanup)
    dist = Path(outer.name, "site")
    shutil.copytree(fixture.build(test), dist)
    Path(outer.name, "secret.txt").write_text("secret", encoding="utf-8")
    return dist


class Urls(unittest.TestCase):
    def test_built_names_become_served_paths(self):
        self.assertEqual(pages.url_of("index.html"), "/")
        self.assertEqual(pages.url_of("es.html"), "/es")
        self.assertEqual(pages.url_of("es/index.html"), "/es")
        self.assertEqual(pages.url_of("blog/2.html"), "/blog/2")

    def test_only_paths_served_without_redirect_resolve(self):
        dist = fixture.build(self)
        self.assertEqual(pages.resolve(dist, "/"), dist / "index.html")
        self.assertEqual(pages.resolve(dist, "/es"), dist / "es.html")
        self.assertEqual(pages.resolve(dist, "/_astro/a.css"), dist / "_astro" / "a.css")
        self.assertIsNone(pages.resolve(dist, "/es.html"))
        self.assertIsNone(pages.resolve(dist, "/es/"))
        self.assertIsNone(pages.resolve(dist, "/missing"))

    def test_a_path_leaving_the_built_folder_is_not_served(self):
        dist = guarded_site(self)
        self.assertIsNone(pages.resolve(dist, "/../secret.txt"))
        self.assertIsNone(pages.resolve(dist, "/_astro/../../secret.txt"))

    def test_percent_escapes_are_decoded_before_the_folder_check(self):
        dist = guarded_site(self)
        self.assertIsNone(pages.resolve(dist, "/%2e%2e/secret.txt"))
        self.assertIsNone(pages.resolve(dist, "/_astro/%2e%2e/%2e%2e/secret.txt"))

    def test_a_nul_byte_is_not_served(self):
        self.assertIsNone(pages.resolve(guarded_site(self), "/a%00b"))

    def test_a_backslash_is_not_served(self):
        dist = guarded_site(self)
        (dist / "a\\b").write_text("x", encoding="utf-8")
        self.assertIsNone(pages.resolve(dist, "/a\\b"))

    @unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
    def test_a_link_pointing_outside_the_built_folder_is_not_served(self):
        dist = guarded_site(self)
        os.symlink(dist.parent / "secret.txt", dist / "leak.txt")
        self.assertIsNone(pages.resolve(dist, "/leak.txt"))

    @unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
    def test_a_link_pointing_inside_the_built_folder_is_served(self):
        dist = guarded_site(self)
        os.symlink(dist / "_astro" / "a.css", dist / "inside.txt")
        self.assertEqual(pages.resolve(dist, "/inside.txt"), dist / "inside.txt")

    def test_a_page_that_is_not_utf8_is_left_out_and_named(self):
        dist = fixture.build(self)
        (dist / "bad.html").write_bytes(b"<html>\xff</html>")
        result = pages.load(dist)
        self.assertNotIn("bad.html", {page.name for page in result})
        self.assertIn("es.html", {page.name for page in result})
        self.assertEqual(result.unreadable, ["bad.html: not valid UTF-8"])

    def test_a_page_with_a_byte_order_mark_is_read(self):
        dist = fixture.build(self)
        page = Path(dist, "es.html")
        page.write_bytes("\ufeff".encode("utf-8") + page.read_bytes())
        result = pages.load(dist)
        self.assertIn("es.html", {p.name for p in result})
        self.assertEqual(result.unreadable, [])

    def test_a_page_that_is_not_utf8_is_one_finding_and_the_run_goes_on(self):
        dist = fixture.build(self, {"index.html": fixture.page("/", "en", "/", "/es", "<h3>x</h3>")})
        (dist / "bad.html").write_bytes(b"<html>\xff</html>")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = run.main([str(dist)])
        lines = output.getvalue().splitlines()
        self.assertEqual(status, 1)
        self.assertIn("bad.html: not valid UTF-8", lines)
        self.assertIn("index.html: heading level h3 follows h1", lines)
        self.assertFalse([line for line in lines if "could not run" in line])

    def test_a_path_that_stays_inside_resolves_like_its_normal_form(self):
        dist = guarded_site(self)
        self.assertEqual(
            pages.resolve(dist, "/_astro/../index.html"),
            pages.resolve(dist, "/index.html"),
        )
        self.assertEqual(pages.resolve(dist, "/_astro/../_astro/a.css"), dist / "_astro" / "a.css")
        self.assertEqual(pages.resolve(dist, "/"), dist / "index.html")
        self.assertEqual(pages.resolve(dist, "/es"), dist / "es.html")

    def test_references_leaving_the_site_are_ignored(self):
        self.assertIsNone(pages.internal_path("https://github.com/Glyndor", "/"))
        self.assertIsNone(pages.internal_path("#main", "/"))
        self.assertIsNone(pages.internal_path("data:image/png;base64,AA", "/"))
        self.assertIsNone(pages.internal_path("https://glyndor.net.example.org/x", "/"))
        self.assertEqual(pages.internal_path("https://glyndor.net", "/"), "/")
        self.assertEqual(pages.internal_path("2", "/blog/3"), "/blog/2")

    def test_this_site_over_the_other_scheme_is_internal(self):
        self.assertEqual(pages.internal_path("http://glyndor.net/es", "/"), "/es")

    def test_a_host_that_only_contains_this_site_is_external(self):
        self.assertIsNone(pages.internal_path("https://glyndor.net.evil.example/x", "/"))
        self.assertIsNone(pages.internal_path("https://notglyndor.net/x", "/"))
        self.assertIsNone(pages.internal_path("http://glyndor.net.evil.example/x", "/"))

    def test_a_protocol_relative_reference_to_this_site_is_internal(self):
        self.assertEqual(pages.internal_path("//glyndor.net/gone", "/"), "/gone")

    def test_this_site_with_its_default_port_or_in_capitals_is_internal(self):
        self.assertEqual(pages.internal_path("https://glyndor.net:443/", "/"), "/")
        self.assertEqual(pages.internal_path("HTTPS://GLYNDOR.NET/gone", "/"), "/gone")

    def test_this_site_on_another_port_is_external(self):
        self.assertIsNone(pages.internal_path("https://glyndor.net:8443/x", "/"))

    def test_another_host_written_protocol_relative_is_external(self):
        self.assertIsNone(pages.internal_path("//example.org/x", "/"))

    def test_load_reads_tags_and_blocks(self):
        loaded = {p.name: p for p in pages.load(fixture.build(self))}
        self.assertEqual(loaded["es.html"].url, "/es")
        self.assertEqual(loaded["es.html"].find("html")[0]["lang"], "es")
        self.assertEqual(loaded["es.html"].blocks[0][2], fixture.SCRIPT)


def make_unreadable(test, path):
    """Remove read permission from path, or skip the test where that does not stop reading."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        test.skipTest("root reads files whatever their mode")
    os.chmod(path, 0)
    test.addCleanup(os.chmod, path, 0o644)
    if os.access(path, os.R_OK):
        test.skipTest("this filesystem does not enforce file modes")


@unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
class Loading(unittest.TestCase):
    def test_a_dangling_link_is_named_and_the_others_are_read(self):
        dist = fixture.build(self)
        os.symlink(dist / "gone.html", dist / "broken.html")
        result = pages.load(dist)
        self.assertEqual(result.unreadable, ["broken.html: could not be read"])
        self.assertIn("es.html", {page.name for page in result})

    def test_a_page_without_read_permission_is_named_and_the_others_are_read(self):
        dist = fixture.build(self)
        locked = Path(dist, "locked.html")
        locked.write_text(fixture.page("/locked", "en", "/", "/es"), encoding="utf-8")
        make_unreadable(self, locked)
        result = pages.load(dist)
        self.assertEqual(result.unreadable, ["locked.html: could not be read"])
        self.assertIn("es.html", {page.name for page in result})

    def test_a_link_to_a_page_outside_the_folder_is_not_read(self):
        dist = fixture.build(self)
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name, "outside.html")
        target.write_text("<html><h3>x</h3></html>", encoding="utf-8")
        os.symlink(target, dist / "leak.html")
        result = pages.load(dist)
        self.assertEqual(result.unreadable, ["leak.html: a link that leaves the built folder"])
        self.assertNotIn("leak.html", {page.name for page in result})

    def test_a_link_to_a_page_inside_the_folder_is_read(self):
        dist = fixture.build(self)
        os.symlink(dist / "es.html", dist / "alias.html")
        result = pages.load(dist)
        self.assertEqual(result.unreadable, [])
        self.assertIn("alias.html", {page.name for page in result})

    def test_a_second_load_does_not_carry_the_first_names(self):
        first = fixture.build(self)
        Path(first, "bad.html").write_bytes(b"\xff")
        second = fixture.build(self)
        first_result = pages.load(first)
        second_result = pages.load(second)
        self.assertEqual(second_result.unreadable, [])
        self.assertEqual(first_result.unreadable, ["bad.html: not valid UTF-8"])


if __name__ == "__main__":
    unittest.main()
