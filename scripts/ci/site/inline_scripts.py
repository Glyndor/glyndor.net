"""The digests of the inline scripts the site ships, one per line of the list.

A page's own policy carries the digest of every inline script it has, so the policy alone cannot tell the site's
scripts from another one: the digests are pinned here, and a change of a script is a change of this list. The site
ships no JavaScript file, so none is listed; a file of that kind is refused by check_files.
"""

DIGESTS = frozenset(
    {
        "sha256-FiydurwsvtW7oRsi726AZ2gwFtmQPk3npb+c7h2aSDk=",
        "sha256-HfYDgMDPyfDmi0bZ3f3AcD4g1+y1tvgtJ3mm0/nFd8o=",
        "sha256-S2nSdHwXSv+dHac0mGOjbyaWsGjgaWc6eJGJFZYfYvI=",
        "sha256-h/VgqLpGMiZGRP41zPGzODKJDdEZe3zgMF0jeJ/Hv0o=",
    }
)
