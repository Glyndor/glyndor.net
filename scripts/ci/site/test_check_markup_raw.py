import unittest

import check_markup
import fixture


def with_body(test, body):
    return fixture.report(test, check_markup, {"index.html": fixture.page("/", "en", "/", "/es", body)})


def replaced(test, old, new):
    return fixture.report(test, check_markup, {"index.html": fixture.files()["index.html"].replace(old, new, 1)})


class Raw(unittest.TestCase):
    def test_a_cdata_section_fails(self):
        errors = with_body(self, "<![CDATA[x]]>")
        self.assertEqual(errors, ["index.html: markup declaration <![ is not allowed"])

    def test_a_comment_closed_by_bang_fails(self):
        errors = with_body(self, "<!-- ok --><!-- x --!><p>y</p>")
        self.assertEqual(errors, ["index.html: comment closed by --!> is not allowed"])

    def test_an_element_in_upper_case_fails(self):
        errors = with_body(self, "<DIV>x</DIV>")
        self.assertEqual(errors, ["index.html: element <DIV> is not in lower case"])

    def test_an_attribute_in_upper_case_fails(self):
        errors = with_body(self, '<a HREF="/x">x</a>')
        self.assertEqual(errors, ["index.html: attribute HREF on <a> is not in lower case"])

    def test_a_comment_opened_by_bang_greater_fails(self):
        errors = with_body(self, "<!-->")
        self.assertEqual(errors, ["index.html: comment opened by <!--> is not allowed"])

    def test_a_comment_opened_by_bang_dash_greater_fails(self):
        errors = with_body(self, "<!--->")
        self.assertEqual(errors, ["index.html: comment opened by <!---> is not allowed"])

    def test_a_processing_instruction_is_refused(self):
        errors = with_body(self, '<?xml version="1.0"?>')
        self.assertEqual(errors, ["index.html: processing instruction <? is not allowed"])

    def test_upper_case_inside_a_style_block_is_not_refused_as_a_name(self):
        errors = with_body(self, "<style>A{color:red}</style>")
        self.assertEqual(errors, ["index.html: element <style> is not in the list of the site"])

    def test_a_processing_marker_inside_a_script_is_refused_today(self):
        errors = with_body(self, "<script>if (a<?b) {}</script>")
        self.assertEqual(errors, ["index.html: processing instruction <? is not allowed"])

    def test_a_title_holding_a_tag_is_refused(self):
        errors = replaced(self, "</head>", '<title>x<p title="</title><iframe src=x>">y</p></title></head>')
        self.assertEqual(
            errors,
            [
                "index.html: element <iframe> is not in the list of the site",
                "index.html: attribute src on <iframe> is not in the list of the site",
                "index.html: text of <title> holds <, which a browser and the reader read differently",
            ],
        )

    def test_a_json_ld_script_holding_a_comment_is_refused(self):
        errors = with_body(self, '<script type="application/ld+json">{"a":"<!--"}</script>')
        self.assertEqual(
            errors, ["index.html: script text holds <!--, which a browser and the reader read differently"]
        )

    def test_a_script_holding_a_comment_is_refused(self):
        errors = with_body(self, '<script>var a="<!--";</script>')
        self.assertEqual(
            errors, ["index.html: script text holds <!--, which a browser and the reader read differently"]
        )

    def test_a_script_holding_an_upper_case_script_tag_is_refused(self):
        errors = with_body(self, '<script type="module">var a="<SCRIPT>";</script>')
        self.assertEqual(
            errors, ["index.html: script text holds <script, which a browser and the reader read differently"]
        )

    def test_a_nul_byte_is_refused(self):
        errors = with_body(self, "a\x00b")
        self.assertEqual(errors, ["index.html: control character U+0000 is not allowed"])

    def test_a_script_end_tag_with_a_slash_is_refused(self):
        errors = with_body(self, "<script>x()</script/x>")
        self.assertEqual(
            errors, ["index.html: end tag </script or </style followed by a character other than > is not allowed"]
        )

    def test_a_slash_after_a_tag_name_is_refused(self):
        errors = with_body(self, '<a/href="/x">x</a>')
        self.assertEqual(errors, ["index.html: slash after a tag name is not allowed"])

    def test_a_quote_left_open_in_a_tag_is_refused(self):
        errors = with_body(self, '<p title="abc>text</p>')
        self.assertEqual(
            errors,
            [
                'index.html: attribute " on <p> is not in the list of the site',
                "index.html: quote in a start tag that is not closed inside that tag is not allowed",
            ],
        )

    def test_a_script_without_an_end_tag_is_refused(self):
        errors = with_body(self, '<script src="/x.js"/>')
        self.assertEqual(
            errors,
            [
                "index.html: script text holds <script, which a browser and the reader read differently",
                "index.html: script or style start tag ending in /> is not allowed",
            ],
        )

    def test_a_bogus_declaration_is_refused(self):
        errors = with_body(self, "<!x>")
        self.assertEqual(errors, ["index.html: declaration <! other than a comment or the doctype is not allowed"])

    def test_an_end_tag_without_a_letter_is_refused(self):
        errors = with_body(self, "</ p>")
        self.assertEqual(errors, ["index.html: end tag without a letter after </ is not allowed"])

    def test_a_comment_that_is_not_closed_is_refused(self):
        errors = with_body(self, "<!-- never closed")
        self.assertEqual(errors, ["index.html: comment that is not closed is not allowed"])

    def test_a_title_that_is_not_closed_is_refused(self):
        errors = with_body(self, "<title>x")
        self.assertEqual(errors, ["index.html: title that is not closed is not allowed"])

    def test_control_characters_are_each_named(self):
        errors = with_body(self, "a\x0bb\x7fc")
        self.assertEqual(
            errors,
            [
                "index.html: control character U+000B is not allowed",
                "index.html: control character U+007F is not allowed",
            ],
        )

    def test_a_single_quote_in_an_unquoted_value_is_refused(self):
        errors = with_body(self, "<p title=don't>x</p>")
        self.assertEqual(
            errors,
            ["index.html: quote in a start tag that is not closed inside that tag is not allowed"],
        )


if __name__ == "__main__":
    unittest.main()
