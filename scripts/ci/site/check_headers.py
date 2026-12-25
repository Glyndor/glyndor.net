"""The `_headers` file parses, fits the host's limits and sets what the site needs."""

import re
from pathlib import Path

import pages

MAX_RULES = 100
MAX_LINE = 2000
REQUIRED = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin",
    "content-security-policy": "frame-ancestors 'none'; base-uri 'self'; form-action 'none'",
}
DENIED = ("camera", "microphone", "geolocation", "payment", "usb")
# Every header the site enforces: the required ones, Permissions-Policy (checked through DENIED)
# and Cache-Control (checked for /_astro/*). A detach of any of them would remove a value the
# checks have verified, so none may be detached. Strict-Transport-Security is refused outright
# by the file and is not listed: a detach of it would only remove what the site does not set.
ENFORCED = {*REQUIRED, "permissions-policy", "cache-control"}
# Cache-Control directives that keep nothing, which a hashed asset must never carry.
NOT_KEPT = ("no-store", "no-cache", "private")
HEADER_NAME = re.compile(r"[A-Za-z0-9-]+")


def parse(text):
    rules, errors, current = {}, [], None
    # The spelling each header of a rule was first written with, for the findings.
    spellings, pattern, spelled = {}, None, None
    # The first rule that sets each header, for the whole file.
    owners = {}
    for number, line in enumerate(text.splitlines(), 1):
        if len(line) > MAX_LINE:
            errors.append(f"_headers:{number}: line longer than {MAX_LINE} characters")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not line[0].isspace():
            if not stripped.startswith(("/", "https://")):
                errors.append(f"_headers:{number}: not a path pattern")
            pattern = stripped
            current = rules.setdefault(stripped, {})
            spelled = spellings.setdefault(stripped, {})
        elif current is None:
            errors.append(f"_headers:{number}: header before any path pattern")
        elif stripped.startswith("! "):
            # A detach removes a header an earlier rule set on the host; a header
            # the site enforces must never be removed.
            name = stripped[2:].strip()
            if not HEADER_NAME.fullmatch(name):
                errors.append(f"_headers:{number}: not a 'Name: value' line")
            elif name.lower() in ENFORCED:
                errors.append(f"_headers:{number}: detaches {name}")
        else:
            name, separator, value = stripped.partition(":")
            if not separator or not value.strip() or not HEADER_NAME.fullmatch(name):
                errors.append(f"_headers:{number}: not a 'Name: value' line")
            else:
                key = name.lower()
                # The host joins the values of a header that two rules set, with a
                # comma, so the joined value is not the value any browser accepts.
                if key in current:
                    errors.append(f"_headers: {pattern}: {spelled[key]} is set twice")
                spelled.setdefault(key, name)
                if key in owners and owners[key] != pattern:
                    errors.append(f"_headers: {pattern}: {spelled[key]} is also set by {owners[key]}")
                owners.setdefault(key, pattern)
                current[key] = value.strip()
    if len(rules) > MAX_RULES:
        errors.append(f"_headers: {len(rules)} rules, the limit is {MAX_RULES}")
    return rules, errors


def cache_directives(value):
    """The directives of a Cache-Control value, each lower-cased, with no spacing around its "="."""
    return [re.sub(r"\s*=\s*", "=", part.strip().lower()) for part in value.split(",") if part.strip()]


def permissions_members(value):
    """The members of a Permissions-Policy dictionary, as (feature, allowlist) pairs in order.

    Members are separated by the commas that are outside parentheses, and each
    key is the text before its first "=", compared lower-case.
    """
    members, depth, current = [], 0, ""
    for char in value:
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(depth - 1, 0)
        if char == "," and depth == 0:
            members.append(current)
            current = ""
        else:
            current += char
    members.append(current)
    pairs = []
    for member in members:
        feature, _, allowlist = member.partition("=")
        if feature.strip():
            pairs.append((feature.strip().lower(), allowlist.strip()))
    return pairs


def check(dist, built):
    path = Path(dist, "_headers")
    if not path.is_file():
        return ["_headers: missing"]
    text, problem = pages.read_text(Path(dist), path)
    if problem:
        return [f"_headers: {problem}"]
    # A byte order mark at the very start is dropped, as the host does.
    rules, errors = parse(text.removeprefix("\ufeff"))
    everything = rules.get("/*", {})
    for name, value in REQUIRED.items():
        if everything.get(name) != value:
            errors.append(f"_headers: /* must set {name}: {value}")
    for pattern, headers in rules.items():
        if pattern == "/*":
            continue
        for name in headers:
            # The value is not printed: it can be long, and the name says enough.
            if name in REQUIRED and headers[name] != REQUIRED[name]:
                errors.append(f"_headers: {pattern} sets {name} to another value")
    # A rule that sets no Permissions-Policy gets the /* value, which is judged
    # once below; every rule that sets one must deny each feature itself.
    for pattern, headers in {"/*": everything, **rules}.items():
        if pattern != "/*" and "permissions-policy" not in headers:
            continue
        members = permissions_members(headers.get("permissions-policy", ""))
        names = [feature for feature, _ in members]
        # The last value of a repeated key wins in a dictionary, so a repeat is refused outright.
        for feature in dict.fromkeys(name for name in names if names.count(name) > 1):
            errors.append(f"_headers: {pattern} Permissions-Policy names {feature} twice")
        for feature in DENIED:
            allowlists = [allowlist for name, allowlist in members if name == feature]
            if allowlists == ["()"] or len(allowlists) > 1:
                continue
            errors.append(f"_headers: {pattern} Permissions-Policy must deny {feature}=()")
    cache = cache_directives(rules.get("/_astro/*", {}).get("cache-control", ""))
    names = [directive.partition("=")[0] for directive in cache]
    kept = (
        "max-age=31536000" in cache
        and "immutable" in cache
        and names.count("max-age") == 1
        and not set(NOT_KEPT) & set(names)
    )
    if not kept:
        errors.append("_headers: /_astro/* must be cached for a year and immutable")
    if any("strict-transport-security" in headers for headers in rules.values()):
        errors.append("_headers: HSTS is set at the zone, not here")
    return errors
