"""The svg context a browser reads around an element, and where that context ends."""

import unittest

import fixture
import pages
from test_check_csp import with_body

HASH_ERROR = "index.html: inline script without a hash in the policy"
FOREIGN_SCRIPT = "https://evil.example/a.js"
FOREIGN_SCRIPT_ERROR = f"index.html: {FOREIGN_SCRIPT} is not served by this site"


class SvgContext(unittest.TestCase):
    """Which elements sit inside an svg for the parser, and where the svg context ends."""

    def test_an_svg_inside_an_svg_is_inside_and_the_outer_one_is_not(self):
        page = pages.Page("index.html", "<svg><svg></svg></svg>")
        outer, inner = page.find("svg")
        self.assertFalse(page.in_svg(outer))
        self.assertTrue(page.in_svg(inner))

    def test_a_script_after_an_svg_is_outside_it(self):
        page = pages.Page("index.html", '<svg><script href="a.js"></script></svg><script href="a.js"></script>')
        inside, outside = page.find("script")
        self.assertTrue(page.in_svg(inside))
        self.assertFalse(page.in_svg(outside))

    def test_a_tag_inside_a_title_opens_no_svg_context(self):
        parser = pages._Tags()
        parser.feed("<head><title>")
        parser.handle_starttag("svg", [])
        parser.handle_starttag("script", [])
        self.assertEqual(parser.svg_flags[-2:], [False, False])
        self.assertEqual(parser._svg, 0)


class SvgScripts(unittest.TestCase):
    """A script in an svg reads its file from its source attributes; once the svg context ends it is an HTML script."""

    def test_an_svg_script_with_an_xlink_href_of_this_site_needs_no_hash(self):
        self.assertEqual(
            with_body(self, '<svg><script xlink:href="/a.js">alert(1)</script></svg>'),
            fixture.script_file("/a.js"),
        )

    def test_an_inline_svg_script_still_needs_a_hash(self):
        self.assertEqual(with_body(self, "<svg><script>alert(1)</script></svg>"), [HASH_ERROR])

    def test_a_script_after_an_svg_is_an_html_script(self):
        self.assertEqual(with_body(self, f'<svg></svg><script href="{FOREIGN_SCRIPT}">alert(1)</script>'), [HASH_ERROR])

    def test_a_script_after_a_self_closing_svg_is_an_html_script(self):
        self.assertEqual(with_body(self, f'<svg/><script href="{FOREIGN_SCRIPT}">alert(1)</script>'), [HASH_ERROR])

    def test_a_stray_svg_end_tag_leaves_no_context(self):
        self.assertEqual(with_body(self, f'</svg><svg><script href="{FOREIGN_SCRIPT}"></script></svg>'), [FOREIGN_SCRIPT_ERROR])

    def test_an_inner_svg_end_tag_closes_only_itself(self):
        self.assertEqual(
            with_body(self, '<svg><svg></svg><script href="https://cdn.example/x.js"></script></svg>'),
            ["index.html: https://cdn.example/x.js is not served by this site"],
        )

    def test_a_template_closed_inside_an_svg_breaks_out_of_it(self):
        self.assertEqual(with_body(self, '<template><svg></template><script href="a.js">alert(1)</script>'), [HASH_ERROR])

    def test_a_template_opened_and_closed_inside_an_svg_keeps_the_svg(self):
        self.assertEqual(
            with_body(self, '<svg><template></template><script href="/a.js"></script></svg>'),
            fixture.script_file("/a.js"),
        )

    def test_an_html_breakout_tag_ends_the_svg_context(self):
        self.assertEqual(with_body(self, f'<svg><div></div><script href="{FOREIGN_SCRIPT}">alert(1)</script>'), [HASH_ERROR])

    def test_a_font_with_a_presentation_attribute_ends_the_svg_context(self):
        self.assertEqual(
            with_body(self, f'<svg><font color="red"></font><script href="{FOREIGN_SCRIPT}">alert(1)</script>'),
            [HASH_ERROR],
        )

    def test_a_font_without_a_presentation_attribute_keeps_the_svg_context(self):
        self.assertEqual(
            with_body(self, '<svg><font><script href="/a.js"></script></font></svg>'),
            fixture.script_file("/a.js"),
        )

    def test_a_line_break_end_tag_ends_the_svg_context(self):
        self.assertEqual(with_body(self, f'<svg></br><script href="{FOREIGN_SCRIPT}">alert(1)</script>'), [HASH_ERROR])

    def test_a_paragraph_end_tag_ends_the_svg_context(self):
        self.assertEqual(with_body(self, f'<svg></p><script href="{FOREIGN_SCRIPT}">alert(1)</script>'), [HASH_ERROR])


class HtmlScriptSources(unittest.TestCase):
    """An HTML script reads only its src: an href beside it is ignored by a browser."""

    def test_an_html_script_reads_only_its_src(self):
        self.assertEqual(
            with_body(self, '<script src="a.js" href="https://evil.example/b.js"></script>'),
            fixture.script_file("a.js"),
        )

    def test_an_empty_html_script_with_an_href_needs_no_hash(self):
        self.assertEqual(with_body(self, '<script href="a.js"></script>'), [])


if __name__ == "__main__":
    unittest.main()
