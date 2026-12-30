import unittest

import check_markup
import fixture


def with_body(test, body):
    return fixture.report(test, check_markup, {"index.html": fixture.page("/", "en", "/", "/es", body)})


def replaced(test, old, new):
    return fixture.report(test, check_markup, {"index.html": fixture.files()["index.html"].replace(old, new, 1)})


class Accepted(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_markup, {}), [])

    def test_a_viewbox_on_svg_passes(self):
        self.assertEqual(with_body(self, '<svg viewBox="0 0 1 1"></svg>'), [])

    def test_an_upper_case_comparison_in_a_script_is_not_refused(self):
        self.assertEqual(with_body(self, "<script>if (a<B && c>D) {}</script>"), [])

    def test_an_upper_case_element_in_a_comment_is_not_refused(self):
        self.assertEqual(with_body(self, "<!-- <DIV>x</DIV> -->"), [])

    def test_an_anchor_with_listed_target_and_rels_passes(self):
        errors = with_body(self, '<a href="https://example.com" target="_blank" rel="noopener noreferrer">x</a>')
        self.assertEqual(errors, [])

    def test_aria_attributes_with_lower_case_names_pass(self):
        errors = with_body(self, '<button aria-label="Close" aria-expanded="false">x</button>')
        self.assertEqual(errors, [])

    def test_an_apple_touch_icon_link_passes(self):
        errors = replaced(self, "</head>", '<link rel="apple-touch-icon" href="/apple.png"></head>')
        self.assertEqual(errors, [])

    def test_a_self_closing_slash_is_not_an_attribute(self):
        self.assertEqual(with_body(self, "<br/>"), [])

    def test_every_common_attribute_on_a_div_passes(self):
        body = '<div id="a" class="b" role="note" tabindex="0" title="t" lang="es" dir="rtl" hidden>x</div>'
        self.assertEqual(with_body(self, body), [])

    def test_a_bare_rel_raises_nothing_and_gives_no_finding(self):
        self.assertEqual(with_body(self, '<a href="/x" rel>x</a>'), [])

    def test_svg_path_and_rect_children_pass(self):
        self.assertEqual(with_body(self, '<svg><path d="M0 0"/><rect width="1" height="1"/></svg>'), [])

    def test_an_element_after_a_closed_svg_is_not_inside_it(self):
        self.assertEqual(with_body(self, '<svg><path d="M0 0"/></svg><a href="/">x</a>'), [])

    def test_the_viewport_of_the_site_passes(self):
        self.assertEqual(fixture.report(self, check_markup, {}), [])

    def test_an_open_details_passes(self):
        self.assertEqual(with_body(self, "<details open><summary>x</summary></details>"), [])


if __name__ == "__main__":
    unittest.main()
