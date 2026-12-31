import unittest

import check_seo
import fixture
from list_pages import counterpart

SITE = fixture.SITE


def alternate(language, path):
    return f'<link rel="alternate" hreflang="{language}" href="{SITE}{path}">'


def alone(path, lang):
    """A page that names only its own language, and itself as x-default."""
    other = "es" if lang == "en" else "en"
    return fixture.page(path, lang, path, path).replace(alternate(other, path), "")


class Counterpart(unittest.TestCase):
    def test_later_and_topic_pages_have_one(self):
        self.assertEqual(counterpart("/blog/page/3", "es"), "/es/blog/pagina/3")
        self.assertEqual(counterpart("/es/blog/pagina/3", "en"), "/blog/page/3")
        self.assertEqual(counterpart("/blog/topic/podup", "es"), "/es/blog/tema/podup")
        self.assertEqual(counterpart("/es/blog/tema/podup/2", "en"), "/blog/topic/podup/2")

    def test_other_pages_have_none(self):
        self.assertIsNone(counterpart("/blog", "es"))
        self.assertIsNone(counterpart("/blog/podup-7-2-0", "es"))


class ListPageAlternates(unittest.TestCase):
    ROWS = (
        ("blog/page/3.html", "/blog/page/3", "en", "es/blog/pagina/3.html", "/es/blog/pagina/3", "es"),
        ("es/blog/pagina/3.html", "/es/blog/pagina/3", "es", "blog/page/3.html", "/blog/page/3", "en"),
        ("blog/topic/podup/2.html", "/blog/topic/podup/2", "en",
         "es/blog/tema/podup/2.html", "/es/blog/tema/podup/2", "es"),
        ("es/blog/tema/podup.html", "/es/blog/tema/podup", "es",
         "blog/topic/podup.html", "/blog/topic/podup", "en"),
    )

    def test_a_page_in_one_language_names_only_itself(self):
        for name, path, lang, *_ in self.ROWS:
            with self.subTest(path=path):
                self.assertEqual(fixture.report(self, check_seo, {name: alone(path, lang)}), [])

    def test_it_may_not_leave_out_a_page_that_was_built(self):
        for name, path, lang, other_name, other_path, other_lang in self.ROWS:
            with self.subTest(path=path):
                changes = {name: alone(path, lang), other_name: alone(other_path, other_lang)}
                errors = fixture.report(self, check_seo, changes)
                self.assertEqual(len(errors), 2)
                self.assertTrue(all("hreflang set is" in error for error in errors))

    def test_it_may_not_name_another_page_for_the_missing_language(self):
        rows = (
            ("blog/page/3.html", "/blog/page/3", "en", "/blog/page/3", "/es"),
            ("es/blog/pagina/3.html", "/es/blog/pagina/3", "es", "/", "/es/blog/pagina/3"),
        )
        for name, path, lang, english, spanish in rows:
            with self.subTest(path=path):
                changes = {name: fixture.page(path, lang, english, spanish)}
                self.assertNotEqual(fixture.report(self, check_seo, changes), [])

    def test_a_pair_must_link_back(self):
        changes = {
            "blog/page/2.html": fixture.page("/blog/page/2", "en", "/blog/page/2", "/es/blog/pagina/2"),
            "es/blog/pagina/2.html": fixture.page("/es/blog/pagina/2", "es", "/", "/es/blog/pagina/2"),
        }
        errors = fixture.report(self, check_seo, changes)
        self.assertTrue(any("does not link back" in error for error in errors))

    def test_no_other_page_may_stand_alone(self):
        errors = fixture.report(self, check_seo, {"blog/a2.html": alone("/blog/a2", "en")})
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
