"""The list pages of the blog, which the two languages may have different numbers of.

A later page or a topic page may have no page of the same number in the other language. It then names no alternate
for that language: only itself, and itself as x-default.
"""

import re

LIST_PAGE = re.compile(r"(?:/blog/page|/es/blog/pagina)/(\d+)|(?:/blog/topic|/es/blog/tema)/([a-z0-9-]+)(?:/(\d+))?")
PAGE = {"en": "/blog/page", "es": "/es/blog/pagina"}
TOPIC = {"en": "/blog/topic", "es": "/es/blog/tema"}


def counterpart(url, language):
    """The address the later or topic page at `url` has in `language`, built or not; None for any other page."""
    found = LIST_PAGE.fullmatch(url)
    if not found:
        return None
    number, topic, topic_number = found.groups()
    if number:
        return f"{PAGE[language]}/{number}"
    first = f"{TOPIC[language]}/{topic}"
    return f"{first}/{topic_number}" if topic_number else first
