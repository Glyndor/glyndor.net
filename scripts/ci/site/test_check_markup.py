import unittest

import check_markup
import fixture


def with_body(test, body):
    return fixture.report(test, check_markup, {"index.html": fixture.page("/", "en", "/", "/es", body)})


def replaced(test, old, new):
    return fixture.report(test, check_markup, {"index.html": fixture.files()["index.html"].replace(old, new, 1)})


class Markup(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_markup, {}), [])

    def test_an_iframe_with_srcdoc_fails(self):
        errors = with_body(self, '<iframe srcdoc="x"></iframe>')
        self.assertEqual(
            errors,
            [
                "index.html: element <iframe> is not in the list of the site",
                "index.html: attribute srcdoc on <iframe> is not in the list of the site",
            ],
        )

    def test_a_referrer_meta_fails(self):
        errors = replaced(self, "</head>", '<meta name="referrer" content="unsafe-url"></head>')
        self.assertEqual(errors, ['index.html: meta name "referrer" is not in the list of the site'])

    def test_a_referrerpolicy_attribute_fails(self):
        errors = with_body(self, '<a href="/x" referrerpolicy="unsafe-url">x</a>')
        self.assertEqual(errors, ["index.html: attribute referrerpolicy on <a> is not in the list of the site"])

    def test_a_ping_attribute_fails(self):
        errors = with_body(self, '<a href="/x" ping="/t">x</a>')
        self.assertEqual(errors, ["index.html: attribute ping on <a> is not in the list of the site"])

    def test_a_background_attribute_on_body_fails(self):
        errors = replaced(self, "<body>", '<body background="/x.png">')
        self.assertEqual(errors, ["index.html: attribute background on <body> is not in the list of the site"])

    def test_a_feimage_in_svg_fails(self):
        errors = with_body(self, '<svg><filter><feimage href="/x"></feimage></filter></svg>')
        self.assertEqual(
            errors,
            [
                "index.html: element <filter> is not in the list of the site",
                "index.html: element <feimage> is not in the list of the site",
                "index.html: attribute href on <feimage> is not in the list of the site",
            ],
        )

    def test_a_foreignobject_in_svg_fails(self):
        errors = with_body(self, "<svg><foreignobject><p>x</p></foreignobject></svg>")
        self.assertEqual(errors, ["index.html: element <foreignobject> is not in the list of the site"])

    def test_an_image_element_fails(self):
        errors = with_body(self, '<image src="/x.png">')
        self.assertEqual(
            errors,
            [
                "index.html: element <image> is not in the list of the site",
                "index.html: attribute src on <image> is not in the list of the site",
            ],
        )

    def test_an_event_handler_fails(self):
        errors = with_body(self, '<button onclick="go()">x</button>')
        self.assertEqual(errors, ["index.html: attribute onclick on <button> is not in the list of the site"])

    def test_a_style_attribute_fails(self):
        errors = with_body(self, '<p style="color:red">x</p>')
        self.assertEqual(errors, ["index.html: attribute style on <p> is not in the list of the site"])

    def test_a_base_element_fails(self):
        errors = with_body(self, '<base href="/">')
        self.assertEqual(
            errors,
            [
                "index.html: element <base> is not in the list of the site",
                "index.html: attribute href on <base> is not in the list of the site",
            ],
        )

    def test_a_form_fails(self):
        errors = with_body(self, "<form></form>")
        self.assertEqual(errors, ["index.html: element <form> is not in the list of the site"])

    def test_a_template_fails(self):
        errors = with_body(self, "<template><p>x</p></template>")
        self.assertEqual(errors, ["index.html: element <template> is not in the list of the site"])

    def test_a_cdata_section_fails(self):
        errors = with_body(self, "<![CDATA[x]]>")
        self.assertEqual(errors, ["index.html: markup declaration <![ is not allowed"])

    def test_a_comment_closed_by_bang_fails(self):
        errors = with_body(self, "<!-- ok --><!-- x --!><p>y</p>")
        self.assertEqual(errors, ["index.html: comment closed by --!> is not allowed"])

    def test_a_target_other_than_blank_fails(self):
        errors = with_body(self, '<a href="/x" target="_top">x</a>')
        self.assertEqual(errors, ['index.html: target "_top" on <a> is not in the list of the site'])

    def test_a_dns_prefetch_relation_fails(self):
        errors = replaced(self, "</head>", '<link rel="dns-prefetch" href="/x"></head>')
        self.assertEqual(errors, ['index.html: rel "dns-prefetch" on <link> is not in the list of the site'])

    def test_an_element_in_upper_case_fails(self):
        errors = with_body(self, "<DIV>x</DIV>")
        self.assertEqual(errors, ["index.html: element <DIV> is not in lower case"])

    def test_an_attribute_in_upper_case_fails(self):
        errors = with_body(self, '<a HREF="/x">x</a>')
        self.assertEqual(errors, ["index.html: attribute HREF on <a> is not in lower case"])

    def test_an_unknown_data_attribute_fails(self):
        errors = with_body(self, '<button data-x="1">x</button>')
        self.assertEqual(errors, ["index.html: attribute data-x on <button> is not in the list of the site"])

    def test_an_unknown_aria_attribute_fails(self):
        errors = with_body(self, '<button aria-1="x">x</button>')
        self.assertEqual(errors, ["index.html: attribute aria-1 on <button> is not in the list of the site"])

    def test_an_unknown_element_twice_is_one_finding(self):
        errors = with_body(self, "<foo></foo><foo></foo>")
        self.assertEqual(errors, ["index.html: element <foo> is not in the list of the site"])


    def test_a_comment_opened_by_bang_greater_fails(self):
        errors = with_body(self, "<!-->")
        self.assertEqual(errors, ["index.html: comment opened by <!--> is not allowed"])

    def test_a_comment_opened_by_bang_dash_greater_fails(self):
        errors = with_body(self, "<!--->")
        self.assertEqual(errors, ["index.html: comment opened by <!---> is not allowed"])

    def test_a_viewbox_on_svg_passes(self):
        self.assertEqual(with_body(self, '<svg viewBox="0 0 1 1"></svg>'), [])

    def test_a_viewbox_on_another_element_fails(self):
        errors = with_body(self, '<p viewBox="0 0 1 1">x</p>')
        self.assertEqual(
            errors,
            [
                "index.html: attribute viewbox on <p> is not in the list of the site",
                "index.html: attribute viewBox on <p> is not in lower case",
            ],
        )

    def test_an_opener_relation_on_anchor_fails(self):
        errors = with_body(self, '<a href="/x" rel="opener">x</a>')
        self.assertEqual(errors, ['index.html: rel "opener" on <a> is not in the list of the site'])

    def test_a_style_element_fails(self):
        errors = with_body(self, "<style>p{}</style>")
        self.assertEqual(errors, ["index.html: element <style> is not in the list of the site"])

    def test_an_upper_case_comparison_in_a_script_is_not_refused(self):
        self.assertEqual(with_body(self, "<script>if (a<B && c>D) {}</script>"), [])

    def test_an_upper_case_element_in_a_comment_is_not_refused(self):
        self.assertEqual(with_body(self, "<!-- <DIV>x</DIV> -->"), [])


    def test_a_processing_instruction_is_refused(self):
        errors = with_body(self, '<?xml version="1.0"?>')
        self.assertEqual(errors, ["index.html: processing instruction <? is not allowed"])

    def test_a_refresh_meta_is_refused(self):
        errors = replaced(self, "</head>", '<meta http-equiv="refresh" content="0;url=/x"></head>')
        self.assertEqual(errors, ['index.html: meta http-equiv "refresh" is not in the list of the site'])

    def test_an_unlisted_meta_property_is_refused(self):
        errors = with_body(self, '<meta property="fb:app_id" content="123">')
        self.assertEqual(errors, ['index.html: meta property "fb:app_id" is not in the list of the site'])

    def test_an_anchor_with_listed_target_and_rels_passes(self):
        errors = with_body(self, '<a href="https://example.com" target="_blank" rel="noopener noreferrer">x</a>')
        self.assertEqual(errors, [])

    def test_an_unlisted_rel_token_names_only_that_token(self):
        errors = with_body(self, '<a href="/x" rel="noopener ugc">x</a>')
        self.assertEqual(errors, ['index.html: rel "ugc" on <a> is not in the list of the site'])

    def test_the_same_unknown_element_on_two_pages_gives_one_finding_each(self):
        body = "<iframe></iframe>"
        errors = fixture.report(
            self,
            check_markup,
            {
                "index.html": fixture.page("/", "en", "/", "/es", body),
                "es.html": fixture.page("/es", "es", "/", "/es", body),
            },
        )
        self.assertEqual(
            errors,
            [
                "es.html: element <iframe> is not in the list of the site",
                "index.html: element <iframe> is not in the list of the site",
            ],
        )

    def test_aria_attributes_with_lower_case_names_pass(self):
        errors = with_body(self, '<button aria-label="Close" aria-expanded="false">x</button>')
        self.assertEqual(errors, [])

    def test_a_data_attribute_on_an_element_that_does_not_carry_it_fails(self):
        errors = with_body(self, '<span data-copy="x">y</span>')
        self.assertEqual(errors, ["index.html: attribute data-copy on <span> is not in the list of the site"])

    def test_an_apple_touch_icon_link_passes(self):
        errors = replaced(self, "</head>", '<link rel="apple-touch-icon" href="/apple.png"></head>')
        self.assertEqual(errors, [])

    def test_an_unquoted_value_is_not_read_as_an_attribute(self):
        errors = with_body(self, "<a href=/x download>x</a>")
        self.assertEqual(errors, ["index.html: attribute download on <a> is not in the list of the site"])

    def test_a_self_closing_slash_is_not_an_attribute(self):
        self.assertEqual(with_body(self, "<br/>"), [])

    def test_every_common_attribute_on_a_div_passes(self):
        body = '<div id="a" class="b" role="note" tabindex="0" title="t" lang="es" dir="rtl" hidden>x</div>'
        self.assertEqual(with_body(self, body), [])

    def test_upper_case_inside_a_style_block_is_not_refused_as_a_name(self):
        errors = with_body(self, "<style>A{color:red}</style>")
        self.assertEqual(errors, ["index.html: element <style> is not in the list of the site"])

    def test_a_processing_marker_inside_a_script_is_refused_today(self):
        errors = with_body(self, "<script>if (a<?b) {}</script>")
        self.assertEqual(errors, ["index.html: processing instruction <? is not allowed"])

    def test_a_repeated_target_names_the_first_value(self):
        errors = with_body(self, '<a href="/x" target="_top" target="_blank">x</a>')
        self.assertEqual(errors, ['index.html: target "_top" on <a> is not in the list of the site'])

    def test_a_bare_rel_raises_nothing_and_gives_no_finding(self):
        self.assertEqual(with_body(self, '<a href="/x" rel>x</a>'), [])


if __name__ == "__main__":
    unittest.main()
