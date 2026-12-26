import contextlib
import io
import os
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import fixture
import pages
import run


def guarded_site(test):
    """A built site in its own folder, with secret.txt written beside it, outside the site."""
    outer = tempfile.TemporaryDirectory()
    test.addCleanup(outer.cleanup)
    dist = Path(outer.name, "site")
    shutil.copytree(fixture.build(test), dist)
    Path(outer.name, "secret.txt").write_text("secret", encoding="utf-8")
    return dist


class Urls(unittest.TestCase):
    def test_built_names_become_served_paths(self):
        self.assertEqual(pages.url_of("index.html"), "/")
        self.assertEqual(pages.url_of("es.html"), "/es")
        self.assertEqual(pages.url_of("es/index.html"), "/es")
        self.assertEqual(pages.url_of("blog/2.html"), "/blog/2")

    def test_only_paths_served_without_redirect_resolve(self):
        dist = fixture.build(self)
        self.assertEqual(pages.resolve(dist, "/"), dist / "index.html")
        self.assertEqual(pages.resolve(dist, "/es"), dist / "es.html")
        self.assertEqual(pages.resolve(dist, "/_astro/a.B2Fu0zNf.css"), dist / "_astro" / "a.B2Fu0zNf.css")
        self.assertIsNone(pages.resolve(dist, "/es.html"))
        self.assertIsNone(pages.resolve(dist, "/es/"))
        self.assertIsNone(pages.resolve(dist, "/missing"))

    def test_a_path_leaving_the_built_folder_is_not_served(self):
        dist = guarded_site(self)
        self.assertIsNone(pages.resolve(dist, "/../secret.txt"))
        self.assertIsNone(pages.resolve(dist, "/_astro/../../secret.txt"))

    def test_percent_escapes_are_decoded_before_the_folder_check(self):
        dist = guarded_site(self)
        self.assertIsNone(pages.resolve(dist, "/%2e%2e/secret.txt"))
        self.assertIsNone(pages.resolve(dist, "/_astro/%2e%2e/%2e%2e/secret.txt"))

    def test_a_nul_byte_is_not_served(self):
        self.assertIsNone(pages.resolve(guarded_site(self), "/a%00b"))

    def test_a_backslash_is_not_served(self):
        dist = guarded_site(self)
        (dist / "a\\b").write_text("x", encoding="utf-8")
        self.assertIsNone(pages.resolve(dist, "/a\\b"))

    @unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
    def test_a_link_pointing_outside_the_built_folder_is_not_served(self):
        dist = guarded_site(self)
        os.symlink(dist.parent / "secret.txt", dist / "leak.txt")
        self.assertIsNone(pages.resolve(dist, "/leak.txt"))

    @unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
    def test_a_link_pointing_inside_the_built_folder_is_served(self):
        dist = guarded_site(self)
        os.symlink(dist / "_astro" / "a.B2Fu0zNf.css", dist / "inside.txt")
        self.assertEqual(pages.resolve(dist, "/inside.txt"), dist / "inside.txt")

    def test_a_page_that_is_not_utf8_is_left_out_and_named(self):
        dist = fixture.build(self)
        (dist / "bad.html").write_bytes(b"<html>\xff</html>")
        result = pages.load(dist)
        self.assertNotIn("bad.html", {page.name for page in result})
        self.assertIn("es.html", {page.name for page in result})
        self.assertEqual(result.unreadable, ["bad.html: not valid UTF-8"])

    def test_a_page_with_a_byte_order_mark_is_refused(self):
        dist = fixture.build(self)
        page = Path(dist, "es.html")
        page.write_bytes("\ufeff".encode("utf-8") + page.read_bytes())
        result = pages.load(dist)
        self.assertNotIn("es.html", {p.name for p in result})
        self.assertEqual(result.unreadable, ["es.html: starts with a byte order mark, which is not allowed"])

    def test_a_page_that_is_not_utf8_is_one_finding_and_the_run_goes_on(self):
        dist = fixture.build(self, {"index.html": fixture.page("/", "en", "/", "/es", "<h3>x</h3>")})
        (dist / "bad.html").write_bytes(b"<html>\xff</html>")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = run.main([str(dist)])
        lines = output.getvalue().splitlines()
        self.assertEqual(status, 1)
        self.assertIn("bad.html: not valid UTF-8", lines)
        self.assertIn("index.html: heading level h3 follows h1", lines)
        self.assertFalse([line for line in lines if "could not run" in line])

    def test_a_path_that_stays_inside_resolves_like_its_normal_form(self):
        dist = guarded_site(self)
        self.assertEqual(
            pages.resolve(dist, "/_astro/../index.html"),
            pages.resolve(dist, "/index.html"),
        )
        self.assertEqual(pages.resolve(dist, "/_astro/../_astro/a.B2Fu0zNf.css"), dist / "_astro" / "a.B2Fu0zNf.css")
        self.assertEqual(pages.resolve(dist, "/"), dist / "index.html")
        self.assertEqual(pages.resolve(dist, "/es"), dist / "es.html")

    def test_references_leaving_the_site_are_ignored(self):
        self.assertIsNone(pages.internal_path("https://github.com/Glyndor", "/"))
        self.assertIsNone(pages.internal_path("#main", "/"))
        self.assertIsNone(pages.internal_path("data:image/png;base64,AA", "/"))
        self.assertIsNone(pages.internal_path("https://glyndor.net.example.org/x", "/"))
        self.assertEqual(pages.internal_path("https://glyndor.net", "/"), "/")
        self.assertEqual(pages.internal_path("2", "/blog/3"), "/blog/2")

    def test_this_site_over_the_other_scheme_is_internal(self):
        self.assertEqual(pages.internal_path("http://glyndor.net/es", "/"), "/es")

    def test_a_host_that_only_contains_this_site_is_external(self):
        self.assertIsNone(pages.internal_path("https://glyndor.net.evil.example/x", "/"))
        self.assertIsNone(pages.internal_path("https://notglyndor.net/x", "/"))
        self.assertIsNone(pages.internal_path("http://glyndor.net.evil.example/x", "/"))

    def test_a_protocol_relative_reference_to_this_site_is_internal(self):
        self.assertEqual(pages.internal_path("//glyndor.net/gone", "/"), "/gone")

    def test_this_site_with_its_default_port_or_in_capitals_is_internal(self):
        self.assertEqual(pages.internal_path("https://glyndor.net:443/", "/"), "/")
        self.assertEqual(pages.internal_path("HTTPS://GLYNDOR.NET/gone", "/"), "/gone")

    def test_this_site_on_another_port_is_external(self):
        self.assertIsNone(pages.internal_path("https://glyndor.net:8443/x", "/"))

    def test_another_host_written_protocol_relative_is_external(self):
        self.assertIsNone(pages.internal_path("//example.org/x", "/"))

    def test_an_unparseable_reference_is_not_this_site(self):
        self.assertIsNone(pages.internal_path("https://[en.wikipedia.org/wiki/X", "/"))
        self.assertFalse(pages.own_host("https://[en.wikipedia.org/wiki/X"))

    def test_a_malformed_alternate_reference_does_not_stop_the_run(self):
        # The English alternate is read by the search-engine check, which calls internal_path.
        text = fixture.files()["index.html"].replace(
            'hreflang="en" href="https://glyndor.net/"', 'hreflang="en" href="https://[en.wikipedia.org/wiki/X"'
        )
        self.assertIn("https://[en.wikipedia.org/wiki/X", text)
        dist = fixture.build(self, {"index.html": text})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            run.main([str(dist)])
        lines = output.getvalue().splitlines()
        self.assertFalse([line for line in lines if "could not run" in line], lines)
        self.assertTrue(lines[-1].startswith("site checks: "), lines)

    def test_load_reads_tags_and_blocks(self):
        loaded = {p.name: p for p in pages.load(fixture.build(self))}
        self.assertEqual(loaded["es.html"].url, "/es")
        self.assertEqual(loaded["es.html"].find("html")[0]["lang"], "es")
        self.assertEqual(loaded["es.html"].blocks[0][2], fixture.SCRIPT)


def make_unreadable(test, path):
    """Remove read permission from path, or skip the test where that does not stop reading."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        test.skipTest("root reads files whatever their mode")
    os.chmod(path, 0)
    test.addCleanup(os.chmod, path, 0o644)
    if os.access(path, os.R_OK):
        test.skipTest("this filesystem does not enforce file modes")


@unittest.skipUnless(hasattr(os, "symlink"), "this platform cannot make links")
class Loading(unittest.TestCase):
    def test_a_dangling_link_is_named_and_the_others_are_read(self):
        dist = fixture.build(self)
        os.symlink(dist / "gone.html", dist / "broken.html")
        result = pages.load(dist)
        self.assertEqual(result.unreadable, ["broken.html: could not be read"])
        self.assertIn("es.html", {page.name for page in result})

    def test_a_page_without_read_permission_is_named_and_the_others_are_read(self):
        dist = fixture.build(self)
        locked = Path(dist, "locked.html")
        locked.write_text(fixture.page("/locked", "en", "/", "/es"), encoding="utf-8")
        make_unreadable(self, locked)
        result = pages.load(dist)
        self.assertEqual(result.unreadable, ["locked.html: could not be read"])
        self.assertIn("es.html", {page.name for page in result})

    def test_a_link_to_a_page_outside_the_folder_is_not_read(self):
        dist = fixture.build(self)
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name, "outside.html")
        target.write_text("<html><h3>x</h3></html>", encoding="utf-8")
        os.symlink(target, dist / "leak.html")
        result = pages.load(dist)
        self.assertEqual(result.unreadable, ["leak.html: a link that leaves the built folder"])
        self.assertNotIn("leak.html", {page.name for page in result})

    def test_a_link_to_a_page_inside_the_folder_is_read(self):
        dist = fixture.build(self)
        os.symlink(dist / "es.html", dist / "alias.html")
        result = pages.load(dist)
        self.assertEqual(result.unreadable, [])
        self.assertIn("alias.html", {page.name for page in result})

    def test_a_second_load_does_not_carry_the_first_names(self):
        first = fixture.build(self)
        Path(first, "bad.html").write_bytes(b"\xff")
        second = fixture.build(self)
        first_result = pages.load(first)
        second_result = pages.load(second)
        self.assertEqual(second_result.unreadable, [])
        self.assertEqual(first_result.unreadable, ["bad.html: not valid UTF-8"])


class Tags(unittest.TestCase):
    def read(self, text):
        return pages.Page("page.html", text)

    def test_a_repeated_attribute_keeps_its_first_value(self):
        page = self.read(
            '<meta http-equiv="refresh" http-equiv="content-security-policy" content="a" content="b">'
            '<a href="/a" href="/b"></a><link rel="stylesheet" rel="icon" href="/c.css">'
            '<script src="/a.js" src="/b.js"></script>'
        )
        self.assertEqual(page.find("meta")[0], {"http-equiv": "refresh", "content": "a"})
        self.assertEqual(page.find("a")[0], {"href": "/a"})
        self.assertEqual(page.find("link")[0], {"rel": "stylesheet", "href": "/c.css"})
        self.assertEqual(page.find("script")[0], {"src": "/a.js"})

    def test_a_self_closing_template_or_noscript_stays_open_but_a_void_element_does_not(self):
        # Tags in order: head, template, meta, noscript, link, meta. The template element is in head;
        # everything after it, inside the template that stays open, is not.
        page = self.read('<head><template/><meta name="a"/><noscript/><link rel="x"/><meta name="b"></head>')
        self.assertEqual(page.in_head, [False, True, False, False, False, False])
        # Void elements in head stay in head.
        self.assertEqual(self.read('<head><meta name="a"/><link rel="x"/></head>').in_head, [False, True, True])

    def test_a_repeated_attribute_is_listed_with_its_element(self):
        page = self.read('<meta http-equiv="refresh" http-equiv="content-security-policy"><a href="/a" href="/b">')
        self.assertEqual(page.repeated_attributes, [("meta", "http-equiv"), ("a", "href")])

    def meta_flags(self, text):
        page = self.read(text)
        return [flag for (tag, _), flag in zip(page.tags, page.in_head) if tag == "meta"]

    def test_a_block_element_in_head_ends_head(self):
        for element in ("div", "p", "svg", "img", "x-y"):
            with self.subTest(element=element):
                self.assertEqual(self.meta_flags(f'<head><{element}><meta name="m">'), [False])

    def test_text_in_head_ends_head(self):
        self.assertEqual(self.meta_flags('<head>x<meta name="m">'), [False])
        # A non-breaking space is text to a browser, not whitespace.
        self.assertEqual(self.meta_flags('<head>&nbsp;<meta name="m">'), [False])

    def test_whitespace_comments_and_head_elements_do_not_end_head(self):
        text = '<head> \n<!-- c --><link rel="x"><base href="/"><script>var a=1;</script><style>p{}</style><meta name="m">'
        self.assertEqual(self.meta_flags(text), [True])

    def test_a_meta_before_any_head_tag_is_in_the_implicit_head(self):
        self.assertEqual(self.meta_flags('<!doctype html><meta name="m"><title>t</title>'), [True])

    def test_a_head_tag_after_the_head_is_over_does_not_reopen_it(self):
        self.assertEqual(self.meta_flags('<head></head><head><meta name="m">'), [False])
        self.assertEqual(self.meta_flags('<body><head><meta name="m">'), [False])

    def test_a_start_tag_inside_title_is_text_and_does_not_end_head(self):
        # Checked directly, because the Python this runs on does not report tags inside a title.
        page = pages._Tags()
        page.feed("<head><title>")
        page.handle_starttag("meta", [("http-equiv", "content-security-policy")])
        self.assertIs(page.in_head[-1], False)
        self.assertTrue(page._head == "open")

    def test_the_python_reader_reports_no_tag_inside_title(self):
        # Pinned on Python 3.14: the title is raw text, so its <meta> is not a tag; the one after it is in head.
        page = self.read('<head><title><meta name="m"><p></p></title><meta name="n">')
        self.assertEqual([tag for tag, _ in page.tags], ["head", "title", "meta"])
        self.assertEqual(self.meta_flags('<head><title><meta name="m"><p></p></title><meta name="n">'), [True])

    def test_a_meta_inside_script_or_style_text_is_not_a_tag(self):
        self.assertEqual(self.read('<head><script>x<meta name="m">x</script><style><meta name="n"></style>').find("meta"), [])

    def test_end_head_inside_a_template_ends_head(self):
        # A browser ignores this </head>; the reader ends head instead, which can only raise a false alarm.
        self.assertEqual(self.meta_flags('<head><template></head></template><meta name="m">'), [False])

    def test_a_self_closing_title_opens_it(self):
        self.assertNotIn(True, self.meta_flags('<head><title/><meta name="m"></title>'))

    def test_a_script_that_may_hide_its_end_ends_head(self):
        text = '<head><script>{"x":"<!--<script>"}</script><meta name="m"></head>'
        self.assertEqual(self.meta_flags(text), [False])

    def test_a_policy_before_such_a_script_is_still_read(self):
        text = '<head><meta name="m"><script>{"x":"<!--<script>"}</script></head>'
        self.assertEqual(self.meta_flags(text), [True])

    def test_a_comment_start_alone_in_a_script_does_not_end_head(self):
        self.assertEqual(self.meta_flags('<head><script>{"x":"<!--"}</script><meta name="m">'), [True])

    def test_a_script_start_alone_in_a_script_does_not_end_head(self):
        self.assertEqual(self.meta_flags('<head><script>{"x":"<script>"}</script><meta name="m">'), [True])

    def test_a_script_start_before_a_comment_start_does_not_end_head(self):
        self.assertEqual(self.meta_flags('<head><script>{"x":"<script>"}<!--</script><meta name="m">'), [True])

    def test_the_comment_and_script_starts_in_any_case_end_head(self):
        self.assertEqual(self.meta_flags('<head><script>{"x":"<!--<SCRIPT>"}</script><meta name="m">'), [False])

    def test_text_between_the_comment_and_script_starts_ends_head(self):
        self.assertEqual(self.meta_flags('<head><script>x <!-- y <script>z</script><meta name="m">'), [False])

    def test_the_two_starts_in_different_data_chunks_end_head(self):
        # Each chunk is passed on as a separate data call, as the parser does for long scripts.
        page = pages._Tags()
        page.handle_starttag("head", [])
        page.handle_starttag("script", [])
        for chunk in ('{"x":"<!', "--<scr", "ipt>", '"}'):
            page.handle_data(chunk)
        page.handle_endtag("script")
        page.handle_starttag("meta", [("name", "m")])
        self.assertIs(page.in_head[-1], False)

    def test_a_comment_start_split_across_chunks_still_counts(self):
        page = pages._Tags()
        page.handle_starttag("head", [])
        page.handle_starttag("script", [])
        for chunk in ("<", "!-", "-<scr", "ipt"):
            page.handle_data(chunk)
        self.assertEqual(page._head, "over")

    def test_a_script_fed_one_character_at_a_time_ends_head(self):
        page = pages._Tags()
        for character in '<head><script>{"x":"<!--<script>"}</script><meta name="m">':
            page.feed(character)
        page.close()
        self.assertEqual([flag for (tag, _), flag in zip(page.tags, page.in_head) if tag == "meta"], [False])

    def test_a_self_closing_script_or_style_in_head_ends_head(self):
        self.assertEqual(self.meta_flags('<head><script/><meta name="m">'), [False])
        self.assertEqual(self.meta_flags('<head><style/><meta name="m">'), [False])

    def test_a_marked_section_in_head_ends_head(self):
        self.assertEqual(self.meta_flags('<head><![CDATA[>]]><meta name="m">'), [False])

    def test_a_processing_instruction_in_head_ends_head(self):
        self.assertEqual(self.meta_flags('<head><?x ?><meta name="m">'), [False])

    def test_a_long_script_fed_in_small_chunks_keeps_its_text(self):
        # 300 KB in 10-character pieces: the text must come back whole, and quickly.
        body = ('console.log("<p>" + 1);' + "x" * 80) * 3000
        page = pages._Tags()
        text = "<script>" + body + "</script>"
        for start in range(0, len(text), 10):
            page.feed(text[start : start + 10])
        page.close()
        self.assertEqual(page.blocks, [("script", {}, body)])

    def test_an_end_tag_that_starts_the_body_ends_head(self):
        # A browser treats these end tags as the start of the body, in head and before head alike.
        for tag in ("body", "html", "br"):
            with self.subTest(tag=tag):
                self.assertEqual(self.meta_flags(f'<head></{tag}><meta name="m">'), [False])
                self.assertEqual(self.meta_flags(f'<!doctype html></{tag}><meta name="m">'), [False])

    def test_an_ordinary_stray_end_tag_leaves_head_open(self):
        # A browser ignores these in head: a parse error, and the head stays open.
        for tag in ("div", "p", "span", "meta", "link"):
            with self.subTest(tag=tag):
                self.assertEqual(self.meta_flags(f'<head></{tag}><meta name="m">'), [True])

    def test_an_end_tag_that_starts_the_body_inside_a_title_is_text(self):
        self.assertEqual(self.meta_flags('<head><title></body></title><meta name="m">'), [True])

    def test_an_end_tag_that_starts_the_body_inside_a_template_ends_head(self):
        # A browser ignores it inside a template; ending head is the safe side.
        self.assertEqual(self.meta_flags('<head><template></body></template><meta name="m">'), [False])

    def test_an_end_tag_with_nothing_open_is_ignored(self):
        self.assertEqual(self.meta_flags('<head></template></noscript></script></style><meta name="m">'), [True])

    def test_a_second_doctype_and_a_comment_in_head_do_not_end_it(self):
        self.assertEqual(self.meta_flags('<head><!doctype html><!-- </body> --><meta name="m">'), [True])

    def test_a_page_in_utf16_is_refused(self):
        dist = fixture.build(self)
        page = Path(dist, "es.html")
        page.write_bytes(page.read_text(encoding="utf-8").encode("utf-16-le"))
        self.assertEqual(pages.load(dist).unreadable, ["es.html: holds a NUL byte, which is not allowed"])


class RefusedCharacters(unittest.TestCase):
    def test_the_set_holds_exactly_what_the_old_expression_matched(self):
        # The old expression, written as one class of single characters built by chr(), with no range in it.
        codes = [*range(0x00, 0x09), 0x0B, 0x0C, *range(0x0E, 0x20), *range(0x7F, 0xA0), 0xFEFF, 0xFFFE, 0xFFFF]
        old = re.compile("[" + "".join(chr(code) for code in codes) + "]")
        surrogates = range(0xD800, 0xE000)
        mismatches = [
            hex(code)
            for code in range(0x110000)
            if code not in surrogates
            and (old.fullmatch(chr(code)) is not None) != (chr(code) in pages.REFUSED_CHARACTERS)
        ]
        self.assertEqual(mismatches, [])


if __name__ == "__main__":
    unittest.main()
