import os
import tempfile
import time
import unittest
from pathlib import Path

import check_structure
import fixture
import pages


def english(test, body):
    return fixture.report(test, check_structure, {"index.html": fixture.page("/", "en", "/", "/es", body)})


class Structure(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_structure, {}), [])

    def test_a_second_h1_fails(self):
        self.assertEqual(english(self, "<h1>b</h1>"), ["index.html: 2 h1 elements, expected 1"])

    def test_no_h1_fails(self):
        text = fixture.page("/", "en", "/", "/es").replace("<h1>Title</h1>", "")
        self.assertEqual(len(fixture.report(self, check_structure, {"index.html": text})), 1)

    def test_a_skipped_level_fails(self):
        self.assertEqual(english(self, "<h3>b</h3>"), ["index.html: heading level h3 follows h1"])

    def test_wrong_language_fails(self):
        text = fixture.page("/es", "en", "/", "/es")
        self.assertEqual(fixture.report(self, check_structure, {"es.html": text}), ["es.html: lang is not es"])

    def test_image_without_size_fails(self):
        self.assertEqual(
            english(self, '<img src="/a" alt>'), ["index.html: img /a lacks width, height"]
        )

    def test_image_with_empty_size_fails(self):
        self.assertEqual(
            english(self, '<img src="/a" alt="" width="" height="">'),
            ["index.html: img /a lacks width, height"],
        )

    def test_image_with_zero_width_fails(self):
        self.assertEqual(
            english(self, '<img src="/a" alt="" width="0" height="480">'), ["index.html: img /a lacks width"]
        )

    def test_image_with_percent_width_fails(self):
        self.assertEqual(
            english(self, '<img src="/a" alt="" width="100%" height="480">'), ["index.html: img /a lacks width"]
        )

    def test_image_with_pixel_size_passes(self):
        self.assertEqual(english(self, '<img src="/a" alt="" width="640" height="480">'), [])

    def test_timing_class_without_rule_fails(self):
        self.assertEqual(
            english(self, '<p class="rise anim-at-6">x</p>'),
            ["index.html: class anim-at-6 has no CSS rule"],
        )

    def test_missing_view_transition_fails(self):
        errors = fixture.report(self, check_structure, {"_astro/a.B2Fu0zNf.css": "body{}"})
        self.assertEqual(errors, ["css: no @view-transition rule"])

    def test_view_transition_name_is_not_the_rule(self):
        errors = fixture.report(self, check_structure, {"_astro/a.B2Fu0zNf.css": "@view-transition-name: hero;"})
        self.assertEqual(errors, ["css: no @view-transition rule"])

    def test_view_transition_rule_passes(self):
        errors = fixture.report(self, check_structure, {"_astro/a.B2Fu0zNf.css": "@view-transition{navigation:auto}"})
        self.assertEqual(errors, [])

    def test_view_transition_rule_with_space_passes(self):
        errors = fixture.report(self, check_structure, {"_astro/a.B2Fu0zNf.css": "@view-transition {navigation:auto}"})
        self.assertEqual(errors, [])

    def test_a_stylesheet_that_is_not_utf8_is_named_and_the_others_are_read(self):
        dist = fixture.build(self, {"_astro/a.B2Fu0zNf.css": "@view-transition-name: hero;"})
        Path(dist, "_astro", "bad.css").write_bytes(b"\xff{}")
        self.assertEqual(
            check_structure.check(dist, pages.load(dist)),
            ["_astro/bad.css: not valid UTF-8", "css: no @view-transition rule"],
        )

    def test_a_width_of_thousands_of_digits_is_refused_without_an_error(self):
        self.assertEqual(
            english(self, f'<img src="/a" alt="" width="{"1" * 4301}" height="480">'),
            ["index.html: img /a lacks width"],
        )

    def test_a_width_of_99999_is_accepted_the_bound_is_five_digits(self):
        self.assertEqual(english(self, '<img src="/a" alt="" width="99999" height="480">'), [])

    def test_a_width_of_100000_is_refused_the_bound_is_five_digits(self):
        self.assertEqual(
            english(self, '<img src="/a" alt="" width="100000" height="480">'), ["index.html: img /a lacks width"]
        )

    def styled(self, css, body=""):
        return fixture.report(
            self,
            check_structure,
            {"index.html": fixture.page("/", "en", "/", "/es", body), "_astro/a.B2Fu0zNf.css": css},
        )

    def test_a_class_whose_rule_is_only_in_a_comment_has_no_rule(self):
        errors = self.styled(
            "@view-transition{navigation:auto}/* .anim-at-6{animation-delay:6ms} */",
            '<p class="rise anim-at-6">x</p>',
        )
        self.assertEqual(errors, ["index.html: class anim-at-6 has no CSS rule"])

    def test_a_view_transition_only_in_a_comment_is_not_a_rule(self):
        self.assertEqual(self.styled("/* @view-transition{navigation:auto} */"), ["css: no @view-transition rule"])

    def test_a_rule_after_a_comment_is_found(self):
        self.assertEqual(self.styled("/* note */@view-transition{navigation:auto}"), [])

    def test_a_rule_between_two_comments_is_found(self):
        self.assertEqual(self.styled("/* a */ @view-transition {navigation:auto} /* b */"), [])

    def test_an_unterminated_comment_hides_the_rule_after_it(self):
        self.assertEqual(self.styled("/* open @view-transition{navigation:auto}"), ["css: no @view-transition rule"])

    @unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
    def test_a_stylesheet_that_links_outside_the_folder_is_not_read(self):
        dist = fixture.build(self, {"_astro/a.B2Fu0zNf.css": ""})
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name, "x.css")
        target.write_text("@view-transition{navigation:auto}", encoding="utf-8")
        os.symlink(target, Path(dist, "_astro", "leak.css"))
        self.assertEqual(
            check_structure.check(dist, pages.load(dist)),
            ["_astro/leak.css: a link that leaves the built folder", "css: no @view-transition rule"],
        )

    def test_a_comment_mark_inside_a_string_does_not_hide_the_rules(self):
        errors = self.styled(
            '.x::before{content:"/*"}.anim-at-60{animation-delay:60ms}@view-transition{navigation:auto}',
            '<p class="rise anim-at-60">x</p>',
        )
        self.assertEqual(errors, [])

    def test_a_string_holding_a_comment_end_does_not_stop_a_comment_or_hide_a_rule(self):
        self.assertEqual(self.styled('/* c */.x::before{content:"*/"}@view-transition{navigation:auto}'), [])

    def test_an_escaped_quote_does_not_end_a_string_before_a_comment_mark(self):
        self.assertEqual(
            self.styled('.x::before{content:"\\"/*"}@view-transition{navigation:auto}'),
            ["_astro/a.B2Fu0zNf.css:1:21: backslash is not an escape the site writes"],
        )

    def test_a_comment_after_an_escaped_quote_is_still_stripped(self):
        self.assertEqual(
            self.styled('.x::before{content:"\\""}/* @view-transition{navigation:auto} */'),
            [
                "_astro/a.B2Fu0zNf.css:1:21: backslash is not an escape the site writes",
                "css: no @view-transition rule",
            ],
        )

    def test_an_unterminated_string_at_the_end_of_the_file_is_not_a_crash(self):
        self.assertEqual(self.styled('.x::before{content:"'), ["css: no @view-transition rule"])

    def test_a_long_run_of_quote_marks_is_read_quickly(self):
        started = time.perf_counter()
        self.styled('"' * 200000)
        self.assertLess(time.perf_counter() - started, 1.0)

    def test_a_stylesheet_with_a_byte_order_mark_is_refused(self):
        dist = fixture.build(self)
        Path(dist, "_astro", "a.B2Fu0zNf.css").write_bytes("\ufeff@view-transition{navigation:auto}".encode("utf-8"))
        self.assertEqual(
            check_structure.check(dist, pages.load(dist)),
            [
                "_astro/a.B2Fu0zNf.css: starts with a byte order mark, which is not allowed",
                "css: no @view-transition rule",
            ],
        )

    def test_the_stylesheet_table(self):
        name = "_astro/evil.B2Fu0zNf.css"
        cases = {
            "a string left open before a newline, then a remote url": (
                'a{content:"x\nb{background:url(https://evil.example/x)}',
                [f"{name}:2:14: url() is not a form the site writes"],
            ),
            "a url in a comment": (
                "/* url(https://evil.example/x) */a{}",
                [f"{name}:1:4: url() is not a form the site writes"],
            ),
            "URL( in upper case": (
                "a{background:URL(https://evil.example/x)}",
                [f"{name}:1:14: url() is not a form the site writes"],
            ),
            "u\\72l( with a hex escape": (
                "a{background:u\\72l(https://evil.example/x)}",
                [f"{name}:1:15: backslash is not an escape the site writes"],
            ),
            "@import after a comment": (
                '/**/@import "https://evil.example/a.css";',
                [f"{name}:1:5: @import is not allowed"],
            ),
            "url( with a space and a quoted remote address": (
                'a{background:url( "https://evil.example/x")}',
                [f"{name}:1:14: url() is not a form the site writes"],
            ),
            "url(//evil.example)": (
                "a{background:url(//evil.example)}",
                [f"{name}:1:14: url() is not a form the site writes"],
            ),
            "url() of a file of _astro that is missing": (
                "a{background:url(/_astro/missing.woff2)}",
                [f"{name}:1:14: url() is not a form the site writes"],
            ),
            "url() of a file of _astro that exists": ("a{background:url(/_astro/x.B2Fu0zNf.webp)}", []),
            "behavior: outside scroll-behavior:": (
                "a{behavior:x}",
                [f"{name}:1:3: behavior: is not allowed"],
            ),
            "a non-ASCII character that the site does not write": (
                'a{content:"\u00e9"}',
                [f"{name}:1:12: non-ASCII character U+00E9 is not allowed"],
            ),
            "a control character": ("a{}\x01", [f"{name}: holds U+0001, which is not allowed"]),
            "escapes the site does not write": (
                ".w-\\[50\\%\\]{width:50%}.\\(a\\,b\\#\\!{x:y}",
                [
                    f"{name}:1:8: backslash is not an escape the site writes",
                    f"{name}:1:24: backslash is not an escape the site writes",
                    f"{name}:1:27: backslash is not an escape the site writes",
                    f"{name}:1:30: backslash is not an escape the site writes",
                    f"{name}:1:32: backslash is not an escape the site writes",
                ],
            ),
            "u\\rl( spelled with an escape of a letter": (
                "a{background:u\\rl(https://evil.example/x)}",
                [
                    f"{name}:1:15: backslash is not an escape the site writes",
                    f"{name}:1:14: url() is not a form the site writes",
                ],
            ),
            "a hex escape of a function name": (
                "a{background:\\75rl(https://evil.example/x)}",
                [f"{name}:1:14: backslash is not an escape the site writes"],
            ),
            "@import spelled with an escape of @": (
                '\\@import "https://evil.example/a.css";',
                [f"{name}:1:1: backslash is not an escape the site writes", f"{name}:1:2: @import is not allowed"],
            ),
            "image\\-set( spelled with an escape of -": (
                'a{background:image\\-set("https://evil.example/x" 1x)}',
                [
                    f"{name}:1:19: backslash is not an escape the site writes",
                    f"{name}:1:14: image-set( is not allowed",
                ],
            ),
            "cross\\-fade( spelled with an escape of -": (
                'a{background:cross\\-fade("https://evil.example/x","https://evil.example/y")}',
                [
                    f"{name}:1:19: backslash is not an escape the site writes",
                    f"{name}:1:14: cross-fade( is not allowed",
                ],
            ),
            "an escape that the site writes": (".md\\:flex{display:flex}", []),
        }
        for label, (css, expected) in cases.items():
            with self.subTest(label):
                changes = {name: css, "_astro/x.B2Fu0zNf.webp": "x"}
                self.assertEqual(fixture.report(self, check_structure, changes), expected)

    def test_the_real_stylesheet_passes(self):
        dist = Path(__file__).resolve().parents[3] / "dist"
        if not (dist / "_astro").is_dir():
            self.skipTest("the build is not in the repository")
        self.assertEqual(check_structure.check(dist, pages.load(dist)), [])
    def test_a_stylesheet_in_utf16_is_refused(self):
        css = "@view-transition{navigation:auto}a{background:image\\-set(\"https://evil.example/x\" 1x)}"
        for label, data in (
            ("utf-16-le", css.encode("utf-16-le")),
            ("utf-16-be", css.encode("utf-16-be")),
            ("utf-16", css.encode("utf-16")),
        ):
            with self.subTest(label):
                errors = fixture.report(self, check_structure, {"_astro/evil.B2Fu0zNf.css": data})
                self.assertIn("_astro/evil.B2Fu0zNf.css: holds a NUL byte, which is not allowed"
                              if label != "utf-16" else
                              "_astro/evil.B2Fu0zNf.css: starts with a byte order mark, which is not allowed", errors)


if __name__ == "__main__":
    unittest.main()
