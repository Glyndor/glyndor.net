"""The digests of the inline scripts the site ships, one per line of the list.

A page's own policy carries the digest of every inline script it has, so the policy alone cannot tell the site's
scripts from another one: the digests are pinned here, and a change of a script is a change of this list. The site
ships no JavaScript file, so none is listed; a file of that kind is refused by check_files.
"""

DIGESTS = frozenset(
    {
        "sha256-FiydurwsvtW7oRsi726AZ2gwFtmQPk3npb+c7h2aSDk=",
        "sha256-l5MzpFx8Uyx4bug6GI0DG3Z/zOYE6hWqrwGNYVkGfyQ=",
        "sha256-h/VgqLpGMiZGRP41zPGzODKJDdEZe3zgMF0jeJ/Hv0o=",
        "sha256-pXW7XLQB0dP5yzrTCLJW1ZWzrl3rybSlzXElA6I0tj0=",
        # The install page: opens the channel named by the hash (src/components/pages/install/open-from-hash.ts).
        "sha256-9HuxTyIQyUDy8PVdCM70RkA9r+goX60P+8gCSix5XJ8=",
    }
)
