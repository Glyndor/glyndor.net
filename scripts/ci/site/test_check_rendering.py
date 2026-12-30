import unittest

import check_rendering
import fixture


def home(body):
    return {"index.html": fixture.page("/", "en", "/", "/es", body=body)}


class Rendering(unittest.TestCase):
    def test_the_fixture_site_passes(self):
        self.assertEqual(fixture.report(self, check_rendering), [])

    def test_hidden_text_that_leaves_its_scroll_box_fails(self):
        body = '<main class="overflow-y-auto"><p><span class="sr-only">v</span></p></main>'
        self.assertEqual(
            fixture.report(self, check_rendering, home(body)),
            ["index.html: sr-only <span> leaves its scroll box; position that box"],
        )

    def test_hidden_text_in_a_table_scroll_box_without_position_fails(self):
        body = '<div class="table-scroll"><table><tr><td><span class="sr-only">v</span></td></tr></table></div>'
        self.assertEqual(
            fixture.report(self, check_rendering, home(body)),
            ["index.html: sr-only <span> leaves its scroll box; position that box"],
        )

    def test_a_copy_button_without_the_copy_script_fails(self):
        body = '<button data-copy="pip install podup">copy</button>'
        self.assertEqual(
            fixture.report(self, check_rendering, home(body)),
            ["index.html: a copy button carries no copy script"],
        )

    def test_a_stylesheet_without_ligature_rule_fails(self):
        errors = fixture.report(self, check_rendering, {"_astro/a.B2Fu0zNf.css": "body{color:red}"})
        self.assertEqual(errors, ["styles: font-variant-ligatures must be none everywhere, found nothing"])

    def test_a_copy_script_on_another_page_does_not_serve_this_one(self):
        changes = {
            "index.html": fixture.page("/", "en", "/", "/es", body='<button data-copy="pip install podup">copy</button>'),
            "es/index.html": fixture.page(
                "/es/",
                "es",
                "/",
                "/es",
                body='<script type="module">document.querySelectorAll("[data-copy]")</script>',
            ),
        }
        self.assertEqual(
            fixture.report(self, check_rendering, changes),
            ["index.html: a copy button carries no copy script"],
        )

    def test_a_copy_button_with_the_copy_script_passes(self):
        body = '<button data-copy="pip install podup">copy</button><script type="module">document.querySelectorAll("[data-copy]")</script>'
        self.assertEqual(fixture.report(self, check_rendering, home(body)), [])

    def test_hidden_text_inside_a_positioned_scroll_box_passes(self):
        body = '<main class="relative overflow-y-auto"><p><br><span class="max-xl:sr-only">v</span></p></main>'
        self.assertEqual(fixture.report(self, check_rendering, home(body)), [])

    def test_ligatures_left_on_fail(self):
        errors = fixture.report(self, check_rendering, {"_astro/a.B2Fu0zNf.css": "body{font-variant-ligatures:contextual}"})
        self.assertEqual(errors, ["styles: font-variant-ligatures must be none everywhere, found ['contextual']"])

    def test_an_anchor_in_a_moving_box_without_the_rule_fails(self):
        changes = home('<div class="rise"><h2 id="install">Install</h2></div>')
        changes["_astro/a.B2Fu0zNf.css"] = "body{font-variant-ligatures:none}"
        self.assertEqual(
            fixture.report(self, check_rendering, changes),
            ["index.html: #install sits in a box that moves as it enters, and no rule stops it"],
        )

    def test_an_em_dash_in_a_title_fails(self):
        changes = {"index.html": fixture.files()["index.html"].replace("<title>", "<title>a — ", 1)}
        changes["rss.xml"] = "<rss><channel><title>Glyndor — Blog</title></channel></rss>"
        self.assertEqual(
            fixture.report(self, check_rendering, changes),
            [
                "index.html: title holds an em dash; separate its parts with a vertical bar",
                "rss.xml: a title holds an em dash",
            ],
        )


if __name__ == "__main__":
    unittest.main()
