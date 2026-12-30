import unittest
from pathlib import Path

import check_redirects
import fixture

ROOT = Path(__file__).resolve().parents[3]
REAL = (ROOT / "public" / "_redirects").read_bytes().decode("ascii")
RULE = check_redirects.RULES[0]
# A file that holds every rule of the list once, so that a finding is about the added or removed line alone.
ALL = "\n".join(check_redirects.RULES)
NOT_IN_LIST = "not in the list of the site; add it to RULES in check_redirects.py"
MISSING = f"_redirects: the rule {RULE} is missing"
HOSTILE = (
    "/blog https://evil.example/ 301",
    "/blog //evil.example/ 301",
    "/blog /\\evil.example 301",
    "/* https://evil.example/ 301",
    "/* /es 301",
    "/blog /es/blog 999",
    "/blog /es/blog 200",
    "/blog",
    "/blog /es 301 extra",
    "blog /es 301",
    "/** /es 301",
    "/a/* /es 301",
    "/:x /es 301",
    "//host/a /es 301",
    "/a?b=1 /es 301",
    "https://glyndor.net/a /es 301",
    "/old/* /:splat 301",
    "/a /.//evil.example 302",
    "/a /x/..//evil.example",
    "/a /%2e//evil.example",
    "/a /%5cevil.example 301",
    "/a /%0aevil.example 301",
    "/ /es/ 302",
    "/about /es/about 301",
    "/a /a 301",
)


def run(test, text):
    return check_redirects.check(fixture.build(test, {"_redirects": text}), [])


class Redirects(unittest.TestCase):
    def test_the_file_in_the_repository_passes(self):
        self.assertEqual(run(self, REAL), [])

    def test_a_hostile_line_next_to_the_rule_is_not_in_the_list(self):
        for line in HOSTILE:
            with self.subTest(line=line):
                self.assertEqual(run(self, f"{ALL}\n{line}\n"), [f"_redirects:{len(check_redirects.RULES) + 1}: {NOT_IN_LIST}"])

    def test_the_rule_written_twice_fails(self):
        self.assertEqual(
            run(self, f"{ALL}\n{RULE}\n"),
            [f"_redirects: the rule {RULE} is there 2 times, not once"],
        )

    def test_the_rule_missing_fails(self):
        self.assertEqual(run(self, "# only a comment\n")[0], MISSING)
        self.assertEqual(len(run(self, "# only a comment\n")), len(check_redirects.RULES))

    def test_the_file_missing_fails(self):
        self.assertEqual(len(run(self, None)), len(check_redirects.RULES))

    def test_a_non_ascii_look_alike_fails(self):
        self.assertEqual(
            run(self, f"{RULE.replace(' ', chr(0xA0), 1)}\n"),
            ["_redirects: holds a character that is not plain ASCII"],
        )

    def test_a_tab_instead_of_the_blank_passes(self):
        self.assertEqual(run(self, ALL.replace(" ", "\t") + "\n"), [])

    def test_blank_runs_are_folded_and_comments_pass(self):
        self.assertEqual(run(self, f"# the site\n   {ALL.replace(' ', '   ')}   \n"), [])

    def test_crlf_fails(self):
        self.assertEqual(
            run(self, f"{RULE}\r\n"),
            ["_redirects: holds control character U+000D, which is not allowed"],
        )

    def test_a_control_character_fails(self):
        self.assertEqual(
            run(self, f"{RULE}\x01\n"),
            ["_redirects: holds control character U+0001, which is not allowed"],
        )


if __name__ == "__main__":
    unittest.main()
