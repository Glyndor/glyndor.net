import unittest
from pathlib import Path

import check_seo
import fixture
import pages


def edited(name, old, new):
    return {name: fixture.files()[name].replace(old, new)}


def alternate(language, href):
    return f'<link rel="alternate" hreflang="{language}" href="{href}">'


def repeated(errors):
    return [error for error in errors if "more than one alternate" in error]


class Seo(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_seo, {}), [])

    def test_file_form_canonical_fails(self):
        changes = edited(
            "es.html",
            'rel="canonical" href="https://glyndor.net/es"',
            'rel="canonical" href="https://glyndor.net/es.html"',
        )
        self.assertEqual(len(fixture.report(self, check_seo, changes)), 1)

    def test_alternate_without_target_fails(self):
        changes = {"es.html": fixture.page("/es", "es", "/nope", "/es")}
        self.assertTrue(any("does not exist" in e for e in fixture.report(self, check_seo, changes)))

    def test_alternate_that_does_not_link_back_fails(self):
        changes = {"es.html": fixture.page("/es", "es", "/es", "/es")}
        self.assertTrue(any("does not link back" in e for e in fixture.report(self, check_seo, changes)))

    def test_missing_not_found_page_fails(self):
        self.assertEqual(fixture.report(self, check_seo, {"es/404.html": None}), ["es/404.html: missing"])

    def test_indexable_not_found_page_fails(self):
        changes = edited("404.html", 'content="noindex"', 'content="index, follow"')
        self.assertEqual(len(fixture.report(self, check_seo, changes)), 1)

    def test_structured_data_in_file_form_fails(self):
        body = '<script type="application/ld+json">{"url":"https://glyndor.net/x.html"}</script>'
        changes = {"es.html": fixture.page("/es", "es", "/", "/es", body)}
        self.assertEqual(len(fixture.report(self, check_seo, changes)), 1)

    def test_product_page_with_the_organisation_banner_fails(self):
        image = '<meta property="og:image" content="https://glyndor.net/_astro/glyndor-net.x.webp">'
        english, spanish = "/projects/podup", "/es/proyectos/podup"
        changes = {
            "projects/podup.html": fixture.page(english, "en", english, spanish, image),
            "es/proyectos/podup.html": fixture.page(spanish, "es", english, spanish, image),
        }
        self.assertEqual(len(fixture.report(self, check_seo, changes)), 2)

    def test_product_page_with_a_digit_in_its_slug_needs_the_banner(self):
        image = '<meta property="og:image" content="https://glyndor.net/_astro/glyndor-net.x.webp">'
        english, spanish = "/projects/podup2", "/es/proyectos/podup2"
        changes = {
            "projects/podup2.html": fixture.page(english, "en", english, spanish, image),
            "es/proyectos/podup2.html": fixture.page(spanish, "es", english, spanish, image),
        }
        self.assertEqual(
            fixture.report(self, check_seo, changes),
            [
                "es/proyectos/podup2.html: og:image is not the product banner",
                "projects/podup2.html: og:image is not the product banner",
            ],
        )

    def test_pages_that_are_not_products_keep_the_organisation_banner(self):
        image = '<meta property="og:image" content="https://glyndor.net/_astro/glyndor-net.x.webp">'
        rows = (
            ("/projects", "projects.html", "en"),
            ("/es/proyectos", "es/proyectos.html", "es"),
            ("/blog/a2", "blog/a2.html", "en"),
        )
        for path, name, lang in rows:
            with self.subTest(path=path):
                changes = {name: fixture.page(path, lang, path, path, image)}
                self.assertEqual(fixture.report(self, check_seo, changes), [])

    def test_sitemap_entry_that_is_not_served_fails(self):
        changes = {"sitemap-0.xml": fixture.sitemap("/gone")}
        self.assertEqual(len(fixture.report(self, check_seo, changes)), 1)

    def test_structured_data_that_is_an_array_passes(self):
        body = '<script type="application/ld+json">[{"@type":"Organization"}]</script>'
        changes = {"index.html": fixture.page("/", "en", "/", "/es", body)}
        self.assertEqual(fixture.report(self, check_seo, changes), [])

    def test_graph_with_another_url_fails(self):
        body = (
            '<script type="application/ld+json">'
            '{"@graph":[{"@type":"BlogPosting","url":"https://glyndor.net/other"}]}'
            "</script>"
        )
        changes = {"blog/a.html": fixture.page("/blog/a", "en", "/blog/a", "/blog/a", body)}
        self.assertEqual(
            fixture.report(self, check_seo, changes),
            ["blog/a.html: structured data url is not the canonical URL"],
        )

    def test_structured_data_that_is_not_json_fails(self):
        body = '<script type="application/ld+json">{"@type":"BlogPosting","datePublished":}</script>'
        changes = {"index.html": fixture.page("/", "en", "/", "/es", body)}
        self.assertEqual(
            fixture.report(self, check_seo, changes),
            ["index.html: structured data is not valid JSON"],
        )

    def test_structured_data_that_is_a_scalar_fails(self):
        for value in ('"text"', "3"):
            body = f'<script type="application/ld+json">{value}</script>'
            changes = {"index.html": fixture.page("/", "en", "/", "/es", body)}
            self.assertEqual(
                fixture.report(self, check_seo, changes),
                ["index.html: structured data is not valid JSON"],
                value,
            )

    def test_repeated_hreflang_with_two_hrefs_fails(self):
        body = alternate("es", "https://glyndor.net/es/other")
        changes = {"es.html": fixture.page("/es", "es", "/", "/es", body)}
        self.assertEqual(
            repeated(fixture.report(self, check_seo, changes)),
            ["es.html: more than one alternate for hreflang es"],
        )

    def test_repeated_hreflang_with_the_same_href_fails(self):
        body = alternate("es", "https://glyndor.net/es")
        changes = {"es.html": fixture.page("/es", "es", "/", "/es", body)}
        self.assertEqual(
            repeated(fixture.report(self, check_seo, changes)),
            ["es.html: more than one alternate for hreflang es"],
        )

    def test_hreflang_in_two_cases_fails(self):
        body = alternate("ES", "https://glyndor.net/es")
        changes = {"es.html": fixture.page("/es", "es", "/", "/es", body)}
        self.assertEqual(
            repeated(fixture.report(self, check_seo, changes)),
            ["es.html: more than one alternate for hreflang es"],
        )

    def test_one_alternate_of_each_language_passes(self):
        self.assertEqual(repeated(fixture.report(self, check_seo, {})), [])

    def test_a_sitemap_that_is_not_utf_8_does_not_stop_the_check(self):
        dist = fixture.build(self, {"sitemap-1.xml": fixture.sitemap("/gone")})
        Path(dist, "sitemap-0.xml").write_bytes(b"<urlset>\xff</urlset>")
        self.assertCountEqual(
            check_seo.check(dist, pages.load(dist)),
            ["sitemap-0.xml: not valid UTF-8", "sitemap-1.xml: https://glyndor.net/gone is not served"],
        )

    def test_a_noindex_meta_under_another_robot_name_fails(self):
        for name in ("googlebot", "bingbot", "googlebot-news", "slurp", "duckduckbot", "examplebot"):
            with self.subTest(name=name):
                body = f'<meta name="{name}" content="noindex">'
                changes = {"index.html": fixture.page("/", "en", "/", "/es", body)}
                self.assertEqual(
                    fixture.report(self, check_seo, changes),
                    [f"index.html: must not be noindex (meta name {name})"],
                )

    def test_noindex_or_none_in_robots_in_any_case_fails(self):
        for content in ("NOINDEX, follow", "none"):
            with self.subTest(content=content):
                body = f'<meta name="robots" content="{content}">'
                changes = {"index.html": fixture.page("/", "en", "/", "/es", body)}
                self.assertEqual(
                    fixture.report(self, check_seo, changes),
                    ["index.html: must not be noindex (meta name robots)"],
                )

    def test_a_meta_that_is_not_a_robot_name_passes(self):
        body = '<meta name="description" content="noindex pages are not listed">'
        changes = {"index.html": fixture.page("/", "en", "/", "/es", body)}
        self.assertEqual(fixture.report(self, check_seo, changes), [])

    def test_sitemap_locations_that_are_not_canonical_fail(self):
        locations = (
            "http://glyndor.net/es",
            "https://www.glyndor.net/es",
            "https://glyndor.net:443/es",
            "https://GLYNDOR.NET/es",
            "https://glyndor.net/es?x=1",
            "https://glyndor.net/es#a",
        )
        for location in locations:
            with self.subTest(location=location):
                changes = {"sitemap-0.xml": f"<urlset><url><loc>{location}</loc></url></urlset>"}
                self.assertEqual(
                    fixture.report(self, check_seo, changes),
                    [f"sitemap-0.xml: <loc> is not this site's canonical address: {location}"],
                )

    def test_a_canonical_sitemap_location_passes(self):
        changes = {"sitemap-0.xml": "<urlset><url><loc>https://glyndor.net/es</loc></url></urlset>"}
        self.assertEqual(fixture.report(self, check_seo, changes), [])


    def sitemap_with(self, inject="", after_declaration="", url_attributes=""):
        """The real shape of sitemap-0.xml, with a piece added before the close, after the declaration, or on a url."""
        text = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            + after_declaration
            + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'
            + f"<url{url_attributes}><loc>https://glyndor.net/</loc>"
            + '<xhtml:link rel="alternate" hreflang="en" href="https://glyndor.net/"/></url>'
            + inject
            + "</urlset>"
        )
        dist = fixture.build(self, {"sitemap-0.xml": text})
        return check_seo.check_sitemap(dist)

    def test_the_real_shape_of_the_sitemaps_passes(self):
        self.assertEqual(self.sitemap_with(), [])
        dist = fixture.build(self, {"sitemap-index.xml": (
            '<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<sitemap><loc>https://glyndor.net/sitemap-0.xml</loc></sitemap></sitemapindex>")})
        self.assertEqual(check_seo.check_sitemap(dist), [])

    def test_a_script_in_the_sitemap_is_refused(self):
        script = '<script xmlns="http://www.w3.org/1999/xhtml">document.title="x"</script>'
        self.assertEqual(
            self.sitemap_with(inject=script),
            ["sitemap-0.xml: element xhtml:script is not in the list of the site"],
        )

    def test_an_entity_in_the_sitemap_is_refused(self):
        doctype = '<!DOCTYPE urlset [<!ENTITY s "&#60;script>alert(1)&#60;/script>">]>'
        self.assertEqual(
            self.sitemap_with(after_declaration=doctype, inject="&s;"),
            [
                "sitemap-0.xml: a DOCTYPE is not allowed",
                "sitemap-0.xml: an entity declaration is not allowed",
                "sitemap-0.xml: an entity reference other than the five of XML is not allowed",
            ],
        )

    def test_an_xml_stylesheet_instruction_is_refused(self):
        self.assertEqual(
            self.sitemap_with(after_declaration='<?xml-stylesheet href="https://evil.example/x.xsl"?>'),
            ["sitemap-0.xml: a processing instruction other than the XML declaration is not allowed"],
        )

    def test_an_svg_element_in_the_sitemap_is_refused(self):
        self.assertEqual(
            self.sitemap_with(inject='<svg xmlns="http://www.w3.org/2000/svg"/>'),
            ["sitemap-0.xml: element {http://www.w3.org/2000/svg}svg is not in the list of the site"],
        )

    def test_an_extra_attribute_on_a_url_is_refused(self):
        self.assertEqual(
            self.sitemap_with(url_attributes=' onload="alert(1)"'),
            ["sitemap-0.xml: attribute onload on <url> is not in the list of the site"],
        )

    def test_a_cdata_section_in_the_sitemap_is_refused(self):
        self.assertEqual(
            self.sitemap_with(inject="<![CDATA[<script>alert(1)</script>]]>"),
            ["sitemap-0.xml: a CDATA section is not allowed"],
        )

    def test_a_declaration_other_than_the_doctype_is_refused(self):
        self.assertEqual(
            self.sitemap_with(after_declaration='<!ELEMENT urlset ANY>'),
            ["sitemap-0.xml: a declaration is not allowed"],
        )

    def test_a_comment_in_the_sitemap_is_refused(self):
        self.assertEqual(self.sitemap_with(inject="<!-- x -->"), ["sitemap-0.xml: a comment is not allowed"])
    def sitemap_bytes(self, data):
        dist = fixture.build(self, {"sitemap-0.xml": data})
        return check_seo.check_sitemap(dist)

    def test_a_utf16_sitemap_without_a_byte_order_mark_is_refused(self):
        text = (
            '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            '<?xml-stylesheet href="https://evil.example/x.xsl"?></urlset>'
        )
        for encoding in ("utf-16-le", "utf-16-be"):
            with self.subTest(encoding):
                self.assertEqual(
                    self.sitemap_bytes(text.encode(encoding)),
                    ["sitemap-0.xml: holds a NUL byte, which is not allowed"],
                )

    def test_a_utf16_sitemap_with_a_byte_order_mark_is_refused(self):
        text = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"/>'
        self.assertEqual(
            self.sitemap_bytes(text.encode("utf-16")),
            ["sitemap-0.xml: starts with a byte order mark, which is not allowed"],
        )

    def test_a_nul_in_the_middle_of_a_sitemap_is_refused(self):
        self.assertEqual(
            self.sitemap_with(inject="<url><loc>https://glyndor.net/\x00es</loc></url>"),
            ["sitemap-0.xml: holds a NUL byte, which is not allowed"],
        )

    def test_another_xml_declaration_is_refused(self):
        text = (
            '<?xml version="1.0" encoding="ISO-8859-1"?>'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"/>'
        )
        self.assertEqual(
            self.sitemap_bytes(text.encode("utf-8")),
            ["sitemap-0.xml: the XML declaration is not the one of the site"],
        )


if __name__ == "__main__":
    unittest.main()
