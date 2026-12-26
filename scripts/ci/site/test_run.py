import contextlib
import io
import os
import tempfile
import types
import unittest
from unittest import mock
from pathlib import Path

import check_headers
import fixture
import pages
import run

ROOT = Path(__file__).resolve().parents[3]
HEADERS = (ROOT / "public" / "_headers").read_text(encoding="utf-8")
LINE = len(HEADERS.splitlines()) + 1


def capture(arguments):
    """The exit status of main and the lines it printed."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        status = run.main(arguments)
    return status, output.getvalue().splitlines()


class Run(unittest.TestCase):
    def setUp(self):
        # The lists of the site are the real ones; these tests build the fixture site, whose lists are its own.
        for name, value in (("PAGES", fixture.SITE_PAGES), ("DIGESTS", fixture.SCRIPTS)):
            patcher = mock.patch.object(run, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_a_good_site_exits_zero(self):
        dist = fixture.build(self, {"_headers": HEADERS})
        self.assertEqual(run.run(dist), [])
        self.assertEqual(run.main([str(dist)]), 0)

    def test_a_broken_site_exits_one(self):
        self.assertEqual(run.main([str(fixture.build(self, {"_headers": None}))]), 1)

    def test_an_empty_directory_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(run.main([directory]), 1)

    def test_a_missing_directory_is_a_finding(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = str(Path(directory, "missing"))
            self.assertEqual(
                capture([missing]),
                (1, [f"{missing}: no built pages", "site checks: 1 problem(s)"]),
            )

    def test_no_argument_and_no_dist_folder_is_a_finding(self):
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as directory:
            os.chdir(directory)
            try:
                result = capture([])
            finally:
                os.chdir(previous)
        self.assertEqual(result, (1, ["dist: no built pages", "site checks: 1 problem(s)"]))

    def test_an_iframe_in_the_body_is_refused_by_the_run(self):
        dist = fixture.build(self, {"index.html": fixture.page("/", "en", "/", "/es", "<iframe></iframe>")})
        self.assertIn("index.html: element <iframe> is not in the list of the site", run.run(dist))

    def test_an_upper_case_img_from_another_host_is_refused_by_the_run_today(self):
        body = '<p title="<!--"><IMG SRC="https://evil.example/x.png"></p><!-- -->'
        dist = fixture.build(self, {"index.html": fixture.page("/", "en", "/", "/es", body)})
        self.assertIn("index.html: https://evil.example/x.png is not served by this site", run.run(dist))

    def test_a_malformed_headers_line_is_reported_once(self):
        dist = fixture.build(self, {"_headers": HEADERS + "  Cache-Control\n"})
        self.assertEqual(
            capture([str(dist)]),
            (
                1,
                [
                    "_headers: nothing accounts for this file",
                    "_headers: is a file of public/ and differs from it",
                    f"_headers:{LINE}: not a 'Name: value' line",
                    "site checks: 3 problem(s)",
                ],
            ),
        )

    def test_an_empty_directory_says_no_built_pages(self):
        with tempfile.TemporaryDirectory() as directory:
            status, lines = capture([directory])
        self.assertEqual(status, 1)
        self.assertIn(f"{directory}: no built pages", lines)

    def test_only_unreadable_pages_are_named_not_called_absent(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "bad.html").write_bytes(b"<html>\xff</html>")
            status, lines = capture([directory])
        self.assertEqual(status, 1)
        self.assertIn("bad.html: not valid UTF-8", lines)
        self.assertNotIn(f"{directory}: no built pages", lines)

    @unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
    def test_a_dangling_link_is_one_finding_and_the_valid_page_is_still_checked(self):
        dist = fixture.build(self, {"index.html": fixture.page("/", "en", "/", "/es", "<h3>x</h3>")})
        os.symlink(dist / "gone.html", dist / "broken.html")
        status, lines = capture([str(dist)])
        self.assertEqual(status, 1)
        self.assertIn("broken.html: could not be read", lines)
        self.assertIn("index.html: heading level h3 follows h1", lines)
        self.assertTrue(lines[-1].startswith("site checks: "))
        self.assertNotIn("pages: could not load", "\n".join(lines))

    @unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
    def test_a_link_to_a_page_outside_the_folder_is_only_a_finding(self):
        dist = fixture.build(self)
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        Path(outside.name, "outside.html").write_text("<html><h3>x</h3></html>", encoding="utf-8")
        os.symlink(Path(outside.name, "outside.html"), dist / "leak.html")
        status, lines = capture([str(dist)])
        self.assertEqual(status, 1)
        self.assertIn("leak.html: a link that leaves the built folder", lines)
        self.assertFalse([line for line in lines if line.startswith("leak.html: heading")])

    def test_a_load_that_raises_is_one_finding(self):
        def load(dist):
            raise ValueError("detail that must not be printed")

        original = pages.load
        self.addCleanup(setattr, pages, "load", original)
        pages.load = load
        self.assertEqual(
            capture([str(fixture.build(self))]),
            (1, ["pages: could not load (ValueError)", "site checks: 1 problem(s)"]),
        )

    def test_a_check_that_raises_is_a_finding_and_the_others_still_run(self):
        def check(dist, built):
            raise ValueError("detail that must not be printed")

        broken = types.ModuleType("broken_check")
        broken.check = check
        self.addCleanup(setattr, run, "CHECKS", run.CHECKS)
        run.CHECKS = (broken, check_headers)
        dist = fixture.build(self, {"_headers": None})
        self.assertEqual(
            capture([str(dist)]),
            (
                1,
                [
                    "_headers: is a file of public/ and is missing from the build",
                    "broken_check: could not run: ValueError",
                    "_headers: missing",
                    "site checks: 3 problem(s)",
                ],
            ),
        )

    def test_a_worker_file_next_to_the_repository_headers_fails(self):
        dist = fixture.build(self, {"_headers": HEADERS, "_worker.js": "x"})
        self.assertEqual(run.run(dist), ["_worker.js: is not a name the deploy accepts"])

    def test_a_hostile_redirect_next_to_the_repository_headers_fails(self):
        dist = fixture.build(self, {"_headers": HEADERS, "_redirects": "/blog https://evil.example/ 301\n"})
        self.assertIn(
            "_redirects:1: not in the list of the site; add it to RULES in check_redirects.py", run.run(dist)
        )


if __name__ == "__main__":
    unittest.main()
