import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check_breaking
import fixture


def changes(entry):
    return {"changes/podup.html": fixture.page("/changes/podup", "en", "/", "/es", body=entry)}


def spanish(entry):
    return {"es/cambios/podup.html": fixture.page("/es/cambios/podup", "es", "/changes/podup", "/es/cambios/podup", body=entry)}


def section(mark):
    return f'<section aria-labelledby="v1-2-0"><h2 id="v1-2-0">1.2.0</h2>{mark}</section>'


def line(mark):
    return f'<p id="v1-2-0"><span>1.2.0</span>{mark}</p>'


UNMARKED = ["changes/podup.html: 1.2.0 has breaking changes and is not marked"]
SPANISH_UNMARKED = ["es/cambios/podup.html: 1.2.0 has breaking changes and is not marked"]


class Breaking(unittest.TestCase):
    def report(self, entry, breaking=True, site=changes):
        item = {"version": "1.2.0", "date": "2026-01-01"}
        if breaking:
            item["breaking"] = True
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "releases.json"
            data.write_text(json.dumps({"podup": [item], "epistle": []}), encoding="utf-8")
            with mock.patch.object(check_breaking, "DATA", data):
                return fixture.report(self, check_breaking, site(entry))

    def test_a_marked_note_passes(self):
        self.assertEqual(self.report(section("<span>Needs action</span>")), [])

    def test_a_marked_release_without_note_passes(self):
        self.assertEqual(self.report(line("<span>Asks for an action: read its notes</span>")), [])

    def test_an_unmarked_note_fails(self):
        self.assertEqual(self.report(section("")), UNMARKED)

    def test_an_unmarked_release_without_note_fails(self):
        self.assertEqual(self.report(line("")), UNMARKED)

    def test_a_missing_version_fails(self):
        self.assertEqual(self.report(""), UNMARKED)

    def test_a_release_without_the_mark_in_the_data_needs_none(self):
        self.assertEqual(self.report(line(""), breaking=False), [])

    def test_an_english_mark_on_the_spanish_page_fails(self):
        self.assertEqual(self.report(section("<span>Needs action</span>"), site=spanish), SPANISH_UNMARKED)

    def test_a_spanish_mark_on_the_spanish_page_passes(self):
        self.assertEqual(self.report(section("<span>Pide una acción</span>"), site=spanish), [])


if __name__ == "__main__":
    unittest.main()
