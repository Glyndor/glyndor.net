import base64
import hashlib
import unittest

import check_csp
import fixture
import pages

INLINE = "document.title='x'"
DIGEST = "sha256-" + base64.b64encode(hashlib.sha256(INLINE.encode()).digest()).decode()
NOT_LISTED = (
    f"index.html: inline script {DIGEST} is not one of the scripts of the site; "
    "a script of the site changed, and its digest has to be looked at and put in the list"
)


class Inline(unittest.TestCase):
    def test_an_inline_script_with_its_own_digest_in_the_policy_is_refused(self):
        page = fixture.files()["index.html"]
        text = page.replace("</body>", f"<script>{INLINE}</script></body>", 1)
        text = text.replace("script-src 'self' ", f"script-src 'self' '{DIGEST}' ", 1)
        dist = fixture.build(self, {"index.html": text})
        self.assertEqual(check_csp.check(dist, pages.load(dist), fixture.SCRIPTS), [NOT_LISTED])

    def test_a_policy_that_names_report_uri_is_refused(self):
        for directive in ("report-uri", "report-to"):
            with self.subTest(directive):
                text = fixture.files()["index.html"].replace(
                    fixture.CSP, fixture.CSP + f" {directive} https://evil.example/r;", 1
                )
                self.assertEqual(
                    fixture.report(self, check_csp, {"index.html": text}),
                    [f"index.html: policy names {directive}, which the site does not use"],
                )

    def test_a_stylesheet_link_that_is_not_a_css_file_of_astro_is_refused(self):
        link = '<link rel="stylesheet" href="/sitemap-0.xml"></head>'
        text = fixture.files()["index.html"].replace("</head>", link, 1)
        self.assertEqual(
            fixture.report(self, check_csp, {"index.html": text}),
            ["index.html: stylesheet /sitemap-0.xml is not a .css file of _astro"],
        )


    def test_an_entry_that_no_page_uses_is_refused(self):
        unused = "sha256-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="
        dist = fixture.build(self)
        self.assertEqual(
            check_csp.check(dist, pages.load(dist), fixture.SCRIPTS | {unused}),
            [f"inline_scripts.py: {unused} is used by no page of the site; remove it from the list"],
        )

if __name__ == "__main__":
    unittest.main()
