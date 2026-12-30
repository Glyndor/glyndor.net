import sys
import unittest
from collections import namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_peers

Page = namedtuple("Page", "name text")


def findings(body):
    return check_peers.check("dist", [Page("index.html", f"<body>{body}</body>")])


class Peers(unittest.TestCase):
    def test_radios_side_by_side_with_one_marker_fail(self):
        errors = findings(
            '<fieldset><input class="peer/program sr-only"><label>a</label>'
            '<input class="peer/program sr-only"><label>b</label></fieldset>'
        )
        self.assertEqual(
            errors,
            ['index.html: two siblings carry the marker "peer/program"; wrap each with what it styles'],
        )

    def test_bare_markers_side_by_side_fail(self):
        errors = findings('<input class="peer"><label>a</label><input class="peer"><label>b</label>')
        self.assertEqual(
            errors, ['index.html: two siblings carry the marker "peer"; wrap each with what it styles']
        )

    def test_each_radio_in_its_own_wrapper_passes(self):
        option = '<div><input class="peer sr-only"><label>a</label></div>'
        self.assertEqual(findings(f"<fieldset>{option}{option}</fieldset>"), [])

    def test_different_markers_and_peer_checked_pass(self):
        self.assertEqual(
            findings('<input class="peer/a"><input class="peer/b"><p class="peer-checked/a:block">x</p>'), []
        )


if __name__ == "__main__":
    unittest.main()
