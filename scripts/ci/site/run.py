"""Run every check over a built site: python3 -I -B scripts/ci/site/run.py dist"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_csp
import check_headers
import check_links
import check_markup
import check_redirects
import check_retired
import check_seo
import check_special
import check_structure
import pages

CHECKS = (
    check_markup,
    check_links,
    check_structure,
    check_seo,
    check_special,
    check_headers,
    check_redirects,
    check_retired,
    check_csp,
)


def run(dist):
    try:
        built = pages.load(dist)
    except Exception as exception:
        return [f"pages: could not load ({type(exception).__name__})"]
    if not built and not any(Path(dist).rglob("*.html")):
        return [f"{dist}: no built pages"]
    errors = []
    for module in CHECKS:
        # A check that cannot run is one finding; the other checks still run.
        try:
            errors.extend(module.check(dist, built))
        except Exception as exception:
            errors.append(f"{module.__name__}: could not run: {type(exception).__name__}")
    return errors


def main(arguments):
    errors = run(arguments[0] if arguments else "dist")
    for error in errors:
        print(error)
    print(f"site checks: {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
