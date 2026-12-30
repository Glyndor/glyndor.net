"""What a browser paints or scrolls wrongly and that can be read from the built files.

A screen-reader-only element is taken out of the flow. Unless an element between it and the box that scrolls is
positioned, it is placed against the page, which then grows past the window and scrolls on its own. A box that
moves as it enters leaves a link that points inside it short of its target. The font draws pairs such as two
hyphens as one long dash unless ligatures are off. Titles separate their parts with " | ".
"""

import re
from html.parser import HTMLParser
from pathlib import Path

HIDDEN = re.compile(r"(?:^|:)sr-only$")
POSITIONED = frozenset({"relative", "absolute", "fixed", "sticky"})
SCROLLS = re.compile(r"(?:^|:)overflow(?:-[xy])?-(?:auto|scroll|hidden)$")
ENTERS = frozenset({"rise", "stream", "reveal"})
VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())
LIGATURES = re.compile(r"font-variant-ligatures\s*:\s*([a-z-]+)")
FADE = re.compile(r":has\(\[id\]\)[^{}]*\{[^{}]*animation-name\s*:\s*fade\b")
TITLE = re.compile(r"<title>([^<]*)</title>")
COPY_BUTTON = re.compile(r"\sdata-copy(?=[\s=>/])")


class _Boxes(HTMLParser):
    """Walks a page with the classes and id of every element still open."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.open = []
        self.escaped = []
        self.moved = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = frozenset((values.get("class") or "").split())
        self._hidden(tag, classes)
        if "id" in values and any(ENTERS & outer for outer in [classes] + [box for _, box in self.open]):
            self.moved.append(values["id"])
        if tag not in VOID:
            self.open.append((tag, classes))

    def handle_endtag(self, tag):
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index][0] == tag:
                del self.open[index:]
                return

    def _hidden(self, tag, classes):
        if not any(HIDDEN.search(name) for name in classes):
            return
        for _, box in reversed(self.open):
            if box & POSITIONED:
                return
            if any(SCROLLS.search(name) for name in box) or "table-scroll" in box:
                self.escaped.append(tag)
                return


def check(dist, built):
    errors = []
    styles = "".join(path.read_text(encoding="utf-8") for path in sorted(Path(dist).rglob("*.css")))
    values = set(LIGATURES.findall(styles))
    if values != {"none"}:
        errors.append(f"styles: font-variant-ligatures must be none everywhere, found {sorted(values) or 'nothing'}")
    for page in built:
        boxes = _Boxes()
        boxes.feed(page.text)
        boxes.close()
        for tag in dict.fromkeys(boxes.escaped):
            errors.append(f"{page.name}: sr-only <{tag}> leaves its scroll box; position that box")
        if boxes.moved and not FADE.search(styles):
            errors.append(f"{page.name}: #{boxes.moved[0]} sits in a box that moves as it enters, and no rule stops it")
        if any("—" in title for title in TITLE.findall(page.text)):
            errors.append(f"{page.name}: title holds an em dash; separate its parts with a vertical bar")
        if COPY_BUTTON.search(page.text) and not any(
            tag == "script" and "[data-copy]" in text for tag, _, text in page.blocks
        ):
            errors.append(f"{page.name}: a copy button carries no copy script")
    for feed in sorted(Path(dist).rglob("*.xml")):
        titles = re.findall(r"<title>(.*?)</title>", feed.read_text(encoding="utf-8"), re.S)
        if any("—" in title for title in titles):
            errors.append(f"{feed.relative_to(dist).as_posix()}: a title holds an em dash")
    return errors
