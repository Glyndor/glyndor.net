import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check_retired
import fixture
import pages


def site_with(test, files):
    """The findings for a built site with these files; a bytes value is written as it is, not as text."""
    dist = fixture.build(test)
    for name, value in files.items():
        target = Path(dist, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(value, bytes):
            target.write_bytes(value)
        else:
            target.write_text(value, encoding="utf-8")
    return check_retired.check(dist, pages.load(dist))


def block(data, body=""):
    """A blog page whose structured data block is the given text, as it stands."""
    script = f'<script type="application/ld+json">{data}</script>'
    return fixture.page("/blog/a", "en", "/blog/a", "/es/blog/a", script + body)


def post(date, body):
    return block(f'{{"@type":"BlogPosting","datePublished":"{date}"}}', body)


class Retired(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_retired, {}), [])

    def test_a_named_product_fails(self):
        for name in ("klyradb", "Unitpm", "specio", "viden"):
            text = fixture.page("/", "en", "/", "/es", f"<p>{name}</p>")
            self.assertEqual(len(fixture.report(self, check_retired, {"index.html": text})), 1, name)

    def test_a_longer_word_passes(self):
        text = fixture.page("/es", "es", "/", "/es", "<p>no dividen exacto</p>")
        self.assertEqual(fixture.report(self, check_retired, {"es.html": text}), [])

    def test_a_path_fails(self):
        self.assertEqual(len(fixture.report(self, check_retired, {"_astro/specio.abc.webp": "x"})), 1)

    def test_an_old_post_may_name_one(self):
        self.assertEqual(fixture.report(self, check_retired, {"blog/a.html": post("2026-08-01", "viden")}), [])

    def test_a_new_post_may_not(self):
        self.assertEqual(len(fixture.report(self, check_retired, {"blog/a.html": post("2027-01-01", "viden")})), 1)

    def test_an_old_post_in_an_array_may_name_one(self):
        data = '[{"@type":"BlogPosting","datePublished":"2026-08-01"}]'
        self.assertEqual(fixture.report(self, check_retired, {"blog/a.html": block(data, "viden")}), [])

    def test_an_old_post_in_a_graph_may_name_one(self):
        data = '{"@graph":[{"@type":"BlogPosting","datePublished":"2026-08-01"}]}'
        self.assertEqual(fixture.report(self, check_retired, {"blog/a.html": block(data, "viden")}), [])

    def test_invalid_structured_data_names_the_product(self):
        data = '{"@type":"BlogPosting","datePublished":}'
        self.assertEqual(
            fixture.report(self, check_retired, {"blog/a.html": block(data, "viden")}),
            ["blog/a.html: names the retired product viden"],
        )

    def test_a_path_inside_a_longer_word_passes(self):
        text = fixture.page("/es/evidencia", "es", "/", "/es", "<p>la evidencia</p>")
        self.assertEqual(fixture.report(self, check_retired, {"es/evidencia.html": text}), [])

    def test_a_path_that_is_a_retired_word_fails(self):
        text = fixture.page("/es/viden", "es", "/", "/es", "<p>ok</p>")
        self.assertEqual(
            fixture.report(self, check_retired, {"es/viden.html": text}),
            ["es/viden.html: path names a retired product"],
        )

    def test_a_retired_word_in_text_fails(self):
        text = fixture.page("/", "en", "/", "/es", "<p>Viden, the extension</p>")
        self.assertEqual(
            fixture.report(self, check_retired, {"index.html": text}),
            ["index.html: names the retired product Viden"],
        )

    def test_a_retired_word_before_a_hyphen_fails(self):
        text = fixture.page("/", "en", "/", "/es", "<p>specio-like</p>")
        self.assertEqual(
            fixture.report(self, check_retired, {"index.html": text}),
            ["index.html: names the retired product specio"],
        )

    def test_a_word_inside_another_word_in_text_passes(self):
        text = fixture.page("/", "en", "/", "/es", "<p>inspeccion</p>")
        self.assertEqual(fixture.report(self, check_retired, {"index.html": text}), [])

    def test_a_retired_name_in_an_svg_fails(self):
        changes = {"_astro/logo.svg": "<svg><title>UnitPM</title></svg>"}
        self.assertEqual(
            fixture.report(self, check_retired, changes),
            ["_astro/logo.svg: names the retired product UnitPM"],
        )

    def test_a_name_in_any_file_fails(self):
        for name in ("_astro/app.js.map", "a.mjs", "b.HTM", "notes"):
            with self.subTest(name=name):
                self.assertEqual(
                    site_with(self, {name: "viden"}),
                    [f"{name}: names the retired product viden"],
                )

    def test_a_name_in_upper_or_mixed_case_fails(self):
        self.assertEqual(
            site_with(self, {"notes.txt": "KlyraDB"}),
            ["notes.txt: names the retired product KlyraDB"],
        )

    def test_a_name_in_an_iso_8859_1_file_fails(self):
        content = b"<svg><title>\xe9 Viden</title></svg>"
        self.assertEqual(
            site_with(self, {"_astro/logo.svg": content}),
            ["_astro/logo.svg: names the retired product Viden"],
        )

    def test_a_name_across_a_chunk_border_fails(self):
        for size in range(1, 13):
            with self.subTest(size=size), mock.patch.object(check_retired, "CHUNK", size):
                findings = site_with(self, {"x.txt": "..specio..", "y.txt": "aspecio"})
                self.assertEqual(findings, ["x.txt: names the retired product specio"])

    def test_an_empty_file_passes(self):
        self.assertEqual(site_with(self, {"empty.txt": ""}), [])

    def test_a_symbolic_link_is_not_followed(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name, "outside.txt")
        target.write_text("viden", encoding="utf-8")
        dist = fixture.build(self)
        os.symlink(target, Path(dist, "link.txt"))
        self.assertEqual(check_retired.check(dist, pages.load(dist)), [])

    def test_old_post_data_on_a_page_that_is_not_a_post_does_not_exempt_it(self):
        script = '<script type="application/ld+json">{"@type":"BlogPosting","datePublished":"2026-08-01"}</script>'
        for name, path in (("index.html", "/"), ("projects/podup.html", "/projects/podup")):
            with self.subTest(name=name):
                text = fixture.page(path, "en", path, "/es", script + "<p>viden</p>")
                self.assertEqual(
                    fixture.report(self, check_retired, {name: text}),
                    [f"{name}: names the retired product viden"],
                )

    def test_an_old_post_in_either_locale_may_name_one(self):
        for name in ("blog/a.html", "es/blog/a.html"):
            with self.subTest(name=name):
                self.assertEqual(fixture.report(self, check_retired, {name: post("2026-08-01", "viden")}), [])


if __name__ == "__main__":
    unittest.main()
