import unittest

import check_markup
import fixture


def with_body(test, body):
    return fixture.report(test, check_markup, {"index.html": fixture.page("/", "en", "/", "/es", body)})


def replaced(test, old, new):
    return fixture.report(test, check_markup, {"index.html": fixture.files()["index.html"].replace(old, new, 1)})


class Markup(unittest.TestCase):
    def test_an_iframe_with_srcdoc_fails(self):
        errors = with_body(self, '<iframe srcdoc="x"></iframe>')
        self.assertEqual(
            errors,
            [
                "index.html: element <iframe> is not in the list of the site",
                "index.html: attribute srcdoc on <iframe> is not in the list of the site",
            ],
        )

    def test_the_radio_group_of_the_install_page_passes(self):
        body = (
            '<fieldset><legend>Program</legend><input type="radio" name="program" value="podup" checked id="program-podup">'
            '<label for="program-podup">podup</label></fieldset>'
        )
        self.assertEqual(with_body(self, body), [])

    def test_an_input_attribute_outside_the_radio_group_fails(self):
        errors = with_body(self, '<input type="text" formaction="/x">')
        self.assertEqual(errors, ["index.html: attribute formaction on <input> is not in the list of the site"])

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
                "index.html: element <filter> is not allowed inside <svg>",
                "index.html: element <feimage> is not in the list of the site",
                "index.html: element <feimage> is not allowed inside <svg>",
                "index.html: attribute href on <feimage> is not in the list of the site",
            ],
        )

    def test_a_foreignobject_in_svg_fails(self):
        errors = with_body(self, "<svg><foreignobject><p>x</p></foreignobject></svg>")
        self.assertEqual(
            errors,
            [
                "index.html: element <foreignobject> is not in the list of the site",
                "index.html: element <foreignobject> is not allowed inside <svg>",
            ],
        )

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

    def test_a_target_other_than_blank_fails(self):
        errors = with_body(self, '<a href="/x" target="_top">x</a>')
        self.assertEqual(errors, ['index.html: target "_top" on <a> is not in the list of the site'])

    def test_a_dns_prefetch_relation_fails(self):
        errors = replaced(self, "</head>", '<link rel="dns-prefetch" href="/x"></head>')
        self.assertEqual(errors, ['index.html: rel "dns-prefetch" on <link> is not in the list of the site'])

    def test_an_unknown_data_attribute_fails(self):
        errors = with_body(self, '<button data-x="1">x</button>')
        self.assertEqual(errors, ["index.html: attribute data-x on <button> is not in the list of the site"])

    def test_an_unknown_aria_attribute_fails(self):
        errors = with_body(self, '<button aria-1="x">x</button>')
        self.assertEqual(errors, ["index.html: attribute aria-1 on <button> is not in the list of the site"])

    def test_an_unknown_element_twice_is_one_finding(self):
        errors = with_body(self, "<foo></foo><foo></foo>")
        self.assertEqual(errors, ["index.html: element <foo> is not in the list of the site"])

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

    def test_a_refresh_meta_is_refused(self):
        errors = replaced(self, "</head>", '<meta http-equiv="refresh" content="0;url=/x"></head>')
        self.assertEqual(errors, ['index.html: meta http-equiv "refresh" is not in the list of the site'])

    def test_an_unlisted_meta_property_is_refused(self):
        errors = with_body(self, '<meta property="fb:app_id" content="123">')
        self.assertEqual(errors, ['index.html: meta property "fb:app_id" is not in the list of the site'])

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

    def test_a_data_attribute_on_an_element_that_does_not_carry_it_fails(self):
        errors = with_body(self, '<span data-copy="x">y</span>')
        self.assertEqual(errors, ["index.html: attribute data-copy on <span> is not in the list of the site"])

    def test_an_unquoted_value_is_not_read_as_an_attribute(self):
        errors = with_body(self, "<a href=/x download>x</a>")
        self.assertEqual(errors, ["index.html: attribute download on <a> is not in the list of the site"])

    def test_a_repeated_target_names_the_first_value(self):
        errors = with_body(self, '<a href="/x" target="_top" target="_blank">x</a>')
        self.assertEqual(errors, ['index.html: target "_top" on <a> is not in the list of the site'])

    def test_a_noscript_element_is_refused(self):
        errors = with_body(self, '<noscript><p title="</noscript><iframe src=x>"></p></noscript>')
        self.assertEqual(
            errors,
            [
                "index.html: element <noscript> is not in the list of the site",
                "index.html: attribute value with a < in the source is not allowed; write &lt;",
            ],
        )

    def test_an_svg_title_is_refused(self):
        errors = with_body(self, "<svg><title>x</title></svg>")
        self.assertEqual(errors, ["index.html: element <title> is not allowed inside <svg>"])

    def test_an_svg_script_is_refused(self):
        errors = with_body(self, "<svg><script>x()</script></svg>")
        self.assertEqual(errors, ["index.html: element <script> is not allowed inside <svg>"])

    def test_an_svg_that_is_never_closed_is_refused(self):
        errors = with_body(self, '<svg><path d="M0 0"/>')
        self.assertEqual(
            errors,
            [
                "index.html: svg is never closed",
                "index.html: element <a> is not allowed inside <svg>",
                "index.html: element <script> is not allowed inside <svg>",
            ],
        )

    def test_the_raw_text_elements_are_refused(self):
        errors = with_body(
            self,
            "<xmp>x</xmp><listing>x</listing><noembed>x</noembed><noframes>x</noframes>"
            "<textarea>x</textarea><plaintext></plaintext>",
        )
        self.assertEqual(
            errors,
            [
                "index.html: element <xmp> is not in the list of the site",
                "index.html: element <listing> is not in the list of the site",
                "index.html: element <noembed> is not in the list of the site",
                "index.html: element <noframes> is not in the list of the site",
                "index.html: element <textarea> is not in the list of the site",
                "index.html: element <plaintext> is not in the list of the site",
            ],
        )


    def test_another_viewport_fails(self):
        errors = replaced(
            self,
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            '<meta name="viewport" content="width=1100, user-scalable=no">',
        )
        self.assertEqual(errors, ['index.html: meta name "viewport" has another content'])

    def test_a_viewport_meta_without_content_fails(self):
        errors = replaced(
            self,
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            '<meta name="viewport">',
        )
        self.assertEqual(errors, ['index.html: meta name "viewport" has another content'])

    def test_a_style_that_is_not_closed_fails(self):
        errors = with_body(self, "<style>a{}")
        self.assertEqual(
            errors,
            [
                "index.html: element <style> is not in the list of the site",
                "index.html: style that is not closed is not allowed",
            ],
        )

    def test_a_less_than_inside_a_script_start_tag_value_fails(self):
        errors = with_body(self, '<script type="a<b">x</script>')
        self.assertEqual(
            errors,
            ["index.html: attribute value with a < in the source is not allowed; write &lt;"],
        )

    def test_a_charset_other_than_utf8_fails(self):
        errors = replaced(self, "</head>", '<meta charset="windows-1252"></head>')
        self.assertEqual(errors, ['index.html: meta charset "windows-1252" is not UTF-8'])


if __name__ == "__main__":
    unittest.main()
