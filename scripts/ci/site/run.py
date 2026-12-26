"""Run every check over a built site: python3 -I -B scripts/ci/site/run.py dist [public]"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_csp
import check_files
import check_headers
import check_links
import check_markup
import check_redirects
import check_retired
import check_security
import check_seo
import check_structure
import pages

PUBLIC = Path(__file__).resolve().parents[3] / "public"
CHECKS = (
    check_markup,
    check_links,
    check_structure,
    check_seo,
    check_headers,
    check_redirects,
    check_retired,
    check_security,
    check_csp,
)


def run(dist, public=PUBLIC):
    try:
        built = pages.load(dist)
    except Exception as exception:
        return [f"pages: could not load ({type(exception).__name__})"]
    if not built and not any(Path(dist).rglob("*.html")):
        return [f"{dist}: no built pages"]
    errors = _guarded(check_files, dist, built, public)
    for module in CHECKS:
        errors.extend(_guarded(module, dist, built))
    return errors


def _guarded(module, *arguments):
    # A check that cannot run is one finding; the other checks still run.
    try:
        return module.check(*arguments)
    except Exception as exception:
        return [f"{module.__name__}: could not run: {type(exception).__name__}"]


def main(arguments):
    dist = arguments[0] if arguments else "dist"
    public = Path(arguments[1]) if len(arguments) > 1 else PUBLIC
    errors = run(dist, public)
    for error in errors:
        print(error)
    print(f"site checks: {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
