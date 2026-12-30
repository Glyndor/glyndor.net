"""A peer marker stays alone among its siblings.

Tailwind's peer-* classes compile to the general sibling selector, so a marked element styles every
later sibling of its parent, not only the one next to it. Two siblings with the same marker therefore
show a state on each other's labels: a radio group looks as if more than one option were chosen.
"""

from html.parser import HTMLParser

VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())


class _Siblings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open = [("", set())]
        self.repeated = []

    def handle_starttag(self, tag, attrs):
        seen = self.open[-1][1]
        for token in (dict(attrs).get("class") or "").split():
            if token == "peer" or token.startswith("peer/"):
                if token in seen:
                    self.repeated.append(token)
                seen.add(token)
        if tag not in VOID:
            self.open.append((tag, set()))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.open.pop()

    def handle_endtag(self, tag):
        for depth in range(len(self.open) - 1, 0, -1):
            if self.open[depth][0] == tag:
                del self.open[depth:]
                return


def check(dist, built):
    errors = []
    for page in built:
        parser = _Siblings()
        parser.feed(page.text)
        parser.close()
        errors.extend(
            f'{page.name}: two siblings carry the marker "{token}"; wrap each with what it styles'
            for token in dict.fromkeys(parser.repeated)
        )
    return errors
