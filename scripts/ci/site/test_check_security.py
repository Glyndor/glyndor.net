import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import check_security
import fixture
import pages

NOW = datetime(2026, 12, 26, tzinfo=timezone.utc)
PATH = check_security.PATH
BASE = [
    "Contact: https://github.com/Glyndor/glyndor.net/security/advisories/new",
    "Policy: https://github.com/Glyndor/.github/blob/main/SECURITY.md",
    "Preferred-Languages: en, es",
    "Canonical: https://glyndor.net/.well-known/security.txt",
    "Expires: 2027-06-01T00:00:00Z",
]
ROWS = {
    "the site's file": (BASE, []),
    "another Contact": (
        [BASE[0].replace("glyndor.net/security", "evil.example/security")] + BASE[1:],
        [f"{PATH}: Contact is not the value of the site"],
    ),
    "another Policy": (
        [BASE[0], "Policy: https://evil.example/", *BASE[2:]],
        [f"{PATH}: Policy is not the value of the site"],
    ),
    "another Preferred-Languages": (
        [BASE[0], BASE[1], "Preferred-Languages: fr", *BASE[3:]],
        [f"{PATH}: Preferred-Languages is not the value of the site"],
    ),
    "another Canonical": (
        [*BASE[:3], "Canonical: https://evil.example/.well-known/security.txt", BASE[4]],
        [f"{PATH}: Canonical is not the value of the site"],
    ),
    "a line that the site does not list": (
        [*BASE, "Hiring: https://evil.example/jobs"],
        [f"{PATH}: Hiring is not in the list of the site"],
    ),
    "Contact twice": ([*BASE, BASE[0]], [f"{PATH}: Contact appears 2 times, not once"]),
    "Expires twice": ([*BASE, "Expires: 2027-06-02T00:00:00Z"], [f"{PATH}: Expires appears 2 times, not once"]),
    "no Expires": ([*BASE[:4]], [f"{PATH}: Expires appears 0 times, not once"]),
    "an Expires that is not a date": (
        [*BASE[:4], "Expires: 2027-13-45T00:00:00Z"],
        [f"{PATH}: Expires is not a date of the form 2027-12-25T04:01:34Z"],
    ),
    "an Expires without zero padding": (
        [*BASE[:4], "Expires: 2027-6-1T0:0:0Z"],
        [f"{PATH}: Expires is not a date of the form 2027-12-25T04:01:34Z"],
    ),
    "an Expires with an offset": (
        [*BASE[:4], "Expires: 2027-06-01T00:00:00+01:00"],
        [f"{PATH}: Expires is not a date of the form 2027-12-25T04:01:34Z"],
    ),
    "an Expires that has passed": (
        [*BASE[:4], "Expires: 2026-12-01T00:00:00Z"],
        [f"{PATH}: Expires has passed"],
    ),
    "an Expires less than 30 days away": (
        [*BASE[:4], "Expires: 2027-01-15T00:00:00Z"],
        [f"{PATH}: Expires is less than 30 days away"],
    ),
    "an Expires more than a year away": (
        [*BASE[:4], "Expires: 2028-12-26T00:00:00Z"],
        [f"{PATH}: Expires is more than a year away"],
    ),
    "a line without a colon": (
        [*BASE[:4], "Expires 2027-06-01T00:00:00Z"],
        [f"{PATH}:5: not a 'Name: value' line", f"{PATH}: Expires appears 0 times, not once"],
    ),
}


class Security(unittest.TestCase):
    def check(self, lines, now=NOW):
        dist = fixture.build(self, {PATH: "\n".join(lines) + "\n"})
        return check_security.check(dist, pages.load(dist), now)

    def test_the_site_file_in_the_repository_passes(self):
        dist = Path(__file__).resolve().parents[3] / "dist"
        if not (dist / PATH).is_file():
            self.skipTest("the build is not in the repository")
        # The build writes its own date, so a fixed one would age.
        self.assertEqual(check_security.check(dist, pages.load(dist), datetime.now(timezone.utc)), [])

    def test_an_expires_a_year_after_the_build_depends_on_the_day_checked(self):
        expires = (NOW + timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines = [*BASE[:4], f"Expires: {expires}"]
        self.assertEqual(self.check(lines, NOW), [])
        self.assertEqual(self.check(lines, NOW - timedelta(days=1)), [f"{PATH}: Expires is more than a year away"])

    def test_the_table_of_variants(self):
        for label, (lines, expected) in ROWS.items():
            with self.subTest(label):
                self.assertEqual(self.check(lines), expected)

    def test_a_missing_file_fails(self):
        dist = fixture.build(self, {PATH: None})
        self.assertEqual(check_security.check(dist, pages.load(dist), NOW), [f"{PATH}: is missing"])


if __name__ == "__main__":
    unittest.main()
