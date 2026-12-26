"""The names the deploy reads by themselves, and no link: only the ones the build writes today may sit at the root.

A name at the root that starts with _ or . must be one of FOLDERS or FILES, of the kind the build writes it as, and
each one is read by a check of its own. To allow another one, add it here in the change that adds the check that
reads it.
"""

from pathlib import Path

# The special names the build writes today, by kind: _astro (the assets of the pages) and .well-known (read here:
# only the files of WELL_KNOWN may be in it) are folders; _headers and _redirects, read by check_headers and
# check_redirects, are regular files.
FOLDERS = frozenset({"_astro", ".well-known"})
FILES = frozenset({"_headers", "_redirects"})
WELL_KNOWN = frozenset({"security.txt"})


def check(dist, built):
    root = Path(dist)
    errors = []
    for entry in sorted(root.iterdir()):
        name = entry.name
        if name[:1] not in ("_", "."):
            continue
        if name in FOLDERS:
            if not entry.is_dir() or entry.is_symlink():
                errors.append(f"{name}: is not a folder of the deploy")
        elif name in FILES:
            if not entry.is_file() or entry.is_symlink():
                errors.append(f"{name}: is not a file of the deploy")
        else:
            errors.append(f"{name}: not a special file of the deploy")
    well_known = root / ".well-known"
    if well_known.is_dir() and not well_known.is_symlink():
        for entry in sorted(well_known.iterdir()):
            if entry.name not in WELL_KNOWN or not entry.is_file() or entry.is_symlink():
                errors.append(f".well-known/{entry.name}: not a file of the deploy")
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            errors.append(f"{path.relative_to(root).as_posix()}: is a link, which is not allowed")
    return errors
