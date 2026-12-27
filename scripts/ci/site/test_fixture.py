import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import fixture


class Names(unittest.TestCase):
    def assertRefused(self, name):
        # A folder made for this test alone: the escaped names are looked for in it, never in a shared temporary folder.
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        saved = tempfile.tempdir
        tempfile.tempdir = private.name
        self.addCleanup(setattr, tempfile, "tempdir", saved)
        parent = Path(private.name)
        with self.assertRaises(ValueError) as caught:
            fixture.build(self, {name: "<p>x</p>"})
        self.assertIn(name, str(caught.exception))
        self.assertFalse((parent / "escaped.html").exists())
        self.assertFalse((parent / "x").exists())

    def test_name_leaving_the_folder_by_dot_dot_is_refused(self):
        self.assertRefused("../escaped.html")

    def test_name_leaving_the_folder_after_a_subfolder_is_refused(self):
        self.assertRefused("a/../../x")

    def test_absolute_name_is_refused(self):
        self.assertRefused("/etc/hosts")

    def test_nested_name_that_stays_inside_is_written(self):
        dist = fixture.build(self, {"es/a/b.html": "<p>b</p>"})
        self.assertEqual((dist / "es" / "a" / "b.html").read_text(encoding="utf-8"), "<p>b</p>")


class Sitemap(unittest.TestCase):
    def test_path_is_escaped_for_xml(self):
        self.assertIn("<loc>https://glyndor.net/a&amp;b</loc>", fixture.sitemap("/a&b"))

    def test_whole_sitemap_with_special_characters_parses(self):
        text = fixture.sitemap("/a&b", "/c<d>", "/e'f\"g")
        urls = ElementTree.fromstring(text).findall("url/loc")
        self.assertEqual(
            [url.text for url in urls],
            [
                "https://glyndor.net/a&b",
                "https://glyndor.net/c<d>",
                "https://glyndor.net/e'f\"g",
            ],
        )


if __name__ == "__main__":
    unittest.main()
