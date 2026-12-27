import re
import unittest
from pathlib import Path

import check_csp
import fixture
from test_check_csp import replaced


ANALYTICS = check_csp.ANALYTICS_SCRIPT
ORIGIN = check_csp.ANALYTICS_ORIGIN
ENDPOINT = check_csp.ANALYTICS_ENDPOINT
INTEGRITY = check_csp.ANALYTICS_INTEGRITY
OTHER_INTEGRITY = "sha512-" + "A" * 86 + "=="
TOKEN = check_csp.ANALYTICS_TOKEN
TAG = (
    f'<script src="{ANALYTICS}" integrity="{INTEGRITY}" crossorigin="anonymous" '
    f'data-cf-beacon="{{&quot;token&quot;:&quot;{TOKEN}&quot;}}"></script>'
)
ALLOWED = (
    "default-src 'self'; img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
    f"script-src 'self' {ANALYTICS} 'sha256-{fixture.DIGEST}'; connect-src 'self' {ENDPOINT}; style-src 'self';"
)


def with_analytics(test, tag=TAG, policy=ALLOWED):
    """The site with one tag at the end of head, under a policy that allows the analytics script."""
    text = fixture.files()["index.html"].replace(fixture.CSP, policy).replace("</head>", f"{tag}</head>")
    return fixture.report(test, check_csp, {"index.html": text})


class Analytics(unittest.TestCase):
    def test_another_token_is_refused(self):
        tag = TAG.replace(TOKEN, "0" * 32)
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script carries another token"])

    def test_no_token_is_refused(self):
        tag = TAG.replace(f' data-cf-beacon="{{&quot;token&quot;:&quot;{TOKEN}&quot;}}"', "")
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script carries another token"])

    def test_a_good_page_with_the_analytics_script_passes(self):
        self.assertEqual(with_analytics(self), [])

    def test_a_good_page_with_the_analytics_script_at_the_end_of_body_passes(self):
        text = fixture.files()["index.html"].replace(fixture.CSP, ALLOWED).replace("</body>", f"{TAG}</body>")
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [])

    def test_another_host_is_refused_as_a_foreign_script(self):
        tag = TAG.replace(ORIGIN, "https://example.org")
        self.assertEqual(
            with_analytics(self, tag), [f"index.html: {ANALYTICS.replace(ORIGIN, 'https://example.org')} is not served by this site"]
        )

    def test_another_path_on_the_same_host_is_refused(self):
        tag = TAG.replace(ANALYTICS, f"{ORIGIN}/beacon.min.js/vOTHER")
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another path"])

    def test_another_integrity_is_refused(self):
        tag = TAG.replace(INTEGRITY, OTHER_INTEGRITY)
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another integrity"])

    def test_no_integrity_is_refused(self):
        tag = TAG.replace(f' integrity="{INTEGRITY}"', "")
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has no integrity"])

    def test_no_crossorigin_is_refused(self):
        tag = TAG.replace(' crossorigin="anonymous"', "")
        self.assertEqual(with_analytics(self, tag), ['index.html: the analytics script has no crossorigin="anonymous"'])

    def test_text_inside_the_analytics_script_is_refused(self):
        tag = TAG.replace("></script>", ">alert(1)</script>")
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script holds text"])

    def test_two_analytics_scripts_are_refused(self):
        self.assertEqual(with_analytics(self, TAG + TAG), ["index.html: 2 analytics scripts, expected 1"])

    def test_a_policy_without_the_script_url_is_refused(self):
        policy = ALLOWED.replace(f" {ANALYTICS}", "")
        self.assertEqual(with_analytics(self, policy=policy), ["index.html: policy does not allow the analytics script"])

    def test_a_policy_without_the_report_address_is_refused(self):
        policy = ALLOWED.replace(f" {ENDPOINT}", "")
        self.assertEqual(
            with_analytics(self, policy=policy), ["index.html: policy does not allow the analytics report address"]
        )

    def test_an_extra_host_in_script_src_is_refused(self):
        policy = ALLOWED.replace("script-src 'self'", "script-src 'self' https://cdn.example")
        self.assertEqual(with_analytics(self, policy=policy), ["index.html: script-src allows https://cdn.example"])

    def test_an_extra_host_in_connect_src_is_refused(self):
        policy = ALLOWED.replace(f"connect-src 'self' {ENDPOINT}", f"connect-src 'self' {ENDPOINT} https://api.example")
        self.assertEqual(with_analytics(self, policy=policy), ["index.html: connect-src allows https://api.example"])

    def test_the_script_host_without_its_path_in_script_src_is_refused(self):
        policy = ALLOWED.replace(ANALYTICS, ORIGIN)
        self.assertEqual(
            with_analytics(self, policy=policy),
            [
                "index.html: script-src allows https://static.cloudflareinsights.com",
                "index.html: policy does not allow the analytics script",
            ],
        )


class ForeignSources(unittest.TestCase):
    """A directive that takes sources may not name another host, whichever it is."""

    def test_a_foreign_host_in_worker_src_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; worker-src https://evil.example;"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: worker-src allows https://evil.example"])

    def test_a_foreign_host_in_child_src_is_refused_without_worker_src(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; child-src https://evil.example;"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: child-src allows https://evil.example"])

    def test_a_foreign_host_in_frame_src_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; frame-src https://evil.example;"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: frame-src allows https://evil.example"])

    def test_a_foreign_host_in_style_src_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self' https://evil.example;"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: style-src allows https://evil.example"])

    def test_a_foreign_host_in_img_src_is_refused(self):
        policy = f"default-src 'self'; img-src 'self' data: https://evil.example; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: img-src allows https://evil.example"])

    def test_a_foreign_host_in_manifest_src_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self'; manifest-src https://evil.example;"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: manifest-src allows https://evil.example"])


class AnalyticsMarkup(unittest.TestCase):
    """The analytics tag and policy, beyond the cases of Analytics."""

    def test_the_script_in_script_src_only_is_refused_when_script_src_elem_is_present(self):
        policy = ALLOWED.replace("style-src 'self';", f"script-src-elem 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';")
        self.assertEqual(with_analytics(self, policy=policy), ["index.html: policy does not allow the analytics script"])

    def test_the_script_before_the_policy_is_refused(self):
        text = fixture.files()["index.html"].replace(fixture.CSP, ALLOWED).replace("<head>", f"<head>{TAG}", 1)
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), ["index.html: script comes before the policy"])

    def test_no_connect_src_with_default_src_self_only_is_refused(self):
        policy = ALLOWED.replace(f" connect-src 'self' {ENDPOINT};", "")
        self.assertEqual(with_analytics(self, policy=policy), ["index.html: policy does not allow the analytics report address"])

    def test_no_connect_src_with_the_report_address_in_default_src_is_refused(self):
        policy = (
            f"default-src 'self' {ENDPOINT}; img-src 'self' data:; font-src 'self' data:; object-src 'none'; "
            f"script-src 'self' {ANALYTICS} 'sha256-{fixture.DIGEST}'; style-src 'self';"
        )
        self.assertEqual(
            with_analytics(self, policy=policy),
            ["index.html: default-src is not 'self'", f"index.html: default-src allows {ENDPOINT}"],
        )

    def test_the_report_address_in_script_src_is_refused(self):
        policy = ALLOWED.replace("script-src 'self'", f"script-src 'self' {ENDPOINT}")
        self.assertEqual(with_analytics(self, policy=policy), [f"index.html: script-src allows {ENDPOINT}"])

    def test_the_script_address_in_connect_src_is_refused(self):
        policy = ALLOWED.replace(f"connect-src 'self' {ENDPOINT}", f"connect-src 'self' {ENDPOINT} {ANALYTICS}")
        self.assertEqual(with_analytics(self, policy=policy), [f"index.html: connect-src allows {ANALYTICS}"])

    def test_the_script_address_with_a_port_is_refused_as_a_foreign_script(self):
        tag = TAG.replace(ORIGIN, f"{ORIGIN}:443")
        self.assertEqual(with_analytics(self, tag), [f"index.html: {ANALYTICS.replace(ORIGIN, ORIGIN + ':443')} is not served by this site"])

    def test_the_script_address_with_user_info_is_refused_as_a_foreign_script(self):
        source = ANALYTICS.replace("https://", "https://user@")
        self.assertEqual(with_analytics(self, TAG.replace(ANALYTICS, source)), [f"index.html: {source} is not served by this site"])

    def test_the_script_address_with_an_upper_case_host_is_refused(self):
        upper = ANALYTICS.replace("static.cloudflareinsights.com", "STATIC.CLOUDFLAREINSIGHTS.COM")
        self.assertEqual(with_analytics(self, TAG.replace(ANALYTICS, upper)), ["index.html: the analytics script has another address"])

    def test_the_pinned_integrity_with_a_second_hash_is_refused(self):
        tag = TAG.replace(INTEGRITY, f"{INTEGRITY} {OTHER_INTEGRITY}")
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another integrity"])

    def test_the_pinned_tag_with_an_onerror_is_refused(self):
        tag = TAG.replace("></script>", ' onerror="x()"></script>')
        self.assertEqual(with_analytics(self, tag), ["index.html: script has onerror="])

    def test_the_pinned_tag_in_a_template_passes_as_the_check_reads_it(self):
        # A browser never runs a script in a template, so the beacon does not load there. The check
        # reads the element as it reads any other, so it passes; a page relying on it is not caught.
        text = fixture.files()["index.html"].replace(fixture.CSP, ALLOWED).replace("</body>", f"<template>{TAG}</template></body>")
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [])

    def test_the_pinned_tag_in_a_noscript_passes_as_the_check_reads_it(self):
        # With scripting on, a browser keeps noscript content as text, so the beacon does not load there.
        # The check reads the element as it reads any other, so it passes.
        text = fixture.files()["index.html"].replace(fixture.CSP, ALLOWED).replace("</body>", f"<noscript>{TAG}</noscript></body>")
        self.assertEqual(fixture.report(self, check_csp, {"index.html": text}), [])


class AnalyticsSpelling(unittest.TestCase):
    """The pinned beacon written in a way a browser reads as another address, path, integrity or crossorigin."""

    def test_a_src_ending_with_a_space_has_another_path(self):
        tag = TAG.replace(f'src="{ANALYTICS}"', f'src="{ANALYTICS} "')
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another path"])

    def test_a_src_starting_with_a_space_has_another_address(self):
        tag = TAG.replace(f'src="{ANALYTICS}"', f'src=" {ANALYTICS}"')
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another address"])

    def test_a_src_holding_a_tab_has_another_address(self):
        tag = TAG.replace(ANALYTICS, ANALYTICS.replace("/beacon", "/\tbeacon"))
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another address"])

    def test_an_upper_case_scheme_has_another_address(self):
        tag = TAG.replace(ANALYTICS, ANALYTICS.replace("https://", "HTTPS://"))
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another address"])

    def test_a_host_ending_with_a_dot_is_not_served_by_this_site(self):
        source = ANALYTICS.replace(ORIGIN, f"{ORIGIN}.")
        self.assertEqual(with_analytics(self, TAG.replace(ANALYTICS, source)), [f"index.html: {source} is not served by this site"])

    def test_a_protocol_relative_src_is_not_served_by_this_site(self):
        source = ANALYTICS.replace("https:", "")
        self.assertEqual(with_analytics(self, TAG.replace(ANALYTICS, source)), [f"index.html: {source} is not served by this site"])

    def test_a_query_string_or_a_fragment_has_another_address(self):
        for suffix in ("?x=1", "#x"):
            with self.subTest(suffix=suffix):
                tag = TAG.replace(ANALYTICS, ANALYTICS + suffix)
                self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another address"])

    def test_a_doubled_slash_dot_segment_or_encoded_slash_in_the_path_has_another_path(self):
        for path in (ANALYTICS.replace("/vce", "//vce"), ANALYTICS.replace("/vce", "/./vce"), ANALYTICS.replace("/vce", "%2Fvce")):
            with self.subTest(path=path):
                self.assertEqual(with_analytics(self, TAG.replace(ANALYTICS, path)), ["index.html: the analytics script has another path"])

    def test_a_path_without_its_version_segment_has_another_path(self):
        tag = TAG.replace(ANALYTICS, f"{ORIGIN}/beacon.min.js")
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another path"])

    def test_an_upper_case_path_has_another_path(self):
        tag = TAG.replace(ANALYTICS, ORIGIN + ANALYTICS[len(ORIGIN) :].upper())
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another path"])

    def test_a_second_hash_before_the_pinned_one_is_refused(self):
        tag = TAG.replace(f'integrity="{INTEGRITY}"', f'integrity="{OTHER_INTEGRITY} {INTEGRITY}"')
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another integrity"])

    def test_an_integrity_naming_sha384_upper_case_sha512_or_empty_is_refused(self):
        for value in (INTEGRITY.replace("sha512-", "sha384-"), "SHA512-" + INTEGRITY[len("sha512-") :], ""):
            with self.subTest(value=value):
                tag = TAG.replace(f'integrity="{INTEGRITY}"', f'integrity="{value}"')
                self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script has another integrity"])

    def test_a_crossorigin_that_is_use_credentials_or_empty_is_refused(self):
        for value in ("use-credentials", ""):
            with self.subTest(value=value):
                tag = TAG.replace('crossorigin="anonymous"', f'crossorigin="{value}"')
                self.assertEqual(with_analytics(self, tag), ['index.html: the analytics script has no crossorigin="anonymous"'])

    def test_a_beacon_that_repeats_src_is_refused_with_the_foreign_src(self):
        tag = f'<script src="https://evil.example/a.js" src="{ANALYTICS}" integrity="{INTEGRITY}" crossorigin="anonymous"></script>'
        self.assertEqual(
            with_analytics(self, tag),
            ["index.html: script repeats the attribute src", "index.html: https://evil.example/a.js is not served by this site"],
        )


class DirectiveAddresses(unittest.TestCase):
    """The analytics addresses in a directive that must not hold them, whichever it is."""

    def test_the_report_address_in_img_src_is_refused(self):
        policy = ALLOWED.replace("img-src 'self' data:", f"img-src 'self' data: {ENDPOINT}")
        self.assertEqual(with_analytics(self, policy=policy), [f"index.html: img-src allows {ENDPOINT}"])

    def test_the_script_address_in_script_src_attr_or_style_src_is_refused(self):
        policies = {
            "script-src-attr": ALLOWED.replace("style-src 'self';", f"script-src-attr {ANALYTICS}; style-src 'self';"),
            "style-src": ALLOWED.replace("style-src 'self';", f"style-src 'self' {ANALYTICS};"),
        }
        for name, policy in policies.items():
            with self.subTest(directive=name):
                self.assertEqual(with_analytics(self, policy=policy), [f"index.html: {name} allows {ANALYTICS}"])

    def test_the_script_host_without_its_path_in_connect_src_is_refused(self):
        policy = ALLOWED.replace(f"connect-src 'self' {ENDPOINT}", f"connect-src 'self' {ORIGIN}")
        self.assertEqual(
            with_analytics(self, policy=policy),
            [f"index.html: connect-src allows {ORIGIN}", "index.html: policy does not allow the analytics report address"],
        )

    def test_the_script_address_in_default_src_is_refused(self):
        policy = ALLOWED.replace("default-src 'self';", f"default-src 'self' {ANALYTICS};")
        self.assertEqual(
            with_analytics(self, policy=policy),
            ["index.html: default-src is not 'self'", f"index.html: default-src allows {ANALYTICS}"],
        )


class AnalyticsCopy(unittest.TestCase):
    """The copy of the analytics values in check_csp.py must be the one the site uses."""

    def test_the_analytics_values_are_the_ones_the_site_uses(self):
        source = (Path(__file__).resolve().parents[3] / "src" / "lib" / "analytics" / "index.ts").read_text(encoding="utf-8")
        for name, value in (
            ("beaconUrl", check_csp.ANALYTICS_SCRIPT),
            ("beaconIntegrity", check_csp.ANALYTICS_INTEGRITY),
            ("beaconToken", check_csp.ANALYTICS_TOKEN),
        ):
            with self.subTest(name=name):
                found = re.search(rf'export const {name} =\s*"([^"]+)"', source)
                self.assertIsNotNone(found)
                self.assertEqual(found.group(1), value)


class AnalyticsForms(unittest.TestCase):
    """The pinned beacon written as an SVG script, with an extra key, and with its script-src-elem alone."""

    def test_the_pinned_beacon_in_an_svg_href_passes(self):
        tag = f'<svg><script href="{ANALYTICS}" integrity="{INTEGRITY}" crossorigin="anonymous" data-cf-beacon="{{&quot;token&quot;:&quot;{TOKEN}&quot;}}"></script></svg>'
        self.assertEqual(with_analytics(self, tag), [])

    def test_an_extra_key_in_the_token_is_refused(self):
        tag = TAG.replace(f"&quot;token&quot;:&quot;{TOKEN}&quot;", f"&quot;token&quot;:&quot;{TOKEN}&quot;,&quot;x&quot;:&quot;1&quot;")
        self.assertEqual(with_analytics(self, tag), ["index.html: the analytics script carries another token"])

    def test_the_analytics_address_in_script_src_elem_alone_passes(self):
        policy = (
            f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; "
            f"script-src-elem 'self' {ANALYTICS} 'sha256-{fixture.DIGEST}'; connect-src 'self' {ENDPOINT}; "
            "img-src 'self' data:; style-src 'self';"
        )
        self.assertEqual(with_analytics(self, policy=policy), [])


if __name__ == "__main__":
    unittest.main()
