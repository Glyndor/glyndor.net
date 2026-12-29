"""Each page carries its policy and runs nothing the policy would block."""

import base64
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

import pages
from references import (
    ASCII_SPACES,
    FALLBACKS,
    effective,
    fetch_allowed,
    form_findings,
    forbidden_kind,
    is_data_url,
    is_javascript_url,
    is_stylesheet,
    resource_references,
    served_by_this_site,
)
from inline_scripts import DIGESTS

BANNED = ("'unsafe-inline'", "'unsafe-eval'", "'unsafe-hashes'")
WILDCARDS = {"*"}
# A scheme that reaches the network: a source of it reaches any origin.
NETWORK_SCHEMES = ("http", "https", "ws", "wss")
# A scheme whose content reaches no origin, but which can run or navigate as code.
LOCAL_SCHEMES = ("data", "blob", "filesystem")
# Passive directives: the content is an image, a font or media, not code. Local schemes are allowed
# only here, because the build inlines small images and fonts as data: URLs, which are the page's own bytes.
PASSIVE_DIRECTIVES = ("img-src", "font-src", "media-src")
# Directives, other than the -src family, whose value is a list of sources.
SOURCE_LIST_DIRECTIVES = ("form-action", "base-uri", "frame-ancestors")
# Script types a browser runs or processes; any other type is data.
EXECUTABLE_TYPES = (
    "",
    "module",
    "importmap",
    "speculationrules",
    "application/ecmascript",
    "application/javascript",
    "application/x-ecmascript",
    "application/x-javascript",
    "text/ecmascript",
    "text/javascript",
    "text/javascript1.0",
    "text/javascript1.1",
    "text/javascript1.2",
    "text/javascript1.3",
    "text/javascript1.4",
    "text/javascript1.5",
    "text/jscript",
    "text/livescript",
    "text/x-ecmascript",
    "text/x-javascript",
)
# The attributes that navigate or submit, and the ones only some elements use.
URL_ATTRIBUTES = ("href", "action", "formaction", "xlink:href")
ELEMENT_URLS = {"iframe": "src", "frame": "src", "embed": "src", "object": "data"}
# The attributes that give a script its file: src, and href or xlink:href, which an SVG script reads.
SCRIPT_SOURCES = ("src", "href", "xlink:href")
# The quoted sources a policy may name. Any other quoted word changes what a browser loads, so it is refused.
ACCEPTED_KEYWORDS = ("'self'", "'none'", "'report-sample'")
HASH_SOURCE = re.compile(r"'(?:sha256|sha384|sha512)-[A-Za-z0-9+/_-]+=*'", re.IGNORECASE)
ASCII_WHITESPACE = re.compile(r"[ \t\n\f\r]+")
# The analytics script and its report address. A copy of src/lib/analytics/index.ts on purpose:
# a change is made in both places.
ANALYTICS_ORIGIN = "https://static.cloudflareinsights.com"
ANALYTICS_SCRIPT = f"{ANALYTICS_ORIGIN}/beacon.min.js/vce701823e78c4301a35b7e07294d87301792088814092"
# The digest is the sha512 of the bytes the pinned path serves, in base64.
# To change the version, hash the new file with `openssl dgst -sha512 -binary <file> | openssl base64 -A`
# and load the page: the browser console refuses the script when the digest is wrong.
ANALYTICS_INTEGRITY = "sha512-UKNk8GbxkABxKcXYuLkO16EleLGUkcvJWtpSNmExE0Too3ZaFAxTscNWEc1OdAv5/BikHawapSCaiD2XCmp+Bw=="
ANALYTICS_ENDPOINT = "https://cloudflareinsights.com"
# The site token of the analytics account. A copy of src/lib/analytics/index.ts on purpose.
ANALYTICS_TOKEN = "8280696320e54e7995d869b212fcd8ff"


def pairs(policy):
    """Each directive's name, lower-cased as a browser does, with its values, in order.

    A browser cuts a directive from its value on any ASCII whitespace, not only
    on a space, so a tab must not hide a directive from the check. It strips
    only ASCII whitespace, and it discards a directive whose token carries a
    character outside ASCII, so a token with a non-breaking space is no
    directive at all.
    """
    for part in policy.split(";"):
        stripped = part.strip(ASCII_SPACES)
        if not stripped or not stripped.isascii():
            continue
        tokens = [token for token in ASCII_WHITESPACE.split(stripped) if token]
        if tokens:
            yield tokens[0].lower(), tokens[1:]


def directives(policy):
    """The effective value of each directive: a browser ignores every repeat after the first."""
    parsed = {}
    for name, value in pairs(policy):
        parsed.setdefault(name, value)
    return parsed



def any_host(value):
    """Whether a host source has the host part `*`, which matches every host of its scheme.

    A subdomain wildcard such as `*.example.com` is not any origin: it matches
    only the hosts under that domain, so it is not refused.
    """
    rest = value.split("://", 1)[1] if "://" in value else value
    return re.split(r"[:/?#]", rest, maxsplit=1)[0] == "*"


def takes_sources(name):
    """Whether a directive's value is a source list.

    That is every -src directive, with its -elem and -attr forms (script-src-elem,
    style-src-attr), and the directives that name sources without the suffix.
    """
    return re.search(r"-src(?:-elem|-attr)?$", name) is not None or name in SOURCE_LIST_DIRECTIVES


def allows_any_origin(values):
    """Whether a source list lets a script or a style come from any origin.

    A browser matches a scheme source without regard to case, so "HTTPS:" is
    the same source as "https:".
    """
    for value in values:
        if value in WILDCARDS:
            return True
        if value.endswith(":") and value[:-1].lower() in NETWORK_SCHEMES:
            return True
        if any_host(value):
            return True
    return False


def refused_local_schemes(name, values):
    """The local schemes a directive's source list allows, which its content could use to run.

    A passive directive (PASSIVE_DIRECTIVES) allows them; every other directive refuses them.
    """
    if name in PASSIVE_DIRECTIVES:
        return []
    return [scheme for scheme in LOCAL_SCHEMES if f"{scheme}:" in values]


def origin_findings(page, name, values):
    """The findings for one directive that takes a source list: a network wildcard, or a local scheme."""
    lowered = [value.lower() for value in values]
    if allows_any_origin(lowered):
        return [f"{page.name}: {name} allows any origin"]
    found = refused_local_schemes(name, lowered)
    # script-src keeps the wording "allows any origin" for a local scheme: an existing test pins it.
    if name == "script-src" and found:
        return [f"{page.name}: {name} allows any origin"]
    return [f"{page.name}: {name} allows {scheme}: content" for scheme in found]


def is_scheme_source(value):
    """Whether a source is a bare scheme such as https: or data:, which origin_findings judges."""
    return re.fullmatch(r"[a-z][a-z0-9+.-]*:", value.lower()) is not None


def foreign_host_findings(page, name, values):
    """The host and URL sources a directive names, other than the two analytics addresses.

    This site loads nothing from another host, so every directive that takes sources is held to it.
    The script address is allowed only in script-src and script-src-elem, and the report address only
    in connect-src. A wildcard host and a bare scheme are left to origin_findings.
    """
    allowed = {
        "script-src": ANALYTICS_SCRIPT,
        "script-src-elem": ANALYTICS_SCRIPT,
        "connect-src": ANALYTICS_ENDPOINT,
    }.get(name)
    return [
        f"{page.name}: {name} allows {value}"
        for value in values
        if not value.startswith("'")
        and not is_scheme_source(value)
        and not any_host(value)
        and value != allowed
    ]


def analytics_origin(reference):
    """Whether a reference is on the analytics origin, its scheme and host together."""
    try:
        parts = urlsplit(reference)
    except ValueError:
        return False
    return f"{parts.scheme}://{parts.netloc}".lower() == ANALYTICS_ORIGIN


def script_sources(attrs, svg):
    """The source attributes a script element carries: a browser reads its file from one of them.

    An HTML script reads its file from src alone, as a browser ignores an href on it. An SVG script
    reads href and xlink:href as well.
    """
    names = SCRIPT_SOURCES if svg else ("src",)
    return [name for name in names if name in attrs]


def script_source(attrs, svg):
    """The address a script loads, from its one source attribute; "" when it has none or several."""
    names = script_sources(attrs, svg)
    return attrs[names[0]] if len(names) == 1 else ""


def is_analytics_script(tag, attrs, svg):
    """Whether an element is a script that loads from the analytics origin and runs."""
    return tag == "script" and attrs.get("type") != "application/ld+json" and analytics_origin(script_source(attrs, svg))


def block_text(page, attrs):
    """The text inside the script or style element whose attributes are these."""
    return "".join(text for _, values, text in page.blocks if values is attrs)


def analytics_script_findings(page, attrs, text):
    """The findings for a script on the analytics origin: its path, integrity, crossorigin and text."""
    errors = []
    source = script_source(attrs, page.in_svg(attrs))
    if source != ANALYTICS_SCRIPT:
        # The same path under another spelling, such as an upper-case host or a query, is another address.
        same_path = urlsplit(source).path == urlsplit(ANALYTICS_SCRIPT).path
        errors.append(f"{page.name}: the analytics script has another {'address' if same_path else 'path'}")
    if "integrity" not in attrs:
        errors.append(f"{page.name}: the analytics script has no integrity")
    elif attrs["integrity"] != ANALYTICS_INTEGRITY:
        errors.append(f"{page.name}: the analytics script has another integrity")
    if attrs.get("crossorigin", "").lower() != "anonymous":
        errors.append(f'{page.name}: the analytics script has no crossorigin="anonymous"')
    if attrs.get("data-cf-beacon", "") != json.dumps({"token": ANALYTICS_TOKEN}, separators=(",", ":")):
        errors.append(f"{page.name}: the analytics script carries another token")
    if text:
        errors.append(f"{page.name}: the analytics script holds text")
    return errors


def analytics_policy_findings(page, policy):
    """The findings for a page with the pinned analytics script, when its policy lacks the script or the address."""
    errors = []
    if ANALYTICS_SCRIPT not in effective(policy, "script-elem"):
        errors.append(f"{page.name}: policy does not allow the analytics script")
    if ANALYTICS_ENDPOINT not in effective(policy, "connect"):
        errors.append(f"{page.name}: policy does not allow the analytics report address")
    return errors








def refresh_target(content):
    """The address a meta refresh goes to, after its delay and an optional url=; "" when it names none."""
    match = re.match(
        r"[\t\n\f\r ]*[0-9.]*[\t\n\f\r ]*[;,]?[\t\n\f\r ]*(?:url[\t\n\f\r ]*=[\t\n\f\r ]*)?(.*)",
        content,
        re.IGNORECASE | re.DOTALL,
    )
    return match.group(1).strip(ASCII_SPACES + "'\"")






def resource_findings(page, policy, tag, attrs):
    """The findings for the addresses an element fetches, and for a meta refresh to another address."""
    errors = []
    if tag == "meta" and attrs.get("http-equiv", "").lower() == "refresh":
        target = refresh_target(attrs.get("content", ""))
        if target and not served_by_this_site(target, page.base):
            errors.append(f"{page.name}: meta refresh to {target} is not served by this site")
    if tag == "form" and not attrs.get("action"):
        # A form with no action posts to the page itself, which the host's form-action 'none' blocks too.
        errors += form_findings(page, policy, page.url)
    for reference, kinds in resource_references(tag, attrs):
        if "form-action" in kinds:
            errors += form_findings(page, policy, reference)
            continue
        if is_data_url(reference):
            if not fetch_allowed(page, policy, reference, kinds):
                errors.append(f"{page.name}: {reference} is not served by this site")
            continue
        if not served_by_this_site(reference, page.base):
            errors.append(f"{page.name}: {reference} is not served by this site")
            continue
        kind = forbidden_kind(policy, kinds)
        if kind:
            errors.append(f"{page.name}: {reference} is not allowed by {FALLBACKS[kind][0]}")
    # One element that names the same address twice, as a rel with two relations does, gives one finding.
    return list(dict.fromkeys(errors))


def repeated(policy):
    names = [name for name, _ in pairs(policy)]
    return list(dict.fromkeys(name for index, name in enumerate(names) if name in names[:index]))


def runs(attrs):
    kind = attrs.get("type", "").split(";")[0].strip().lower()
    return kind in EXECUTABLE_TYPES




def digest(text, algorithm="sha256"):
    """The hash source a browser matches an inline block against."""
    encoded = base64.b64encode(hashlib.new(algorithm, text.encode()).digest()).decode()
    return f"'{algorithm}-{encoded}'"


def normal_hash(value):
    """A source with its algorithm name in lower case: CSP3 reads the name without regard to case, the digest exactly."""
    name, dash, digest_part = value.partition("-")
    return name.lower() + dash + digest_part


def digests(text):
    """Every hash source of every algorithm CSP3 allows for this text."""
    return [digest(text, algorithm) for algorithm in ("sha256", "sha384", "sha512")]


def unknown_keyword(value):
    """Whether a quoted source is one the policy may not name; a banned word is reported by BANNED."""
    if not value.startswith("'") or value.lower() in ACCEPTED_KEYWORDS + BANNED:
        return False
    return HASH_SOURCE.fullmatch(value) is None


def check_policy(page):
    found = [
        (index, attrs.get("content", ""), page.in_head[index])
        for index, (tag, attrs) in enumerate(page.tags)
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "content-security-policy"
    ]
    metas = [(index, content) for index, content, placed in found if placed]
    # A browser applies a policy only from head, so a policy anywhere else is not the page's policy.
    misplaced = []
    if len(metas) != len(found):
        misplaced.append(f"{page.name}: a content policy outside <head> is ignored by browsers")
    if len(metas) != 1:
        return None, -1, misplaced + [f"{page.name}: {len(metas)} policies, expected 1"]
    index, content = metas[0]
    policy = directives(content)
    errors = misplaced + [f"{page.name}: policy allows {word}" for word in BANNED if word in content.lower()]
    if not content.isascii():
        errors.append(f"{page.name}: policy carries a character the browser refuses")
    if policy.get("default-src") != ["'self'"]:
        errors.append(f"{page.name}: default-src is not 'self'")
    errors += [f"{page.name}: policy lacks {n}" for n in ("script-src", "style-src") if n not in policy]
    errors += [f"{page.name}: policy repeats {name}" for name in repeated(content)]
    for n in policy:
        if takes_sources(n):
            errors += origin_findings(page, n, policy[n])
            errors += foreign_host_findings(page, n, policy[n])
    errors += [f"{page.name}: policy names {n}, which the site does not use" for n in REPORTING if n in policy]
    # A keyword is judged only where the directive takes a source list: the names of trusted-types are not sources.
    errors += [
        f"{page.name}: policy allows {value}"
        for name, values in policy.items()
        if takes_sources(name)
        for value in values
        if unknown_keyword(value)
    ]
    return policy, index, errors


STYLESHEET = re.compile(r"/_astro/[A-Za-z0-9._-]+\.css")
REPORTING = ("report-uri", "report-to")


def check_page(page, scripts):
    policy, position, errors = check_policy(page)
    errors += [f"{page.name}: {tag} repeats the attribute {name}" for tag, name in page.repeated_attributes]
    # A base element moves where every relative reference of the page resolves;
    # this site uses none, so any base element is a finding.
    if any(tag == "base" for tag, _ in page.tags):
        errors.append(f"{page.name}: carries a <base> element")
    if policy is None:
        return errors
    for index, (tag, attrs) in enumerate(page.tags):
        svg = page.in_svg(attrs)
        errors += [f"{page.name}: {tag} has {name}=" for name in attrs if name.startswith("on") or name == "style"]
        urls = [attrs.get(name, "") for name in URL_ATTRIBUTES]
        if tag in ELEMENT_URLS:
            urls.append(attrs.get(ELEMENT_URLS[tag], ""))
        if any(is_javascript_url(url) for url in urls):
            errors.append(f"{page.name}: javascript: link")
        executable = tag == "script" and attrs.get("type") != "application/ld+json"
        stylesheet = tag == "style" or (tag == "link" and is_stylesheet(attrs))
        if executable and len(script_sources(attrs, svg)) > 1:
            errors.append(f"{page.name}: script has more than one of src, href and xlink:href")
        source = script_source(attrs, svg) if executable else attrs.get("href") if stylesheet else None
        if stylesheet and source and served_by_this_site(source, page.base) and not STYLESHEET.fullmatch(source):
            errors.append(f"{page.name}: stylesheet {source} is not a .css file of _astro")
        if source and not served_by_this_site(source, page.base):
            if is_analytics_script(tag, attrs, svg):
                errors += analytics_script_findings(page, attrs, block_text(page, attrs))
            else:
                errors.append(f"{page.name}: {source} is not served by this site")
        elif source and executable:
            errors.append(f"{page.name}: script {source} is a file of this site; the site ships no script as a file")
        if source:
            kind = "script" if executable else "style" if stylesheet else None
            forbidden = forbidden_kind(policy, (kind,)) if kind else None
            if forbidden:
                errors.append(f"{page.name}: {source} is not allowed by {FALLBACKS[forbidden][0]}")
        errors += resource_findings(page, policy, tag, attrs)
        if (executable or stylesheet) and index < position:
            errors.append(f"{page.name}: {tag} comes before the policy")
    # A browser applies the policy only from its meta on, so a script before it is read by no policy: its text,
    # even when it is data, must carry no raw <, where markup could be placed.
    before = [attrs for index, (tag, attrs) in enumerate(page.tags) if tag == "script" and index < position]
    if any("<" in block_text(page, attrs) for attrs in before):
        errors.append(f"{page.name}: a script before the policy holds a raw <")
    analytics =[attrs for tag, attrs in page.tags if is_analytics_script(tag, attrs, page.in_svg(attrs))]
    if len(analytics) > 1:
        errors.append(f"{page.name}: {len(analytics)} analytics scripts, expected 1")
    if any(script_source(attrs, page.in_svg(attrs)) == ANALYTICS_SCRIPT for attrs in analytics):
        errors += analytics_policy_findings(page, policy)
    opened = sum(1 for tag, _ in page.tags if tag in ("script", "style"))
    if opened != len(page.blocks) or any(tag in ("script", "style") for tag in page.startend):
        errors.append(f"{page.name}: a script or style element is not closed")
    for tag, attrs, text in page.blocks:
        # A script that names a file runs that file, not its text. HTML reads only src, so the text beside an href
        # still runs and keeps its hash check. With no text there is nothing to run, whichever attribute it carries.
        named = script_sources(attrs, page.in_svg(attrs)) or (not text and script_sources(attrs, True))
        if tag == "script" and (not runs(attrs) or named):
            continue
        listed = [normal_hash(value) for value in effective(policy, f"{tag}-elem")]
        if not any(normal_hash(source) in listed for source in digests(text)):
            errors.append(f"{page.name}: inline {tag} without a hash in the policy")
        elif tag == "script" and text and digest(text)[1:-1] not in scripts:
            errors.append(
                f"{page.name}: inline script {digest(text)[1:-1]} is not one of the scripts of the site; "
                "a script of the site changed, and its digest has to be looked at and put in the list"
            )
    return errors


def check(dist, built, scripts=DIGESTS):
    errors = [error for page in built for error in check_page(page, scripts)]
    used = {digest(text)[1:-1] for page in built for tag, attrs, text in page.blocks if tag == "script" and text}
    errors += [
        f"inline_scripts.py: {entry} is used by no page of the site; remove it from the list"
        for entry in sorted(set(scripts) - used)
    ]
    for script in sorted(Path(dist).rglob("*.js")):
        text, problem = pages.read_text(Path(dist), script)
        if problem:
            errors.append(f"{script.name}: {problem}")
            continue
        if "astro:page-load" in text:
            errors.append(f"{script.name}: waits for an event only the client router fires")
    for page in built:
        if any(t == "script" and "astro:page-load" in body for t, _, body in page.blocks):
            errors.append(f"{page.name}: waits for an event only the client router fires")
    return errors
