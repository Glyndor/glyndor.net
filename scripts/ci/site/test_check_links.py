import unittest

import check_links
import fixture
import pages


def with_link(test, body):
    changes = {"es.html": fixture.page("/es", "es", "/", "/es", body)}
    return fixture.report(test, check_links, changes)


class Links(unittest.TestCase):
    def test_a_good_site_passes(self):
        self.assertEqual(fixture.report(self, check_links), [])

    def test_missing_page_fails(self):
        self.assertEqual(
            with_link(self, '<a href="/proyectos/podup">x</a>'),
            ["es.html: broken link /proyectos/podup"],
        )

    def test_a_redirecting_link_fails(self):
        self.assertEqual(len(with_link(self, '<a href="/es.html">x</a>')), 1)

    def test_missing_image_candidate_fails(self):
        self.assertEqual(len(with_link(self, '<img srcset="/_astro/a.B2Fu0zNf.css 1x, /no.webp 2x">')), 1)

    def test_missing_social_image_fails(self):
        body = '<meta property="og:image" content="https://glyndor.net/no.webp">'
        self.assertEqual(len(with_link(self, body)), 1)

    def test_external_links_are_not_followed(self):
        self.assertEqual(with_link(self, '<a href="https://github.com/nope">x</a>'), [])

    def test_a_link_to_this_site_over_http_is_reported(self):
        self.assertEqual(
            with_link(self, '<a href="http://glyndor.net/es">x</a>'),
            ["es.html: link to the site over http http://glyndor.net/es"],
        )

    def test_a_missing_iframe_is_followed(self):
        self.assertEqual(
            with_link(self, '<iframe src="/nope">'),
            ["es.html: broken link /nope"],
        )

    def test_a_missing_object_is_followed(self):
        self.assertEqual(
            with_link(self, '<object data="/nope.svg"></object>'),
            ["es.html: broken link /nope.svg"],
        )

    def test_a_missing_video_poster_is_followed(self):
        self.assertEqual(
            with_link(self, '<video poster="/nope.webp"></video>'),
            ["es.html: broken link /nope.webp"],
        )

    def test_an_external_iframe_is_not_followed(self):
        self.assertEqual(with_link(self, '<iframe src="https://example.com/x"></iframe>'), [])

    def test_an_unreadable_reference_is_a_broken_link(self):
        self.assertEqual(
            with_link(self, '<a href="http://[">x</a>'),
            ["es.html: broken link http://["],
        )
        self.assertEqual(
            with_link(self, '<a href="http://[::1">x</a>'),
            ["es.html: broken link http://[::1"],
        )

    def test_a_page_that_is_not_utf8_is_one_finding(self):
        dist = fixture.build(self)
        (dist / "bad.html").write_bytes(b"<html>\xff</html>")
        self.assertEqual(
            check_links.check(dist, pages.load(dist)),
            ["bad.html: not valid UTF-8"],
        )

    def test_a_protocol_relative_link_to_a_missing_page_fails(self):
        self.assertEqual(with_link(self, '<a href="//glyndor.net/gone">x</a>'), ["es.html: broken link //glyndor.net/gone"])

    def test_a_link_to_this_site_with_its_default_port_is_checked(self):
        self.assertEqual(with_link(self, '<a href="https://glyndor.net:443/">x</a>'), [])

    def test_an_upper_case_link_to_a_missing_page_fails(self):
        self.assertEqual(
            with_link(self, '<a href="https://GLYNDOR.NET/gone">x</a>'),
            ["es.html: broken link https://GLYNDOR.NET/gone"],
        )

    def test_an_absolute_link_to_another_site_is_not_checked(self):
        self.assertEqual(with_link(self, '<a href="https://example.org/x">x</a>'), [])

    def test_a_protocol_relative_link_to_another_site_is_not_checked(self):
        self.assertEqual(with_link(self, '<a href="//example.org/x">x</a>'), [])

    def test_a_protocol_relative_link_to_an_html_file_is_a_redirect_and_fails(self):
        self.assertEqual(
            with_link(self, '<a href="//glyndor.net/es.html">x</a>'),
            ["es.html: broken link //glyndor.net/es.html"],
        )

    def test_an_image_map_area_to_a_missing_page_fails(self):
        self.assertEqual(
            with_link(self, '<map name="m"><area href="/gone" alt="x"></map>'),
            ["es.html: broken link /gone"],
        )

    def test_an_image_map_area_to_an_existing_page_passes(self):
        changes = {
            "es.html": fixture.page("/es", "es", "/", "/es", '<map name="m"><area href="/gone" alt="x"></map>'),
            "gone": "x",
        }
        self.assertEqual(fixture.report(self, check_links, changes), [])

    def test_a_missing_secure_social_image_is_followed(self):
        body = '<meta property="og:image:secure_url" content="https://glyndor.net/no.webp">'
        self.assertEqual(
            with_link(self, body),
            ["es.html: broken link https://glyndor.net/no.webp"],
        )

    def test_a_relative_image_of_a_directory_index_resolves_in_the_directory(self):
        changes = {"es/index.html": fixture.page("/es/", "es", "/", "/es", '<img src="a.webp">'), "es/a.webp": "x"}
        self.assertEqual(fixture.report(self, check_links, changes), [])

    def test_a_relative_image_is_not_taken_from_the_root(self):
        changes = {"es/index.html": fixture.page("/es/", "es", "/", "/es", '<img src="a.webp">'), "a.webp": "x"}
        self.assertEqual(fixture.report(self, check_links, changes), ["es/index.html: broken link a.webp"])

    def test_a_relative_link_of_a_named_page_resolves_in_its_directory(self):
        changes = {
            "es/page.html": fixture.page("/es/page", "es", "/", "/es", '<a href="other">x</a>'),
            "es/other.html": fixture.page("/es/other", "es", "/", "/es"),
        }
        self.assertEqual(fixture.report(self, check_links, changes), [])

    def test_a_relative_link_naming_an_html_file_is_a_redirect_and_fails(self):
        changes = {
            "es/page.html": fixture.page("/es/page", "es", "/", "/es", '<a href="other.html">x</a>'),
            "es/other.html": fixture.page("/es/other", "es", "/", "/es"),
        }
        self.assertEqual(fixture.report(self, check_links, changes), ["es/page.html: broken link other.html"])

    def test_a_parent_reference_resolves_from_the_directory(self):
        changes = {"es/index.html": fixture.page("/es/", "es", "/", "/es", '<a href="../x.css">x</a>'), "x.css": "p{}"}
        self.assertEqual(fixture.report(self, check_links, changes), [])

    def test_a_parent_reference_to_a_missing_file_fails(self):
        changes = {"es/index.html": fixture.page("/es/", "es", "/", "/es", '<a href="../x.css">x</a>')}
        self.assertEqual(fixture.report(self, check_links, changes), ["es/index.html: broken link ../x.css"])

    def test_a_svg_use_of_a_missing_file_fails(self):
        self.assertEqual(
            with_link(self, '<svg><use href="/icons.svg#a"></use></svg>'),
            ["es.html: broken link /icons.svg#a"],
        )

    def test_a_svg_use_of_an_existing_file_passes(self):
        changes = {
            "es.html": fixture.page("/es", "es", "/", "/es", '<svg><use href="/icons.svg#a"></use></svg>'),
            "icons.svg": "<svg/>",
        }
        self.assertEqual(fixture.report(self, check_links, changes), [])

    def test_an_svg_use_of_a_fragment_in_the_page_passes(self):
        self.assertEqual(with_link(self, '<svg><use href="#local"></use></svg>'), [])

    def test_an_xlink_href_on_a_link_is_followed(self):
        self.assertEqual(with_link(self, '<a xlink:href="/gone">x</a>'), ["es.html: broken link /gone"])

    def test_the_old_epistle_install_command_is_refused(self):
        self.assertEqual(
            with_link(self, "<pre><code>curl -fsSL https://glyndor.net/install/epistle | sh</code></pre>"),
            ["es.html: install command to an address the site does not serve https://glyndor.net/install/epistle"],
        )

    def test_each_current_install_command_passes(self):
        commands = (
            "curl -fsSL https://apt.glyndor.net/install/podup | sudo sh",
            "curl -fsSL https://rpm.glyndor.net/install/podup | sudo sh",
            "curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podup | sudo sh",
            "curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh",
            "curl -fsSL https://raw.githubusercontent.com/Glyndor/helmly/main/install.sh | sudo bash",
        )
        body = "".join(f"<pre><code>{command}</code></pre>" for command in commands)
        self.assertEqual(with_link(self, body), [])

    def test_each_published_key_download_passes(self):
        commands = (
            "curl -fsSLO https://apt.glyndor.net/glyndor-archive-keyring.deb.asc",
            "curl -fsSL https://rpm.glyndor.net/glyndor-rpm-key.asc -o glyndor-rpm-key.asc",
            "curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/glyndor-pacman-key.asc",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(with_link(self, f"<pre><code>{command}</code></pre>"), [])

    def test_an_unpublished_key_path_is_refused(self):
        self.assertEqual(
            with_link(self, "<pre><code>curl -fsSL https://rpm.glyndor.net/rpm-key.asc</code></pre>"),
            ["es.html: install command to an address the site does not serve https://rpm.glyndor.net/rpm-key.asc"],
        )

    def test_an_install_command_to_an_unknown_glyndor_host_is_refused(self):
        self.assertEqual(
            with_link(self, "<pre><code>curl -fsSL https://get.glyndor.net/install/podup | sh</code></pre>"),
            ["es.html: install command to an address the site does not serve https://get.glyndor.net/install/podup"],
        )

    def test_an_install_command_over_http_is_refused(self):
        self.assertEqual(
            with_link(self, "<pre><code>curl -fsSL http://apt.glyndor.net/install/podup | sudo sh</code></pre>"),
            ["es.html: install command over http http://apt.glyndor.net/install/podup"],
        )


if __name__ == "__main__":
    unittest.main()
