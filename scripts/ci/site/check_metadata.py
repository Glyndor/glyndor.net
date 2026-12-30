"""Every built page has one title of at most 60 characters and one description of 50 to 160 characters.

Titles and descriptions are decoded from HTML entities once before their length and uniqueness are judged. Within one
language, no two pages share a title or a description. Pages in different languages may share one, since the same name
in English and Spanish is the same page in two languages.
"""

import html
import re

TITLE_MAX = 60
DESCRIPTION_MIN = 50
DESCRIPTION_MAX = 160
TITLE = re.compile(r"<title>([^<]*)</title>")
META = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
DESCRIPTION_NAME = re.compile(r"""(?<![\w-])name=(["'])description\1""", re.IGNORECASE)
CONTENT = re.compile(r"""(?<![\w-])content=(["'])(.*?)\1""", re.IGNORECASE | re.DOTALL)


def _language(page):
    tags = page.find("html")
    return tags[0].get("lang", "") if tags else ""


def _titles(page):
    return [html.unescape(text) for text in TITLE.findall(page.text)]


def _descriptions(page):
    # Read from the raw tags: the parser already decodes attribute values, and decoding them again would be a second pass.
    values = []
    for tag in META.findall(page.text):
        if DESCRIPTION_NAME.search(tag):
            found = CONTENT.search(tag)
            values.append(html.unescape(found.group(2) if found else ""))
    return values


def check(dist, built):
    errors = []
    seen = {}
    for page in built:
        language = _language(page)
        titles = _titles(page)
        descriptions = _descriptions(page)
        if len(titles) != 1:
            errors.append(f"{page.name}: has {len(titles)} <title> elements, must have one")
        if len(descriptions) != 1:
            errors.append(f'{page.name}: has {len(descriptions)} meta name="description", must have one')
        for kind, values in (("title", titles), ("description", descriptions)):
            for value in values:
                length = len(value)
                if kind == "title" and length > TITLE_MAX:
                    errors.append(f"{page.name}: title is {length} characters, at most {TITLE_MAX}")
                if kind == "description" and not DESCRIPTION_MIN <= length <= DESCRIPTION_MAX:
                    errors.append(
                        f"{page.name}: description is {length} characters, must be {DESCRIPTION_MIN} to {DESCRIPTION_MAX}"
                    )
                key = (language, kind, value)
                if key in seen:
                    errors.append(f"{page.name}: {kind} repeats {seen[key]} in language {language or 'none'}")
                else:
                    seen[key] = page.name
    return errors
