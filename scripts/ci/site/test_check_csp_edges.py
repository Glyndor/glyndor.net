import unittest
from pathlib import Path

import check_csp
import fixture
import pages
import references
from test_check_csp import replaced, with_body

FOREIGN = "https://example.org/x"
HOST_FORM_ERROR = "index.html: a form cannot submit: the host sends form-action 'none'"
FOREIGN_ERROR = f"index.html: {FOREIGN} is not served by this site"


def in_head(test, markup):
    """The site with one element at the end of head."""
    text = fixture.files()["index.html"].replace("</head>", f"{markup}</head>")
    return fixture.report(test, check_csp, {"index.html": text})


class ResourceElements(unittest.TestCase):
    """Every element that fetches a resource names this site, whichever element it is."""

    def check_each(self, test_case, markups, expected):
        for markup in markups:
            with self.subTest(markup=markup):
                self.assertEqual(with_body(test_case, markup), expected)

    def test_a_foreign_image_is_refused(self):
        self.check_each(
            self,
            [f'<img src="{FOREIGN}">', f'<input type="image" src="{FOREIGN}">'],
            [FOREIGN_ERROR],
        )

    def test_a_foreign_media_is_refused(self):
        self.check_each(
            self,
            [
                f'<video><source src="{FOREIGN}"></video>',
                f'<video src="{FOREIGN}"></video>',
                f'<audio src="{FOREIGN}"></audio>',
                f'<video><track src="{FOREIGN}"></video>',
            ],
            [FOREIGN_ERROR],
        )

    def test_a_foreign_frame_is_refused(self):
        self.check_each(self, [f'<iframe src="{FOREIGN}"></iframe>', f'<frame src="{FOREIGN}">'], [FOREIGN_ERROR])

    def test_a_foreign_object_or_embed_is_refused(self):
        self.check_each(
            self,
            [f'<object data="{FOREIGN}"></object>', f'<embed src="{FOREIGN}">'],
            [FOREIGN_ERROR],
        )

    def test_a_foreign_svg_image_or_use_is_refused(self):
        self.check_each(
            self,
            [
                f'<svg><image href="{FOREIGN}"></image></svg>',
                f'<svg><image xlink:href="{FOREIGN}"></image></svg>',
                f'<svg><use href="{FOREIGN}"></use></svg>',
            ],
            [FOREIGN_ERROR],
        )

    def test_a_foreign_srcset_candidate_is_refused(self):
        self.check_each(self, [f'<img src="/a.png" srcset="/a.png 1x, {FOREIGN} 2x">'], [FOREIGN_ERROR])

    def test_a_foreign_poster_is_refused(self):
        self.check_each(self, [f'<video poster="{FOREIGN}"></video>'], [FOREIGN_ERROR])

    def test_a_foreign_link_relation_is_refused_in_head(self):
        for relation in ("preload", "modulepreload", "manifest", "prefetch", "preconnect", "dns-prefetch", "icon", "apple-touch-icon", "apple-touch-icon-precomposed", "mask-icon", "fluid-icon"):
            with self.subTest(relation=relation):
                self.assertEqual(in_head(self, f'<link rel="{relation}" href="{FOREIGN}">'), [FOREIGN_ERROR])

    def test_the_site_own_absolute_address_is_refused_nowhere(self):
        self.assertEqual(in_head(self, '<link rel="preload" as="script" href="https://glyndor.net/_astro/a.js">'), [])

    def test_a_data_url_is_allowed_where_the_policy_allows_data(self):
        self.check_each(self, ['<img src="data:image/png;base64,AAAA">', '<img srcset="data:image/png;base64,AAAA 1x, /b.png 2x">'], [])

    def test_a_data_font_preload_is_allowed_where_font_src_allows_data(self):
        self.assertEqual(in_head(self, '<link rel="preload" as="font" href="data:font/woff2;base64,AAAA">'), [])

    def test_a_font_preload_of_this_site_is_accepted(self):
        self.assertEqual(in_head(self, '<link rel="preload" as="font" href="/f.woff2">'), [])

    def test_a_form_that_posts_to_another_host_is_refused(self):
        self.check_each(self, [f'<form action="{FOREIGN}"></form>'], [FOREIGN_ERROR])

    def test_a_form_that_posts_to_this_site_is_refused_because_the_host_forbids_forms(self):
        self.assertEqual(with_body(self, '<form action="/collect"></form>'), [HOST_FORM_ERROR])

    def test_a_form_without_an_action_is_refused_because_it_posts_to_the_page(self):
        self.assertEqual(with_body(self, "<form></form>"), [HOST_FORM_ERROR])

    def test_an_object_of_this_site_is_refused_where_object_src_is_none(self):
        self.assertEqual(with_body(self, '<object data="/x.pdf"></object>'), ["index.html: /x.pdf is not allowed by object-src"])

    def test_an_embed_of_this_site_is_refused_where_object_src_is_none(self):
        self.assertEqual(with_body(self, '<embed src="/x.pdf">'), ["index.html: /x.pdf is not allowed by object-src"])

    def test_a_preload_as_object_is_refused_where_object_src_is_none(self):
        self.assertEqual(in_head(self, '<link rel="preload" as="object" href="/x.pdf">'), ["index.html: /x.pdf is not allowed by object-src"])

    def test_a_preload_whose_imagesrcset_names_another_host_is_refused(self):
        self.check_each(self, [f'<link rel="preload" as="image" imagesrcset="{FOREIGN} 1x">'], [FOREIGN_ERROR])

    def test_a_preload_whose_imagesrcset_names_this_site_is_accepted(self):
        self.check_each(self, ['<link rel="preload" as="image" imagesrcset="/x.png 1x">'], [])

    def test_an_image_input_whose_srcset_names_another_host_is_refused(self):
        self.check_each(self, [f'<input type="image" src="/i.png" srcset="{FOREIGN} 2x">'], [FOREIGN_ERROR])

    def test_an_image_input_whose_srcset_names_this_site_is_accepted(self):
        self.check_each(self, ['<input type="image" src="/i.png" srcset="/x.png 2x">'], [])

    def test_an_apple_touch_startup_image_of_another_host_is_refused(self):
        self.assertEqual(in_head(self, f'<link rel="apple-touch-startup-image" href="{FOREIGN}">'), [FOREIGN_ERROR])

    def test_an_apple_touch_startup_image_of_this_site_is_accepted(self):
        self.assertEqual(in_head(self, '<link rel="apple-touch-startup-image" href="/splash.png">'), [])

    def test_a_data_url_is_refused_where_the_policy_gives_no_data(self):
        errors = with_body(self, '<iframe src="data:text/html,x"></iframe>')
        self.assertEqual(errors, ["index.html: data:text/html,x is not served by this site"])


class MetaRefresh(unittest.TestCase):
    """A meta refresh is refused when it goes to another address; one within the site, or none, is accepted."""

    def test_a_meta_refresh_to_another_address_is_refused(self):
        errors = in_head(self, '<meta http-equiv="refresh" content="0;url=https://example.org/">')
        self.assertEqual(errors, ["index.html: meta refresh to https://example.org/ is not served by this site"])

    def test_a_meta_refresh_within_the_site_or_without_address_is_accepted(self):
        for content in ("0;url=/es", "0; URL='/es'", "5"):
            with self.subTest(content=content):
                self.assertEqual(in_head(self, f'<meta http-equiv="refresh" content="{content}">'), [])


class PolicyKeywords(unittest.TestCase):
    """A quoted source is accepted only when it is 'self', 'none', 'report-sample' or a hash."""

    def test_strict_dynamic_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'strict-dynamic' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'strict-dynamic'"])

    def test_wasm_unsafe_eval_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'wasm-unsafe-eval' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'wasm-unsafe-eval'"])

    def test_a_nonce_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'nonce-abc' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'nonce-abc'"])

    def test_an_unknown_quoted_word_is_refused_in_any_directive(self):
        policy = f"default-src 'self'; img-src 'self' data: 'foo'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'foo'"])

    def test_trusted_types_directives_name_no_sources(self):
        for directive in ("require-trusted-types-for 'script'", "trusted-types 'default'"):
            with self.subTest(directive=directive):
                policy = f"default-src 'self'; {directive}; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
                self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_a_trusted_types_name_in_a_source_list_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'default' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'default'"])

    def test_report_sample_is_accepted(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self' 'report-sample';"
        self.assertEqual(replaced(self, fixture.CSP, policy), [])


def with_policy_and_body(test, policy, body):
    """The site under another policy, with a body element added at its end."""
    text = fixture.files()["index.html"].replace(fixture.CSP, policy).replace("</body>", f"{body}</body>")
    return fixture.report(test, check_csp, {"index.html": text})


class ResourceForms(unittest.TestCase):
    """Resource elements and attributes beyond the common forms of ResourceElements."""

    def test_a_foreign_srcset_candidate_of_a_source_in_a_picture_is_refused(self):
        errors = with_body(self, '<picture><source srcset="https://example.org/x 2x"></picture>')
        self.assertEqual(errors, [FOREIGN_ERROR])

    def test_a_data_url_keeps_its_comma_and_the_candidate_after_it_is_read(self):
        markup = '<img src="data:image/png;base64,AAAA" srcset="data:image/png;base64,AAAA 1x, https://example.org/x 2x">'
        self.assertEqual(with_body(self, markup), [FOREIGN_ERROR])

    def test_a_data_video_is_allowed_where_media_src_allows_data(self):
        policy = f"default-src 'self'; media-src 'self' data:; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(with_policy_and_body(self, policy, '<video src="data:video/mp4,x"></video>'), [])

    def test_a_data_object_is_refused_where_object_src_is_none(self):
        self.assertEqual(with_body(self, '<object data="data:text/html,x"></object>'), ["index.html: data:text/html,x is not served by this site"])

    def test_a_data_manifest_is_refused(self):
        errors = in_head(self, '<link rel="manifest" href="data:application/manifest+json,{}">')
        self.assertEqual(errors, ["index.html: data:application/manifest+json,{} is not served by this site"])

    def test_a_data_preload_is_refused(self):
        errors = in_head(self, '<link rel="preload" href="data:text/css,x">')
        self.assertEqual(errors, ["index.html: data:text/css,x is not served by this site"])

    def test_a_data_iframe_is_allowed_where_child_src_allows_data(self):
        policy = f"default-src 'self'; child-src 'self' data:; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        errors = with_policy_and_body(self, policy, '<iframe src="data:text/html,x"></iframe>')
        self.assertEqual(errors, ["index.html: child-src allows data: content"])

    def test_an_upper_case_data_scheme_is_read_as_data(self):
        self.assertEqual(with_body(self, '<img src="DATA:image/png;base64,AAAA">'), [])

    def test_a_foreign_srcset_candidate_and_a_data_candidate_under_img_src_self_are_refused(self):
        policy = fixture.CSP.replace("img-src 'self' data:", "img-src 'self'")
        body = '<img src="/a.png" srcset="https://example.org/x 1x, data:image/png;base64,AAAA 2x">'
        self.assertEqual(
            with_policy_and_body(self, policy, body),
            [FOREIGN_ERROR, "index.html: data:image/png;base64,AAAA is not served by this site"],
        )

    def test_an_upper_case_preload_rel_is_checked(self):
        self.assertEqual(with_body(self, f'<link rel="PRELOAD" href="{FOREIGN}">'), [FOREIGN_ERROR])

    def test_an_svg_script_with_a_source_and_text_needs_no_hash(self):
        self.assertEqual(
            with_body(self, '<svg><script href="/a.js">alert(1)</script></svg>'), fixture.script_file("/a.js")
        )

    def test_an_svg_script_with_a_foreign_source_and_text_is_refused(self):
        self.assertEqual(with_body(self, f'<svg><script href="{FOREIGN}">alert(1)</script></svg>'), [FOREIGN_ERROR])

    def test_an_inline_script_with_an_href_still_needs_its_hash(self):
        self.assertEqual(with_body(self, '<script href="a.js">alert(1)</script>'), ["index.html: inline script without a hash in the policy"])


class MetaRefreshForms(unittest.TestCase):
    """A meta refresh whose name, separator or address is written another way."""

    def test_an_upper_case_http_equiv_is_checked(self):
        errors = in_head(self, '<meta http-equiv="REFRESH" content="0;url=https://example.org/">')
        self.assertEqual(errors, ["index.html: meta refresh to https://example.org/ is not served by this site"])

    def test_a_comma_separates_the_delay_like_a_semicolon(self):
        errors = in_head(self, '<meta http-equiv="refresh" content="0, url=https://example.org/">')
        self.assertEqual(errors, ["index.html: meta refresh to https://example.org/ is not served by this site"])

    def test_a_protocol_relative_or_data_refresh_is_refused(self):
        self.assertEqual(
            in_head(self, '<meta http-equiv="refresh" content="0;url=//example.org/">'),
            ["index.html: meta refresh to //example.org/ is not served by this site"],
        )
        self.assertEqual(
            in_head(self, '<meta http-equiv="refresh" content="0;url=data:text/html,x">'),
            ["index.html: meta refresh to data:text/html,x is not served by this site"],
        )

    def test_a_refresh_to_this_host_over_https_is_accepted(self):
        self.assertEqual(in_head(self, '<meta http-equiv="refresh" content="0;url=https://glyndor.net/es">'), [])


class ReferenceAddresses(unittest.TestCase):
    """Addresses that a browser reads as this site's, or as another, beyond those of Policy."""

    def test_a_scheme_reference_to_another_host_with_the_site_host_inside_it_is_not_this_site(self):
        self.assertFalse(references.served_by_this_site("https://glyndor.net.evil.example/x.js", "/"))

    def test_an_ftp_reference_to_this_host_is_not_this_site(self):
        self.assertFalse(references.served_by_this_site("ftp://glyndor.net/x.js", "/"))

    def test_an_http_reference_to_this_host_is_not_this_site(self):
        self.assertFalse(references.served_by_this_site("http://glyndor.net/x.js", "/"))

    def test_an_https_reference_to_this_host_is_this_site(self):
        self.assertTrue(references.served_by_this_site("https://glyndor.net/x.js", "/"))


class FormTargets(unittest.TestCase):
    """Where a form or a button submits: this site's hosts, and the form-action list only when the policy has one."""

    def test_a_button_or_submit_input_to_another_host_is_refused(self):
        for markup in (f'<button formaction="{FOREIGN}">x</button>', f'<input type="submit" formaction="{FOREIGN}">'):
            with self.subTest(markup=markup):
                self.assertEqual(with_body(self, markup), [FOREIGN_ERROR])

    def test_a_button_or_submit_input_to_this_site_is_refused_because_the_host_forbids_forms(self):
        for markup in ('<button formaction="/collect">x</button>', '<input type="submit" formaction="/collect">'):
            with self.subTest(markup=markup):
                self.assertEqual(with_body(self, markup), [HOST_FORM_ERROR])

    def test_the_header_form_action_is_the_one_public_headers_sends(self):
        # The host's policy is public/_headers, outside this folder; the copy in references.py must match it.
        headers = Path(__file__).resolve().parents[3] / "public" / "_headers"
        line = next(
            line for line in headers.read_text(encoding="utf-8").splitlines() if line.strip().startswith("Content-Security-Policy:")
        )
        directives = {part.split()[0]: part.split()[1:] for part in line.split(":", 1)[1].split(";") if part.strip()}
        self.assertEqual(" ".join(directives["form-action"]), references.HEADER_FORM_ACTION)

    def test_a_data_action_is_refused_whatever_default_src_allows(self):
        policy = fixture.CSP.replace("default-src 'self';", "default-src 'self' data:;")
        errors = with_policy_and_body(self, policy, '<form action="data:text/html,x"></form>')
        self.assertIn("index.html: data:text/html,x is not served by this site", errors)

    def test_a_form_action_none_refuses_a_form_to_this_site(self):
        policy = fixture.CSP.replace("object-src 'none';", "object-src 'none'; form-action 'none';")
        errors = with_policy_and_body(self, policy, '<form action="/collect"></form>')
        self.assertEqual(errors, ["index.html: form-action does not allow /collect"])

    def test_a_form_action_self_still_refuses_a_form_because_the_host_forbids_forms(self):
        policy = fixture.CSP.replace("object-src 'none';", "object-src 'none'; form-action 'self';")
        self.assertEqual(with_policy_and_body(self, policy, '<form action="/collect"></form>'), [HOST_FORM_ERROR])


def with_policy_and_head(test, policy, markup):
    """The site under another policy, with an element at the end of head."""
    text = fixture.files()["index.html"].replace(fixture.CSP, policy).replace("</head>", f"{markup}</head>")
    return fixture.report(test, check_csp, {"index.html": text})


SCRIPT_SRC_NONE = fixture.CSP.replace(f"script-src 'self' 'sha256-{fixture.DIGEST}'", "script-src 'none'")
META_ERROR = "index.html: meta refresh to https://example.org/ is not served by this site"


class ElementDirectives(unittest.TestCase):
    """Each element is held to the directive of its own kind, as a browser holds it; a prefetch is held to default-src."""

    def test_a_prefetch_is_governed_by_default_src_not_by_script_src(self):
        errors = with_policy_and_head(self, SCRIPT_SRC_NONE, '<link rel="prefetch" as="script" href="/a.js">')
        self.assertEqual([error for error in errors if "/a.js" in error], [])

    def test_a_prefetch_is_refused_where_default_src_forbids_it(self):
        policy = f"default-src 'none'; script-src 'self' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        errors = with_policy_and_head(self, policy, '<link rel="prefetch" as="script" href="/a.js">')
        self.assertIn("index.html: /a.js is not allowed by default-src", errors)

    def test_a_preload_as_worker_is_refused_where_script_src_is_none(self):
        policy = "default-src 'self'; script-src 'none'; style-src 'self';"
        errors = with_policy_and_head(self, policy, '<link rel="preload" as="worker" href="/w.js">')
        self.assertIn("index.html: /w.js is not allowed by worker-src", errors)

    def test_a_prerender_of_another_host_is_refused(self):
        self.assertEqual(in_head(self, '<link rel="prerender" href="https://evil.example/x">'), ["index.html: https://evil.example/x is not served by this site"])

    def test_a_script_of_this_site_is_refused_where_script_src_is_none(self):
        errors = with_policy_and_body(self, SCRIPT_SRC_NONE, '<script src="/a.js"></script>')
        self.assertIn("index.html: /a.js is not allowed by script-src-elem", errors)

    def test_a_stylesheet_of_this_site_is_refused_where_style_src_is_none(self):
        policy = fixture.CSP.replace("style-src 'self';", "style-src 'none';")
        errors = with_policy_and_head(self, policy, '<link rel="stylesheet" href="/a.css">')
        self.assertIn("index.html: /a.css is not allowed by style-src-elem", errors)

    def test_a_video_source_is_allowed_where_one_of_its_two_kinds_is_open(self):
        policy = fixture.CSP.replace("img-src 'self' data:", "img-src 'none'; media-src 'self'")
        self.assertEqual(with_policy_and_body(self, policy, '<video><source src="/x.mp4"></video>'), [])

    def test_a_video_of_this_site_is_refused_where_media_src_is_none(self):
        policy = fixture.CSP.replace("object-src 'none';", "object-src 'none'; media-src 'none';")
        self.assertEqual(with_policy_and_body(self, policy, '<video src="/a.mp4"></video>'), ["index.html: /a.mp4 is not allowed by media-src"])

    def test_an_iframe_of_this_site_is_refused_where_frame_src_is_none(self):
        policy = fixture.CSP.replace("object-src 'none';", "object-src 'none'; frame-src 'none';")
        self.assertEqual(with_policy_and_body(self, policy, '<iframe src="/a.html"></iframe>'), ["index.html: /a.html is not allowed by frame-src"])

    def test_an_image_of_this_site_is_refused_where_img_src_is_none(self):
        policy = fixture.CSP.replace("img-src 'self' data:", "img-src 'none'")
        self.assertEqual(with_policy_and_body(self, policy, '<img src="/a.png">'), ["index.html: /a.png is not allowed by img-src"])

    def test_a_preload_as_font_is_refused_where_font_src_is_none_in_any_case(self):
        policy = fixture.CSP.replace("font-src 'self' data:", "font-src 'none'")
        for value in ("font", "FONT"):
            with self.subTest(value=value):
                errors = with_policy_and_head(self, policy, f'<link rel="preload" as="{value}" href="/f.woff2">')
                self.assertEqual(errors, ["index.html: /f.woff2 is not allowed by font-src"])

    def test_a_preload_as_fetch_is_refused_where_connect_src_is_none(self):
        policy = fixture.CSP.replace("object-src 'none';", "object-src 'none'; connect-src 'none';")
        self.assertEqual(with_policy_and_head(self, policy, '<link rel="preload" as="fetch" href="/api">'), ["index.html: /api is not allowed by connect-src"])

    def test_a_preload_as_document_is_governed_by_default_src(self):
        policy = fixture.CSP.replace("object-src 'none';", "object-src 'none'; connect-src 'none';")
        self.assertEqual(with_policy_and_head(self, policy, '<link rel="preload" as="document" href="/d.html">'), [])


class PolicyHashes(unittest.TestCase):
    """A hash source is sha256, sha384 or sha512, in standard or base64url letters, whatever the case of its name."""

    def test_a_base64url_hash_source_is_a_hash_source(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-abc-_def' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_an_upper_case_algorithm_name_is_a_hash_source(self):
        policy = f"default-src 'self'; script-src 'self' 'SHA256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), [])

    def test_a_sha1_hash_source_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'sha1-eA==' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'sha1-eA=='"])


class ReferenceReaders(unittest.TestCase):
    """How a browser reads a srcset, a host, a type or a javascript: link, beyond the common forms."""

    def test_a_srcset_candidate_ends_at_its_comma(self):
        self.assertEqual(
            with_body(self, '<img src="/a.png" srcset="https://example.org/a.png, /b.png 2x">'),
            ["index.html: https://example.org/a.png is not served by this site"],
        )

    def test_a_comma_inside_parentheses_does_not_end_a_srcset_candidate(self):
        self.assertEqual(with_body(self, '<img src="/a.png" srcset="/a.png 1x (x,y), /b.png 2x">'), [])

    def test_a_user_in_the_authority_makes_another_host(self):
        self.assertFalse(references.served_by_this_site("https://user@glyndor.net/x.js", "/"))

    def test_slashes_after_the_scheme_are_skipped_to_the_host(self):
        self.assertTrue(references.served_by_this_site("https:///glyndor.net/x.js", "/"))

    def test_a_tab_inside_the_host_is_removed(self):
        self.assertTrue(references.served_by_this_site("https://glyndor.\tnet/x.js", "/"))

    def test_a_reference_without_a_colon_names_no_host(self):
        self.assertFalse(references.names_site_host("glyndor.net/x.js"))

    def test_a_leading_space_is_trimmed_before_the_slashes(self):
        self.assertFalse(references.served_by_this_site(" //glyndor.net/x.js", "/"))

    def test_an_image_input_type_is_read_in_any_case(self):
        self.assertEqual(
            with_body(self, '<input type="IMAGE" src="https://example.org/x.png">'),
            ["index.html: https://example.org/x.png is not served by this site"],
        )

    def test_a_javascript_url_with_a_leading_space_is_a_javascript_link(self):
        self.assertTrue(references.is_javascript_url(" javascript:x()"))

    def test_a_form_action_list_allows_this_site_by_self_scheme_or_origin(self):
        for values, expected in (
            (["'SELF'"], True),
            (["https:"], True),
            (["https://glyndor.net"], True),
            (["'none'"], False),
            (["https://example.org"], False),
            ([], False),
        ):
            with self.subTest(values=values):
                self.assertIs(references.form_action_allows_site(values), expected)

    def test_a_preload_icon_of_another_host_gives_one_finding(self):
        self.assertEqual(in_head(self, f'<link rel="preload icon" href="{FOREIGN}">'), [FOREIGN_ERROR])


class MetaRefreshShapes(unittest.TestCase):
    """A meta refresh to another address is refused whether its delay, its url word or its quotes are present or not."""

    def test_a_refresh_without_a_delay_to_another_address_is_refused(self):
        self.assertEqual(in_head(self, '<meta http-equiv="refresh" content="url=https://example.org/">'), [META_ERROR])

    def test_a_refresh_without_the_url_word_to_another_address_is_refused(self):
        self.assertEqual(in_head(self, '<meta http-equiv="refresh" content="0 https://example.org/">'), [META_ERROR])

    def test_a_refresh_with_a_quoted_url_to_another_address_is_refused(self):
        self.assertEqual(in_head(self, """<meta http-equiv="refresh" content="0;url='https://example.org/'">"""), [META_ERROR])


class KeywordForms(unittest.TestCase):
    """A hash source whose digest is not base64 is refused as any other quoted word."""

    def test_a_hash_with_characters_outside_base64_is_refused(self):
        policy = f"default-src 'self'; script-src 'self' 'sha256-!!!' 'sha256-{fixture.DIGEST}'; style-src 'self';"
        self.assertEqual(replaced(self, fixture.CSP, policy), ["index.html: policy allows 'sha256-!!!'"])


    def test_a_script_src_that_is_a_file_of_this_site_fails(self):
        page = fixture.page("/", "en", "/", "/es", '<script src="/_astro/evil.js"></script>')
        errors = fixture.report(self, check_csp, {"index.html": page, "_astro/evil.js": "x"})
        self.assertEqual(
            errors,
            fixture.script_file("/_astro/evil.js"),
        )


class PinnedScriptTypes(unittest.TestCase):
    """An inline script of every executable type is held to the pinned list, not only a classic script."""

    def test_an_inline_script_of_an_executable_type_outside_the_list_is_refused(self):
        text = "document.title='x'"
        policy_digest = check_csp.digest(text)
        for script_type in ("module", "importmap", "speculationrules", "text/javascript", "", None, "MODULE"):
            with self.subTest(type=script_type):
                attribute = "" if script_type is None else f' type="{script_type}"'
                page = fixture.files()["index.html"].replace("</body>", f"<script{attribute}>{text}</script></body>", 1)
                page = page.replace("script-src 'self' ", f"script-src 'self' {policy_digest} ", 1)
                dist = fixture.build(self, {"index.html": page})
                errors = check_csp.check(dist, pages.load(dist), fixture.SCRIPTS)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("is not one of the scripts of the site", errors[0])


if __name__ == "__main__":
    unittest.main()
