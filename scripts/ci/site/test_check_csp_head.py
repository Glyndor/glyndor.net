import unittest

import check_csp
import fixture

POLICY = f'<meta http-equiv="content-security-policy" content="{fixture.CSP}">'
LINK = '<link rel="stylesheet"'
MISPLACED = "index.html: a content policy outside <head> is ignored by browsers"
NO_POLICY = "index.html: 0 policies, expected 1"


def policy_moved(test, where, placed):
    """The site with its head policy taken out and the same policy written at another place."""
    text = fixture.files()["index.html"].replace(POLICY, "", 1)
    return fixture.report(test, check_csp, {"index.html": text.replace(where, placed, 1)})


class HeadEnds(unittest.TestCase):
    def test_a_block_element_ends_head(self):
        for element in ("div", "p", "svg", "img", "x-y"):
            with self.subTest(element=element):
                errors = policy_moved(self, LINK, f"<{element}></{element}>{POLICY}{LINK}")
                self.assertEqual(errors, [MISPLACED, NO_POLICY])

    def test_text_ends_head(self):
        self.assertEqual(policy_moved(self, LINK, f"x{POLICY}{LINK}"), [MISPLACED, NO_POLICY])

    def test_a_head_tag_after_body_does_not_reopen_head(self):
        self.assertEqual(policy_moved(self, "<body>", f"<body><head>{POLICY}"), [MISPLACED, NO_POLICY])

    def test_a_head_tag_after_head_does_not_reopen_head(self):
        self.assertEqual(policy_moved(self, "</head>", f"</head><head>{POLICY}"), [MISPLACED, NO_POLICY])

    def test_a_policy_after_a_self_closing_title_is_ignored(self):
        # The parser ignores the slash on title, so the title stays open over the policy.
        self.assertEqual(policy_moved(self, LINK, f"<title/>{POLICY}</title>{LINK}"), [MISPLACED, NO_POLICY])

    def test_a_policy_inside_title_text_is_ignored(self):
        # Whether the parser reports the meta as a tag depends on its version; either way it is not read.
        errors = policy_moved(self, LINK, f"<title>x{POLICY}</title>{LINK}")
        self.assertIn(NO_POLICY, errors)
        self.assertTrue(set(errors) <= {MISPLACED, NO_POLICY}, errors)

    def test_a_non_breaking_space_ends_head(self):
        self.assertEqual(policy_moved(self, LINK, f"&nbsp;{POLICY}{LINK}"), [MISPLACED, NO_POLICY])

    def test_a_policy_inside_script_or_style_text_is_not_a_policy(self):
        # The meta is text there, not a tag, so no misplaced finding: only the missing policy.
        script = f'<script type="application/json">{POLICY}</script>'
        self.assertEqual(policy_moved(self, LINK, f"{script}{LINK}"), [NO_POLICY])
        style = f"<style>{POLICY}</style>"
        self.assertEqual(policy_moved(self, LINK, f"{style}{LINK}"), [NO_POLICY])

    def test_end_head_inside_a_template_ends_head(self):
        self.assertEqual(policy_moved(self, LINK, f"<template></head></template>{POLICY}{LINK}"), [MISPLACED, NO_POLICY])

    def test_a_meta_before_any_head_tag_is_read_from_the_implicit_head(self):
        text = fixture.files()["index.html"].replace("<head>", "", 1).replace("</head>", "", 1)
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [])

    def test_a_policy_after_a_script_that_may_hide_its_end_is_ignored(self):
        script = '<script type="application/ld+json">{"x":"<!--<script>"}</script>' + POLICY + "--></script>"
        errors = policy_moved(self, LINK, script + LINK)
        self.assertEqual(errors, [MISPLACED, NO_POLICY])

    def test_a_plain_script_that_may_hide_its_end_is_ignored(self):
        script = '<script>{"x":"<!--<script>"}</script>' + POLICY + "--></script>"
        self.assertEqual(policy_moved(self, LINK, script + LINK), [MISPLACED, NO_POLICY])

    def test_a_script_that_may_hide_its_end_in_any_case_is_ignored(self):
        script = '<script type="application/ld+json">{"x":"<!--<SCRIPT>"}</script>' + POLICY + "--></script>"
        self.assertEqual(policy_moved(self, LINK, script + LINK), [MISPLACED, NO_POLICY])

    def test_text_between_the_two_starts_is_ignored(self):
        script = '<script type="application/ld+json">{"x":"<!-- a <script>"}</script>' + POLICY + "--></script>"
        self.assertEqual(policy_moved(self, LINK, script + LINK), [MISPLACED, NO_POLICY])

    def test_a_comment_start_alone_in_a_script_still_reads_the_policy(self):
        # The page is read right; it is refused for the raw < alone.
        script = '<script type="application/ld+json">{"x":"<!--"}</script>'
        self.assertEqual(policy_moved(self, LINK, script + POLICY + LINK), [BEFORE_RAW])

    def test_a_script_start_alone_in_a_script_still_reads_the_policy(self):
        # The page is read right; it is refused for the raw < alone.
        script = '<script type="application/ld+json">{"x":"<script>"}</script>'
        self.assertEqual(policy_moved(self, LINK, script + POLICY + LINK), [BEFORE_RAW])

    def test_a_script_start_before_a_comment_start_still_reads_the_policy(self):
        # The page is read right; it is refused for the raw < alone.
        script = '<script type="application/ld+json">{"x":"<script>"}<!--</script>'
        self.assertEqual(policy_moved(self, LINK, script + POLICY + LINK), [BEFORE_RAW])

    def test_a_self_closing_script_or_style_ends_head(self):
        self.assertEqual(policy_moved(self, LINK, f"<script/>{POLICY}{LINK}"), [MISPLACED, NO_POLICY])
        self.assertEqual(policy_moved(self, LINK, f"<style/>{POLICY}{LINK}"), [MISPLACED, NO_POLICY])

    def test_a_marked_section_ends_head(self):
        errors = policy_moved(self, LINK, f"<![CDATA[>]]>{POLICY}{LINK}")
        self.assertEqual(errors, [MISPLACED, NO_POLICY])

    def test_a_processing_instruction_ends_head(self):
        self.assertEqual(policy_moved(self, LINK, f"<?x ?>{POLICY}{LINK}"), [MISPLACED, NO_POLICY])

    def test_an_end_tag_that_starts_the_body_ends_head_in_a_document(self):
        text = f"<!DOCTYPE html><html><head><title>t</title></body>{POLICY}<body><h1>x</h1></body></html>"
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [MISPLACED, NO_POLICY])

    def test_an_end_tag_that_starts_the_body_before_head_ends_head_in_a_document(self):
        text = f"<!DOCTYPE html></body>{POLICY}<head><title>t</title></head><body><h1>x</h1></body></html>"
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [MISPLACED, NO_POLICY])


BEFORE_RAW = "index.html: a script before the policy holds a raw <"


class BeforePolicy(unittest.TestCase):
    NEW = BEFORE_RAW

    def ld_json(self, text):
        return f'<script type="application/ld+json">{text}</script>'

    def test_a_raw_less_than_in_ld_json_before_the_policy_is_refused(self):
        script = self.ld_json('{"name": "a<b"}')
        self.assertIn(self.NEW, policy_moved(self, LINK, f"{script}{POLICY}{LINK}"))

    def test_a_script_end_in_ld_json_before_the_policy_is_refused_by_some_rule(self):
        # A </script> in the text ends the element for the reader, as for a browser: the rest is refused by other rules.
        script = self.ld_json('{"name": "a</script><script>alert(1)</script>"}')
        self.assertTrue(policy_moved(self, LINK, f"{script}{POLICY}{LINK}"))

    def test_an_escaped_less_than_in_ld_json_before_the_policy_passes(self):
        script = self.ld_json('{"name": "a\\u003c/script>\\u003cscript>alert(1)\\u003c/script>"}')
        self.assertNotIn(self.NEW, policy_moved(self, LINK, f"{script}{POLICY}{LINK}"))

    def test_a_raw_less_than_in_ld_json_after_the_policy_is_not_judged_here(self):
        script = self.ld_json('{"name": "a<b"}')
        self.assertNotIn(self.NEW, policy_moved(self, LINK, f"{POLICY}{LINK}{script}"))

    def test_a_page_with_no_script_before_the_policy_is_unchanged(self):
        self.assertEqual(fixture.report(self, check_csp), [])


class HeadStays(unittest.TestCase):
    def read_with(self, addition):
        # The policy is written after the addition, so it is read only if the addition does not end head.
        return policy_moved(self, LINK, f"{addition}{POLICY}{LINK}")

    def test_whitespace_and_comments_do_not_end_head(self):
        self.assertEqual(self.read_with("\n  <!-- a comment -->\n"), [])

    def test_head_elements_do_not_end_head(self):
        self.assertEqual(self.read_with('<link rel="icon" href="/x.svg"><meta name="a" content="b">'), [])

    def test_a_script_and_a_style_do_not_end_head(self):
        digest = check_csp.digest("p{}")
        csp = fixture.CSP.replace("style-src 'self';", f"style-src 'self' {digest};")
        policy = f'<meta http-equiv="content-security-policy" content="{csp}">'
        text = fixture.files()["index.html"].replace(POLICY, "", 1)
        text = text.replace(LINK, f"<script>{fixture.SCRIPT}</script><style>p{{}}</style>{policy}{LINK}", 1)
        # The policy is read, so the only findings are that the script and the style come before it.
        self.assertEqual(
            fixture.report(self, check_csp, {"index.html": text}),
            ["index.html: script comes before the policy", "index.html: style comes before the policy"],
        )

    def test_a_base_element_does_not_end_head(self):
        self.assertEqual(self.read_with('<base href="/">'), ["index.html: carries a <base> element"])

    def test_a_closed_title_does_not_end_head(self):
        self.assertEqual(self.read_with("<title>t</title>"), [])


if __name__ == "__main__":
    unittest.main()
