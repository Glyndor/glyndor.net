import os
import tempfile
import unittest
from pathlib import Path

import check_special
import fixture
import pages


def report(test, changes):
    return fixture.report(test, check_special, changes)


class Special(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(report(self, {}), [])

    def test_the_names_the_build_writes_pass(self):
        changes = {
            "_headers": "/*\n  X-Frame-Options: DENY\n",
            "_redirects": "/blog /es/blog 301\n",
            ".well-known/security.txt": "Contact: https://example.org/\n",
        }
        self.assertEqual(report(self, changes), [])

    def test_worker_routes_and_assetsignore_fail(self):
        changes = {"_worker.js": "x", "_routes.json": "{}", ".assetsignore": "x"}
        self.assertEqual(
            report(self, changes),
            [
                ".assetsignore: not a special file of the deploy",
                "_routes.json: not a special file of the deploy",
                "_worker.js: not a special file of the deploy",
            ],
        )

    def test_another_file_in_well_known_fails(self):
        self.assertEqual(
            report(self, {".well-known/evil.txt": "x"}),
            [".well-known/evil.txt: not a file of the deploy"],
        )

    def test_well_known_as_a_file_fails(self):
        self.assertEqual(report(self, {".well-known": "x"}), [".well-known: is not a folder of the deploy"])

    def test_headers_as_a_folder_fails(self):
        self.assertEqual(report(self, {"_headers/x": "y"}), ["_headers: is not a file of the deploy"])

    def test_a_link_in_the_site_fails(self):
        dist = fixture.build(self, {})
        os.symlink(dist / "index.html", dist / "home.html")
        self.assertEqual(
            check_special.check(dist, pages.load(dist)),
            ["home.html: is a link, which is not allowed"],
        )


    def test_astro_as_a_symlink_to_a_folder_fails(self):
        dist = fixture.build(self, {"_astro/a.css": None})
        (dist / "realdir").mkdir()
        os.symlink(dist / "realdir", dist / "_astro", target_is_directory=True)
        self.assertEqual(
            check_special.check(dist, pages.load(dist)),
            ["_astro: is not a folder of the deploy", "_astro: is a link, which is not allowed"],
        )

    def test_well_known_as_a_symlink_to_a_folder_fails(self):
        dist = fixture.build(self, {})
        (dist / "realdir").mkdir()
        os.symlink(dist / "realdir", dist / ".well-known", target_is_directory=True)
        self.assertEqual(
            check_special.check(dist, pages.load(dist)),
            [".well-known: is not a folder of the deploy", ".well-known: is a link, which is not allowed"],
        )

    def test_headers_as_a_symlink_to_a_file_fails(self):
        dist = fixture.build(self, {})
        (dist / "realfile").write_text("x", encoding="utf-8")
        os.symlink(dist / "realfile", dist / "_headers")
        self.assertEqual(
            check_special.check(dist, pages.load(dist)),
            ["_headers: is not a file of the deploy", "_headers: is a link, which is not allowed"],
        )

    def test_security_txt_as_a_symlink_outside_the_site_fails(self):
        dist = fixture.build(self, {})
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name, "secret.txt")
        target.write_text("x", encoding="utf-8")
        (dist / ".well-known").mkdir()
        os.symlink(target, dist / ".well-known" / "security.txt")
        self.assertEqual(
            check_special.check(dist, pages.load(dist)),
            [
                ".well-known/security.txt: not a file of the deploy",
                ".well-known/security.txt: is a link, which is not allowed",
            ],
        )

    def test_a_symlink_in_a_folder_fails(self):
        dist = fixture.build(self, {})
        (dist / "sub").mkdir()
        os.symlink(dist / "index.html", dist / "sub" / "link")
        self.assertEqual(
            check_special.check(dist, pages.load(dist)),
            ["sub/link: is a link, which is not allowed"],
        )

    def test_a_folder_inside_well_known_fails(self):
        dist = fixture.build(self, {})
        (dist / ".well-known" / "sub").mkdir(parents=True)
        self.assertEqual(
            check_special.check(dist, pages.load(dist)),
            [".well-known/sub: not a file of the deploy"],
        )


if __name__ == "__main__":
    unittest.main()
