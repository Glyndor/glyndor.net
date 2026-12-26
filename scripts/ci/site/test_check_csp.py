import unittest
import warnings
from pathlib import Path

import check_csp
import fixture
import pages
import references


def with_body(test, body):
    return fixture.report(test, check_csp, {"index.html": fixture.page("/", "en", "/", "/es", body)})


def replaced(test, old, new):
    return fixture.report(test, check_csp, {"index.html": fixture.files()["index.html"].replace(old, new)})


POLICY = f'<meta http-equiv="content-security-policy" content="{fixture.CSP}">'
MISPLACED = ["index.html: a content policy outside <head> is ignored by browsers"]


def policy_moved(test, where, placed):
    """The site with its head policy taken out and the same policy written at another place."""
    text = fixture.files()["index.html"].replace(POLICY, "", 1)
    return fixture.report(test, check_csp, {"index.html": text.replace(where, placed, 1)})


class Policy(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_csp, {}), [])

    def test_a_page_without_policy_fails(self):
        errors = replaced(self, "content-security-policy", "x-nothing")
        self.assertEqual(errors, ["index.html: 0 policies, expected 1"])

    def test_unsafe_inline_fails(self):
        errors = replaced(self, "style-src 'self';", "style-src 'self' 'unsafe-inline';")
        self.assertEqual(errors, ["index.html: policy allows 'unsafe-inline'"])

    def test_missing_default_source_fails(self):
        errors = replaced(self, "default-src 'self'; ", "")
        self.assertEqual(errors, ["index.html: default-src is not 'self'"])

    def test_style_attribute_fails(self):
        errors = with_body(self, '<p style="color:red">x</p>')
        self.assertEqual(errors, ["index.html: p has style="])

    def test_event_handler_fails(self):
        errors = with_body(self, '<button onclick="go()">x</button>')
        self.assertEqual(errors, ["index.html: button has onclick="])

    def test_unhashed_script_fails(self):
        errors = with_body(self, "<script>alert(1)</script>")
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_unhashed_style_fails(self):
        errors = with_body(self, "<style>p{}</style>")
        self.assertEqual(errors, ["index.html: inline style without a hash in the policy"])

    def test_structured_data_needs_no_hash(self):
        self.assertEqual(with_body(self, '<script type="application/ld+json">{}</script>'), [])

    def test_unsafe_keyword_in_any_case_fails(self):
        errors = replaced(self, "script-src 'self' 'sha256", "script-src 'self' 'UNSAFE-INLINE' 'sha256")
        self.assertEqual(errors, ["index.html: policy allows 'unsafe-inline'"])

    def test_repeated_directive_is_reported(self):
        policy = "default-src 'none'; default-src 'self'; script-src 'self'; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: default-src is not 'self'", errors)
        self.assertIn("index.html: policy repeats default-src", errors)

    def test_json_data_block_needs_no_hash(self):
        self.assertEqual(with_body(self, '<script type="application/json">{"a":1}</script>'), [])

    def test_module_block_without_hash_fails(self):
        errors = with_body(self, '<script type="module">x()</script>')
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_javascript_type_in_any_case_without_hash_fails(self):
        errors = with_body(self, '<script type="TEXT/JAVASCRIPT">x()</script>')
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_ecmascript_type_without_hash_fails(self):
        errors = with_body(self, '<script type="text/ecmascript">x()</script>')
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_javascript_version_type_without_hash_fails(self):
        errors = with_body(self, '<script type="text/javascript1.5">x()</script>')
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_javascript_type_with_parameter_without_hash_fails(self):
        errors = with_body(self, '<script type="text/javascript; charset=utf-8">x()</script>')
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_repeated_directive_in_any_case_is_reported(self):
        policy = f"default-src 'self'; SCRIPT-SRC *; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        # The first script-src (*) is the effective one, so the page's own hashed script is not allowed.
        self.assertEqual(
            errors,
            [
                "index.html: policy repeats script-src",
                "index.html: script-src allows any origin",
                "index.html: inline script without a hash in the policy",
            ],
        )

    def test_wildcard_script_source_fails(self):
        errors = replaced(self, "script-src 'self' 'sha256", "script-src * 'sha256")
        self.assertEqual(errors, ["index.html: script-src allows any origin"])

    def test_stylesheet_token_in_rel_is_checked(self):
        errors = with_body(self, '<link rel="preload stylesheet" href="https://cdn.example/x.css">')
        self.assertEqual(errors, ["index.html: https://cdn.example/x.css is not served by this site"])

    def test_stylesheet_rel_in_any_case_is_checked(self):
        errors = with_body(self, '<link rel="Stylesheet" href="https://cdn.example/x.css">')
        self.assertEqual(errors, ["index.html: https://cdn.example/x.css is not served by this site"])

    def test_style_before_policy_fails(self):
        style = "p{color:red}"
        text = fixture.files()["index.html"]
        text = text.replace("<head><meta", f"<head><style>{style}</style><meta", 1)
        text = text.replace("style-src 'self';", f"style-src 'self' {check_csp.digest(style)};")
        errors = fixture.report(self, check_csp, {"index.html": text})
        self.assertEqual(errors, ["index.html: style comes before the policy"])

    def test_non_utf8_script_is_reported(self):
        directory = fixture.build(self)
        Path(directory, "_astro", "a.js").write_bytes(b"\xff")
        scripts = fixture.page_scripts(pages.load(directory))
        self.assertEqual(check_csp.check(directory, pages.load(directory), scripts), ["a.js: not valid UTF-8"])

    def test_javascript_form_action_fails(self):
        errors = with_body(self, '<form action="javascript:x()"></form>')
        self.assertEqual(errors, ["index.html: javascript: link"])

    def test_javascript_formaction_in_any_case_fails(self):
        errors = with_body(self, '<button formaction="JavaScript:x()">x</button>')
        self.assertEqual(errors, ["index.html: javascript: link"])

    def test_javascript_href_with_tab_fails(self):
        errors = with_body(self, '<a href="java&#9;script:x()">x</a>')
        self.assertEqual(errors, ["index.html: javascript: link"])

    def test_external_script_fails(self):
        errors = with_body(self, '<script src="https://example.org/a.js"></script>')
        self.assertEqual(len(errors), 1)

    def test_dead_router_listener_fails(self):
        errors = fixture.report(self, check_csp, {"_astro/b.js": 'addEventListener("astro:page-load",f)'})
        self.assertEqual(len(errors), 1)

    def test_script_elem_wildcard_wins_over_hash_in_script_src(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "script-src-elem *; style-src 'self';"
        )
        errors = replaced(self, fixture.CSP, policy)
        self.assertEqual(
            errors,
            ["index.html: script-src-elem allows any origin", "index.html: inline script without a hash in the policy"],
        )

    def test_hash_only_in_script_src_does_not_allow_script_when_script_src_elem_is_present(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "script-src-elem 'self'; style-src 'self';"
        )
        errors = replaced(self, fixture.CSP, policy)
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_hash_only_in_script_src_elem_allows_script(self):
        policy = (
            f"default-src 'self'; script-src 'self'; "
            f"script-src-elem 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        )
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_hash_in_script_src_allows_script_without_script_src_elem(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_hash_in_default_src_is_not_reported_as_a_missing_hash(self):
        # Existing rules are kept: default-src must be exactly 'self', and a policy names script-src.
        policy = f"default-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertEqual(errors, ["index.html: default-src is not 'self'", "index.html: policy lacks script-src"])

    def test_no_hash_in_default_src_when_script_src_is_absent_fails(self):
        policy = "default-src 'self'; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertEqual(
            errors,
            ["index.html: policy lacks script-src", "index.html: inline script without a hash in the policy"],
        )

    def test_style_elem_wildcard_fails(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "style-src 'self'; style-src-elem *;"
        )
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: style-src-elem allows any origin"])

    def test_script_attr_unsafe_inline_fails(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "script-src-attr 'unsafe-inline'; style-src 'self';"
        )
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'unsafe-inline'"])

    def test_style_attr_unsafe_inline_fails(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "style-src 'self'; style-src-attr 'unsafe-inline';"
        )
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'unsafe-inline'"])

    def test_directive_names_in_upper_case_are_seen(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "SCRIPT-SRC-ELEM *; style-src 'self';"
        )
        self.assertEqual(
            replaced(self, fixture.CSP, policy),
            ["index.html: script-src-elem allows any origin", "index.html: inline script without a hash in the policy"],
        )

    def test_a_directive_separated_by_a_tab_is_seen(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "script-src-elem\t*; style-src 'self';"
        )
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: script-src-elem allows any origin", errors)

    def test_a_policy_split_over_lines_stays_valid(self):
        policy = f"default-src 'self';\n  script-src 'self' 'sha256-{fixture.DIGEST}';\n  style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_a_scheme_source_in_upper_case_fails(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' Data:; "
            "style-src 'self';"
        )
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: script-src allows any origin", errors)

    def test_a_host_source_is_not_an_any_origin_source(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' https://cdn.example; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertNotIn("index.html: script-src allows any origin", errors)
        self.assertEqual(errors, ["index.html: script-src allows https://cdn.example"])

    def test_an_unclosed_script_fails(self):
        text = fixture.files()["index.html"].replace("</body></html>", "<script>alert(1)")
        errors = fixture.report(self, check_csp, {"index.html": text})
        self.assertIn("index.html: a script or style element is not closed", errors)

    def test_a_closed_script_with_its_hash_stays_valid(self):
        text = fixture.files()["index.html"].replace("</body></html>", "<script>console.log(1)</script></body></html>")
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [])

    def test_a_script_that_cannot_be_read_does_not_hide_the_page_findings(self):
        directory = fixture.build(self)
        Path(directory, "_astro", "a.js").write_bytes(b"\xff")
        Path(directory, "_astro", "a.js").chmod(0o000)
        self.addCleanup(Path(directory, "_astro", "a.js").chmod, 0o644)
        errors = check_csp.check(directory, pages.load(directory), fixture.page_scripts(pages.load(directory)))
        self.assertTrue(any("could not be read" in error for error in errors), errors)

    def test_a_readable_script_without_findings_stays_valid(self):
        directory = fixture.build(self)
        Path(directory, "_astro", "a.js").write_text("console.log(2)", encoding="utf-8")
        scripts = fixture.page_scripts(pages.load(directory))
        self.assertEqual(check_csp.check(directory, pages.load(directory), scripts), [])

    def test_a_sha512_hash_is_accepted(self):
        policy = (
            f"default-src 'self'; script-src 'self' {check_csp.digest('console.log(1)', 'sha512')}; "
            "style-src 'self';"
        )
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_a_relative_script_of_this_site_is_refused(self):
        errors = with_body(self, '<script src="a.js"></script>')
        self.assertEqual(errors, fixture.script_file("a.js"))

    def test_a_backslash_reference_to_another_host_is_refused(self):
        errors = with_body(self, '<script src="/\\evil.example/a.js"></script>')
        self.assertEqual(errors, ["index.html: /\\evil.example/a.js is not served by this site"])

    def test_a_protocol_relative_script_is_still_refused(self):
        errors = with_body(self, '<script src="//example.org/a.js"></script>')
        self.assertEqual(errors, ["index.html: //example.org/a.js is not served by this site"])

    def test_a_policy_with_a_non_ascii_space_is_refused(self):
        text = fixture.files()["index.html"].replace(
            fixture.CSP,
            f"default-src 'self'&nbsp;; script-src 'self' 'sha256-{fixture.DIGEST}'&nbsp;; style-src 'self'&nbsp;;",
        )
        errors = fixture.report(self, check_csp, {"index.html": text})
        self.assertIn("index.html: policy carries a character the browser refuses", errors)
        self.assertIn("index.html: default-src is not 'self'", errors)

    def test_a_comment_with_a_self_closing_script_is_not_a_finding(self):
        self.assertEqual(with_body(self, "<!-- <script/> -->"), [])

    def test_a_script_text_with_a_self_closing_script_is_not_a_finding(self):
        errors = with_body(self, '<script>var s = "<script/>";</script>')
        self.assertNotIn("index.html: a script or style element is not closed", errors)

    def test_an_attribute_value_with_a_self_closing_script_is_not_a_finding(self):
        errors = with_body(self, '<a title="<script/>">x</a>')
        self.assertNotIn("index.html: a script or style element is not closed", errors)

    def test_a_self_closing_script_is_still_a_finding(self):
        errors = with_body(self, "<script/>")
        self.assertIn("index.html: a script or style element is not closed", errors)

    def test_a_wildcard_host_with_a_scheme_allows_any_origin(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' https://*; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: script-src allows any origin", errors)

    def test_a_wildcard_host_with_a_port_allows_any_origin(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' *:443; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: script-src allows any origin", errors)

    def test_a_subdomain_wildcard_is_not_an_any_origin_source(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' https://*.example.com; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertNotIn("index.html: script-src allows any origin", errors)
        self.assertEqual(errors, ["index.html: script-src allows https://*.example.com"])

    def test_the_check_runs_with_deprecation_warnings_as_errors(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            self.assertEqual(fixture.report(self, check_csp, {}), [])

    def test_a_wildcard_host_with_any_scheme_allows_any_origin(self):
        policy = "default-src 'self'; script-src *://*; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: script-src allows any origin", errors)

    def test_a_wildcard_host_with_http_allows_any_origin(self):
        policy = "default-src 'self'; script-src http://*; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: script-src allows any origin", errors)

    def test_a_host_with_any_scheme_is_not_an_any_origin_source(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' *://example.com; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertNotIn("index.html: script-src allows any origin", errors)
        self.assertEqual(errors, ["index.html: script-src allows *://example.com"])

    def test_a_wildcard_host_in_default_src_allows_any_origin(self):
        policy = f"default-src https://*; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: default-src allows any origin", errors)

    def test_a_wildcard_host_in_script_src_attr_allows_any_origin(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            "script-src-attr https://*; style-src 'self';"
        )
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: script-src-attr allows any origin", errors)

    def test_a_non_ascii_character_and_a_wildcard_host_are_both_reported(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' https://*; "
            "style-src 'self'&nbsp;;"
        )
        errors = replaced(self, fixture.CSP, policy)
        self.assertIn("index.html: policy carries a character the browser refuses", errors)
        self.assertIn("index.html: script-src allows any origin", errors)

    def test_a_self_closing_style_is_still_a_finding(self):
        errors = with_body(self, "<style/>")
        self.assertIn("index.html: a script or style element is not closed", errors)

    def test_every_source_list_directive_refuses_a_wildcard_host(self):
        names = (
            "connect-src", "img-src", "font-src", "frame-src", "worker-src", "media-src", "object-src",
            "manifest-src", "child-src", "prefetch-src", "script-src-elem", "style-src-attr",
            "form-action", "base-uri", "frame-ancestors",
        )
        for name in names:
            with self.subTest(directive=name):
                policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; {name} https://*;"
                errors = replaced(self, fixture.CSP, policy)
                self.assertIn(f"index.html: {name} allows any origin", errors)

    def test_the_real_sites_own_data_schemes_in_img_src_and_font_src_pass(self):
        policy = (
            f"default-src 'self'; img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
            f"script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        )
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_a_blob_scheme_in_media_src_passes(self):
        policy = f"default-src 'self'; media-src blob:; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_network_wildcards_in_passive_directives_allow_any_origin(self):
        for name, value in (("img-src", "https:"), ("img-src", "*"), ("font-src", "https://*"), ("img-src", "ws:")):
            with self.subTest(directive=name, value=value):
                policy = f"default-src 'self'; {name} {value}; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
                errors = replaced(self, fixture.CSP, policy)
                self.assertIn(f"index.html: {name} allows any origin", errors)

    def test_local_schemes_in_active_directives_are_refused(self):
        cases = (
            ("style-src-elem", "data:", "style-src-elem allows data: content"),
            ("object-src", "data:", "object-src allows data: content"),
            ("frame-src", "data:", "frame-src allows data: content"),
            ("worker-src", "blob:", "worker-src allows blob: content"),
            ("connect-src", "data:", "connect-src allows data: content"),
            ("default-src", "data:", "default-src allows data: content"),
        )
        for name, value, finding in cases:
            with self.subTest(directive=name, value=value):
                policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; {name} {value};"
                if name == "default-src":
                    policy = f"default-src {value}; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
                errors = replaced(self, fixture.CSP, policy)
                self.assertIn(f"index.html: {finding}", errors)

    def test_a_local_scheme_in_script_src_keeps_the_any_origin_wording(self):
        # Pinned by test_a_scheme_source_in_upper_case_fails: script-src keeps its existing wording.
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}' data:; style-src 'self';"
        self.assertIn("index.html: script-src allows any origin", replaced(self, fixture.CSP, policy))

    def test_local_schemes_in_upper_case_match_the_lower_case_findings(self):
        cases = (
            ("img-src", "Data:"), ("font-src", "DATA:"), ("media-src", "Blob:"),
            ("style-src-elem", "Data:"), ("object-src", "Data:"), ("frame-src", "Data:"),
            ("worker-src", "Blob:"), ("connect-src", "Data:"), ("default-src", "Data:"),
            ("script-src", "Data:"),
        )
        for name, value in cases:
            with self.subTest(directive=name):
                upper = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; {name} {value};"
                lower = upper.replace(value, value.lower())
                self.assertEqual(replaced(self, fixture.CSP, upper), replaced(self, fixture.CSP, lower))

    def test_a_directive_that_takes_no_source_list_is_not_held_to_it(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; sandbox https://*;"
        )
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_an_unparseable_script_reference_is_a_finding(self):
        errors = with_body(self, '<p style="x">x</p><script src="http://["></script>')
        self.assertIn("index.html: http://[ is not served by this site", errors)
        self.assertIn("index.html: p has style=", errors)

    def test_an_unparseable_protocol_relative_stylesheet_is_a_finding(self):
        errors = with_body(self, '<link rel="stylesheet" href="//[">')
        self.assertIn("index.html: //[ is not served by this site", errors)

    def test_a_base_element_with_an_other_origin_is_a_finding(self):
        errors = with_body(self, '<base href="https://evil.example/"><script src="app.js"></script>')
        self.assertIn("index.html: carries a <base> element", errors)

    def test_a_base_element_with_a_root_href_is_a_finding(self):
        self.assertIn("index.html: carries a <base> element", with_body(self, '<base href="/">'))

    def test_a_base_element_in_upper_case_is_a_finding(self):
        errors = with_body(self, '<BASE href="https://evil.example/">')
        self.assertIn("index.html: carries a <base> element", errors)

    def test_a_policy_in_a_template_in_head_is_ignored(self):
        errors = policy_moved(self, '<link rel="stylesheet"', f"<template>{POLICY}</template><link rel=\"stylesheet\"")
        self.assertEqual(errors, MISPLACED + ["index.html: 0 policies, expected 1"])

    def test_a_policy_in_a_noscript_in_head_is_ignored(self):
        errors = policy_moved(self, '<link rel="stylesheet"', f"<noscript>{POLICY}</noscript><link rel=\"stylesheet\"")
        self.assertEqual(errors, MISPLACED + ["index.html: 0 policies, expected 1"])

    def test_a_policy_in_body_is_ignored(self):
        errors = policy_moved(self, "<body>", f"<body>{POLICY}")
        self.assertEqual(errors, MISPLACED + ["index.html: 0 policies, expected 1"])

    def test_a_policy_after_head_is_ignored(self):
        errors = policy_moved(self, "</head>", f"</head>{POLICY}")
        self.assertEqual(errors, MISPLACED + ["index.html: 0 policies, expected 1"])

    def test_a_policy_in_head_beside_a_template_and_a_noscript_in_body_is_read(self):
        body = "<template><p>x</p></template><noscript><p>y</p></noscript>"
        self.assertEqual(with_body(self, body), [])

    def test_a_repeated_attribute_is_a_finding(self):
        self.assertEqual(with_body(self, '<a href="/" href="/x">x</a>'), ["index.html: a repeats the attribute href"])

    def test_a_repeated_http_equiv_is_read_at_its_first_value(self):
        text = fixture.files()["index.html"].replace(
            f'<meta http-equiv="content-security-policy" content="{fixture.CSP}">',
            f'<meta http-equiv="refresh" http-equiv="content-security-policy" content="{fixture.CSP}">',
        )
        errors = fixture.report(self, check_csp, {"index.html": text})
        self.assertEqual(
            errors, ["index.html: 0 policies, expected 1", "index.html: meta repeats the attribute http-equiv"]
        )

    def test_a_repeated_content_is_read_at_its_first_value(self):
        first = fixture.CSP.replace("default-src 'self'", "default-src 'none'")
        repeated = f'content="{first}" content="{fixture.CSP}"'
        text = fixture.files()["index.html"].replace(f'content="{fixture.CSP}"', repeated, 1)
        errors = fixture.report(self, check_csp, {"index.html": text})
        self.assertEqual(
            errors, ["index.html: default-src is not 'self'", "index.html: meta repeats the attribute content"]
        )

    def test_two_policies_in_head_are_refused(self):
        meta = f'<meta http-equiv="content-security-policy" content="{fixture.CSP}">'
        text = fixture.files()["index.html"].replace(meta, meta + meta, 1)
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), ["index.html: 2 policies, expected 1"])

    def test_a_policy_after_a_self_closing_template_is_ignored(self):
        # The parser ignores the slash on template, so the template stays open over the policy.
        errors = policy_moved(self, '<link rel="stylesheet"', f'<template/>{POLICY}<link rel="stylesheet"')
        self.assertEqual(errors, MISPLACED + ["index.html: 0 policies, expected 1"])

    def test_a_policy_after_a_self_closing_noscript_is_ignored(self):
        errors = policy_moved(self, '<link rel="stylesheet"', f'<noscript/>{POLICY}<link rel="stylesheet"')
        self.assertEqual(errors, MISPLACED + ["index.html: 0 policies, expected 1"])

    def test_a_policy_after_a_self_closing_template_and_its_end_tag_is_read(self):
        errors = policy_moved(self, '<link rel="stylesheet"', f'<template/></template>{POLICY}<link rel="stylesheet"')
        self.assertEqual(errors, [])

    def test_a_self_closing_policy_meta_in_head_is_read(self):
        text = fixture.files()["index.html"].replace(POLICY, POLICY[:-1] + "/>", 1)
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [])

    def test_a_policy_after_a_self_closing_body_is_ignored(self):
        # The body opens at the slash and ends the head, so the policy after it is in the body.
        errors = policy_moved(self, '<link rel="stylesheet"', f'<body/>{POLICY}<link rel="stylesheet"')
        self.assertEqual(errors, MISPLACED + ["index.html: 0 policies, expected 1"])


class ReferenceForms(unittest.TestCase):
    """How a browser reads a reference: a reference it sends to another host is never this site's."""

    def test_a_reference_with_two_or_more_leading_slashes_is_not_this_site(self):
        for reference in ("///evil.example/x.js", "////evil.example/x.js", "/\\/evil.example/x.js", "\\\\\\evil.example/x.js"):
            with self.subTest(reference=reference):
                self.assertFalse(references.served_by_this_site(reference, "/"))

    def test_a_scheme_reference_to_another_host_or_with_an_explicit_port_is_not_this_site(self):
        # The port is kept on purpose: the host must match exactly, so https://glyndor.net:443 is refused too.
        for reference in (
            "https:///glyndor.net.evil.example/x.js",
            "https:/evil.example/x.js",
            "https:evil.example/x.js",
            "https://glyndor.net@evil.example/",
            "https://glyndor.net./x.js",
            "https://glyndor.net:443/x.js",
        ):
            with self.subTest(reference=reference):
                self.assertFalse(references.served_by_this_site(reference, "/"))

    def test_a_root_relative_reference_is_this_site(self):
        self.assertTrue(references.served_by_this_site("/x.js", "/"))

    def test_a_bare_relative_reference_is_this_site(self):
        self.assertTrue(references.served_by_this_site("x.js", "/"))

    def test_a_dot_relative_reference_is_this_site(self):
        self.assertTrue(references.served_by_this_site("./x.js", "/"))

    def test_a_parent_relative_reference_is_this_site(self):
        self.assertTrue(references.served_by_this_site("../x.js", "/"))

    def test_an_absolute_reference_to_this_host_is_this_site(self):
        self.assertTrue(references.served_by_this_site("https://glyndor.net/x.js", "/"))

    def test_an_upper_case_absolute_reference_to_this_host_is_this_site(self):
        self.assertTrue(references.served_by_this_site("HTTPS://GLYNDOR.NET/x.js", "/"))

    def test_a_fragment_on_a_reference_is_this_site(self):
        self.assertTrue(references.served_by_this_site("/x.js#top", "/"))

    def test_an_empty_query_on_a_reference_is_this_site(self):
        self.assertTrue(references.served_by_this_site("/x.js?", "/"))


class SvgScript(unittest.TestCase):
    """A script in an SVG reads its file from href or xlink:href, and is checked as its src would be."""

    def test_a_foreign_svg_script_href_is_refused(self):
        errors = with_body(self, '<svg><script href="https://evil.example/a.js"></script></svg>')
        self.assertEqual(errors, ["index.html: https://evil.example/a.js is not served by this site"])

    def test_a_foreign_svg_script_xlink_href_is_refused(self):
        errors = with_body(self, '<svg><script xlink:href="https://evil.example/a.js"></script></svg>')
        self.assertEqual(errors, ["index.html: https://evil.example/a.js is not served by this site"])

    def test_an_html_script_href_is_not_read_as_its_file(self):
        errors = with_body(self, '<script href="https://cdn.example/x.js">alert(1)</script>')
        self.assertEqual(errors, ["index.html: inline script without a hash in the policy"])

    def test_an_svg_script_href_of_another_host_is_read_as_its_file(self):
        errors = with_body(self, '<svg><script href="https://cdn.example/x.js">alert(1)</script></svg>')
        self.assertEqual(errors, ["index.html: https://cdn.example/x.js is not served by this site"])

    def test_a_local_svg_script_href_of_this_site_is_refused(self):
        self.assertEqual(with_body(self, '<svg><script href="a.js"></script></svg>'), fixture.script_file("a.js"))

    def test_an_svg_script_with_two_or_more_sources_is_refused(self):
        for sources in ('src="a.js" href="b.js"', 'href="a.js" xlink:href="b.js"', 'src="a.js" xlink:href="b.js"'):
            with self.subTest(sources=sources):
                errors = with_body(self, f"<svg><script {sources}></script></svg>")
                self.assertEqual(errors, ["index.html: script has more than one of src, href and xlink:href"])


if __name__ == "__main__":
    unittest.main()
