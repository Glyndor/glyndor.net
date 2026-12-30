"""Each version that src/data/releases.json marks as breaking is marked on the page of changes.

The version sync writes the mark from the notes of the release, so no list is kept here. A version with a written
note says that it needs action; one without a note says to read the notes of its release.
"""

import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[3] / "src" / "data" / "releases.json"
PAGES = {
    "changes/{}.html": ("Needs action", "Asks for an action: read its notes"),
    "es/cambios/{}.html": ("Pide una acción", "Pide una acción: lee sus notas"),
}


def check(dist, built):
    errors = []
    texts = {page.name: page.text for page in built}
    releases = json.loads(DATA.read_text(encoding="utf-8"))
    for program, items in releases.items():
        for name, marks in PAGES.items():
            text = texts.get(name.format(program))
            if text is None:
                continue
            for version in [item["version"] for item in items if item.get("breaking")]:
                anchor = "v" + version.replace(".", "-")
                entry = re.search(rf'<section aria-labelledby="{anchor}".*?</section>', text, re.S) or re.search(
                    rf'<p id="{anchor}".*?</p>', text, re.S
                )
                if entry is None or not any(f">{mark}</span>" in entry.group(0) for mark in marks):
                    errors.append(f"{name.format(program)}: {version} has breaking changes and is not marked")
    return errors
