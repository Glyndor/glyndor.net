import unittest

import check_metadata
import fixture


def titled(path, lang, english, spanish, title, description, noindex=False):
    head = f'<title>{title}</title><meta name="description" content="{description}">'
    return fixture.page(path, lang, english, spanish, noindex=noindex).replace("<head>", "<head>" + head, 1)


DESCRIPTION = "A plain description of this page that is long enough to pass the length rule."


def good(**overrides):
    changes = {
        "index.html": titled("/", "en", "/", "/es", "Home", DESCRIPTION),
        "es.html": titled("/es", "es", "/", "/es", "Inicio", DESCRIPTION + " En español."),
        "404.html": titled("/404", "en", "", "", "Not found", DESCRIPTION + " Missing.", noindex=True),
        "es/404.html": titled("/es/404", "es", "", "", "No encontrada", DESCRIPTION + " Falta.", noindex=True),
    }
    changes.update(overrides)
    return changes


class Metadata(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_metadata, good()), [])

    def test_missing_title_fails(self):
        changes = good(**{"index.html": fixture.page("/", "en", "/", "/es")})
        self.assertEqual(len(fixture.report(self, check_metadata, changes)), 2)

    def test_two_titles_fail(self):
        page = titled("/", "en", "/", "/es", "Home", DESCRIPTION).replace("</head>", "<title>Two</title></head>")
        errors = fixture.report(self, check_metadata, good(**{"index.html": page}))
        self.assertEqual(errors, ["index.html: has 2 <title> elements, must have one"])

    def test_two_descriptions_fail(self):
        extra = '<meta name="description" content="Another description of this page that is long enough to pass.">'
        page = titled("/", "en", "/", "/es", "Home", DESCRIPTION).replace("</head>", extra + "</head>")
        errors = fixture.report(self, check_metadata, good(**{"index.html": page}))
        self.assertEqual(errors, ['index.html: has 2 meta name="description", must have one'])

    def test_title_of_60_passes_and_61_fails(self):
        at_limit = titled("/", "en", "/", "/es", "t" * 60, DESCRIPTION)
        over = titled("/", "en", "/", "/es", "t" * 61, DESCRIPTION)
        self.assertEqual(fixture.report(self, check_metadata, good(**{"index.html": at_limit})), [])
        self.assertEqual(
            fixture.report(self, check_metadata, good(**{"index.html": over})),
            ["index.html: title is 61 characters, at most 60"],
        )

    def test_entities_count_as_one_character(self):
        title = "t" * 58 + "&amp;"
        page = titled("/", "en", "/", "/es", title, DESCRIPTION)
        self.assertEqual(fixture.report(self, check_metadata, good(**{"index.html": page})), [])

    def test_description_entities_count_as_decoded_characters(self):
        # 53 characters in the source, 49 once "&amp;" is decoded: the decoded length is the one judged.
        page = titled("/", "en", "/", "/es", "Home", "d" * 48 + "&amp;")
        errors = fixture.report(self, check_metadata, good(**{"index.html": page}))
        self.assertEqual(errors, ["index.html: description is 49 characters, must be 50 to 160"])

    def test_description_bounds_are_inclusive(self):
        for length, passes in ((49, False), (50, True), (160, True), (161, False)):
            page = titled("/", "en", "/", "/es", "Home", "d" * length)
            errors = fixture.report(self, check_metadata, good(**{"index.html": page}))
            self.assertEqual(errors == [], passes, length)

    def test_missing_description_fails(self):
        page = fixture.page("/", "en", "/", "/es").replace("<head>", "<head><title>Home</title>", 1)
        errors = fixture.report(self, check_metadata, good(**{"index.html": page}))
        self.assertEqual(errors, ['index.html: has 0 meta name="description", must have one'])

    def test_empty_description_fails_with_its_length(self):
        page = titled("/", "en", "/", "/es", "Home", "")
        errors = fixture.report(self, check_metadata, good(**{"index.html": page}))
        self.assertEqual(errors, ["index.html: description is 0 characters, must be 50 to 160"])

    def test_same_title_in_one_language_fails(self):
        page = titled("/architecture", "en", "/architecture", "/es", "Home", DESCRIPTION + " Otra.")
        errors = fixture.report(self, check_metadata, good(**{"architecture.html": page}))
        self.assertEqual(len(errors), 1)
        self.assertRegex(errors[0], r"^(architecture|index)\.html: title repeats (architecture|index)\.html in language en$")

    def test_titles_equal_after_decoding_fail(self):
        index = titled("/", "en", "/", "/es", "A&amp;B", DESCRIPTION)
        missing = titled("/404", "en", "", "", "A&#38;B", DESCRIPTION + " Missing.", noindex=True)
        errors = fixture.report(self, check_metadata, good(**{"index.html": index, "404.html": missing}))
        self.assertEqual(len(errors), 1)
        self.assertRegex(errors[0], r"^(index|404)\.html: title repeats (index|404)\.html in language en$")

    def test_same_title_in_two_languages_passes(self):
        page = titled("/es", "es", "/", "/es", "Home", DESCRIPTION + " Otra.")
        self.assertEqual(fixture.report(self, check_metadata, good(**{"es.html": page})), [])

    def test_same_description_in_one_language_fails(self):
        page = titled("/architecture", "en", "/architecture", "/es", "Other", DESCRIPTION + " Missing.")
        errors = fixture.report(self, check_metadata, good(**{"architecture.html": page}))
        self.assertEqual(len(errors), 1)
        self.assertRegex(errors[0], r"^(architecture|404)\.html: description repeats (architecture|404)\.html in language en$")

    def test_descriptions_equal_after_decoding_fail(self):
        index = titled("/", "en", "/", "/es", "Home", DESCRIPTION + " A &amp; B.")
        missing = titled("/404", "en", "", "", "Not found", DESCRIPTION + " A &#38; B.", noindex=True)
        errors = fixture.report(self, check_metadata, good(**{"index.html": index, "404.html": missing}))
        self.assertEqual(len(errors), 1)
        self.assertRegex(errors[0], r"^(index|404)\.html: description repeats (index|404)\.html in language en$")


if __name__ == "__main__":
    unittest.main()
