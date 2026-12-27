import unittest
from pathlib import Path

import check_headers
import fixture

ROOT = Path(__file__).resolve().parents[3]

REAL = (ROOT / "public" / "_headers").read_text(encoding="utf-8")
NEXT = len(REAL.splitlines()) + 1
CACHE = "public, max-age=31536000, immutable"


def run(test, text):
    return check_headers.check(fixture.build(test, {"_headers": text}), [])


class Headers(unittest.TestCase):
    def test_the_file_in_the_repository_passes(self):
        self.assertEqual(run(self, REAL), [])

    def test_a_missing_file_fails(self):
        self.assertEqual(run(self, None), ["_headers: missing"])

    def test_a_dropped_header_fails(self):
        self.assertEqual(len(run(self, REAL.replace("nosniff", "sniff"))), 1)

    def test_a_shorter_cache_fails(self):
        self.assertEqual(len(run(self, REAL.replace("31536000", "60"))), 1)

    def test_hsts_fails(self):
        text = REAL + "  Strict-Transport-Security: max-age=1\n"
        self.assertEqual(len(run(self, text)), 1)

    def test_a_long_line_fails(self):
        self.assertEqual(len(run(self, REAL + "# " + "a" * 2000 + "\n")), 1)

    def test_too_many_rules_fail(self):
        text = REAL + "".join(f"/p{n}\n  X-A{n}: b\n" for n in range(99))
        self.assertEqual(len(run(self, text)), 1)

    def test_a_header_without_value_fails(self):
        self.assertEqual(len(run(self, REAL + "  X-Broken\n")), 1)

    def test_a_header_before_any_pattern_fails(self):
        self.assertEqual(len(run(self, "  X-A: b\n" + REAL)), 1)

    def test_a_header_without_a_name_is_reported_and_not_kept(self):
        rules, errors = check_headers.parse(REAL + "  : nosniff\n")
        self.assertEqual(errors, [f"_headers:{NEXT}: not a 'Name: value' line"])
        self.assertNotIn("", rules["/_astro/*"])

    def test_a_header_name_with_a_space_is_reported_and_not_kept(self):
        rules, errors = check_headers.parse(REAL + "  X A: 1\n")
        self.assertEqual(errors, [f"_headers:{NEXT}: not a 'Name: value' line"])
        self.assertNotIn("x a", rules["/_astro/*"])

    def test_a_header_line_without_a_colon_is_reported_and_not_kept(self):
        rules, errors = check_headers.parse(REAL + "  Cache-Control\n")
        self.assertEqual(errors, [f"_headers:{NEXT}: not a 'Name: value' line"])
        self.assertEqual(rules["/_astro/*"]["cache-control"], CACHE)

    def test_a_file_that_is_not_utf8_is_a_finding(self):
        dist = fixture.build(self)
        Path(dist, "_headers").write_bytes(b"/*\n  X-A: \xff\n")
        self.assertEqual(check_headers.check(dist, []), ["_headers: not valid UTF-8"])

    def test_a_detach_of_a_required_header_is_a_finding(self):
        text = REAL + "/*.jpg\n  ! Content-Security-Policy\n"
        self.assertEqual(run(self, text), [f"_headers:{NEXT + 1}: detaches Content-Security-Policy"])

    def test_a_detach_of_x_content_type_options_is_a_finding(self):
        text = REAL + "/*.jpg\n  ! X-Content-Type-Options\n"
        self.assertEqual(run(self, text), [f"_headers:{NEXT + 1}: detaches X-Content-Type-Options"])

    def test_a_detach_of_permissions_policy_is_a_finding(self):
        text = REAL + "/*.jpg\n  ! Permissions-Policy\n"
        self.assertEqual(run(self, text), [f"_headers:{NEXT + 1}: detaches Permissions-Policy"])

    def test_a_detach_of_permissions_policy_in_any_case_is_a_finding(self):
        text = REAL + "/*.jpg\n  ! permissions-policy\n"
        self.assertEqual(run(self, text), [f"_headers:{NEXT + 1}: detaches permissions-policy"])

    def test_a_detach_of_permissions_policy_with_extra_spaces_is_a_finding(self):
        text = REAL + "/*.jpg\n  !   Permissions-Policy  \n"
        self.assertEqual(run(self, text), [f"_headers:{NEXT + 1}: detaches Permissions-Policy"])

    def test_a_detach_of_each_required_header_is_a_finding(self):
        for name in check_headers.REQUIRED:
            with self.subTest(header=name):
                text = REAL + f"/*.jpg\n  ! {name}\n"
                self.assertEqual(run(self, text), [f"_headers:{NEXT + 1}: detaches {name}"])

    def test_a_detach_of_each_enforced_header_is_a_finding(self):
        # The enforced set and the detach rule read the same names, so a header added to
        # the checks cannot be left out of the rule.
        for name in sorted(check_headers.ENFORCED):
            with self.subTest(header=name):
                text = REAL + f"/*.jpg\n  ! {name}\n"
                self.assertEqual(run(self, text), [f"_headers:{NEXT + 1}: detaches {name}"])

    def test_a_detach_of_a_header_outside_the_required_set_is_allowed(self):
        self.assertEqual(run(self, REAL + "/*.jpg\n  ! X-Robots-Tag\n"), [])

    def test_a_detach_without_a_valid_name_is_not_a_header_line(self):
        self.assertEqual(
            run(self, REAL + "/*.jpg\n  ! X A\n"),
            [f"_headers:{NEXT + 1}: not a 'Name: value' line"],
        )

    def test_another_rule_that_sets_a_required_header_to_another_value_fails(self):
        self.assertEqual(
            run(self, REAL + "/admin/*\n  X-Content-Type-Options: sniff\n"),
            [
                "_headers: /admin/*: X-Content-Type-Options is also set by /*",
                "_headers: /admin/* sets x-content-type-options to another value",
            ],
        )

    def test_a_byte_order_mark_at_the_start_is_a_finding(self):
        self.assertEqual(run(self, "\ufeff" + REAL), ["_headers: starts with a byte order mark, which is not allowed"])

    def test_a_header_set_twice_in_one_rule_is_a_finding(self):
        text = REAL.replace("\n/*\n", "\n/*\n  Permissions-Policy: camera=()\n", 1)
        self.assertEqual(run(self, text), ["_headers: /*: Permissions-Policy is set twice"])

    def test_a_header_set_twice_in_one_rule_in_another_case_is_a_finding(self):
        text = REAL.replace("\n/*\n", "\n/*\n  X-Frame-Options: DENY\n  x-frame-options: DENY\n", 1)
        self.assertEqual(run(self, text), ["_headers: /*: X-Frame-Options is set twice"])

    def test_the_same_header_under_two_patterns_is_a_finding(self):
        text = REAL + "/x/*\n  X-Frame-Options: DENY\n/y/*\n  X-Frame-Options: DENY\n"
        self.assertEqual(len(run(self, text)), 1)

    def test_a_required_header_under_two_patterns_is_a_finding(self):
        text = REAL + "/blog/*\n  X-Content-Type-Options: nosniff\n"
        self.assertEqual(len(run(self, text)), 1)

    def test_a_rule_that_grants_a_feature_fails(self):
        text = REAL + "/video/*\n  Permissions-Policy: camera=(self)\n"
        errors = run(self, text)
        self.assertIn("_headers: /video/* Permissions-Policy must deny camera=()", errors)

    def test_a_rule_without_permissions_policy_is_not_judged_by_it(self):
        self.assertEqual(run(self, REAL + "/img/*\n  X-Robots-Tag: noindex\n"), [])

    def test_a_cache_rule_that_keeps_nothing_fails(self):
        for prefix in ("no-store", "no-cache", "private"):
            with self.subTest(directive=prefix):
                text = REAL.replace("public, max-age=31536000, immutable", f"{prefix}, max-age=31536000, immutable")
                self.assertEqual(run(self, text), ["_headers: /_astro/* must be cached for a year and immutable"])

    def test_a_cache_rule_with_a_second_max_age_fails(self):
        text = REAL.replace("public, max-age=31536000, immutable", "max-age=60, max-age=31536000, immutable")
        self.assertEqual(run(self, text), ["_headers: /_astro/* must be cached for a year and immutable"])

    def test_a_cache_rule_with_public_and_the_year_passes(self):
        text = REAL.replace("public, max-age=31536000, immutable", "max-age=31536000, immutable, public")
        self.assertEqual(run(self, text), [])

    def test_a_permissions_policy_that_names_a_feature_twice_fails(self):
        text = REAL.replace("camera=(),", "camera=(), camera=(self),")
        self.assertIn("_headers: /* Permissions-Policy names camera twice", run(self, text))

    def test_a_permissions_policy_that_grants_a_feature_alone_fails(self):
        text = REAL.replace("camera=()", "camera=(self)")
        self.assertIn("_headers: /* Permissions-Policy must deny camera=()", run(self, text))


if __name__ == "__main__":
    unittest.main()
