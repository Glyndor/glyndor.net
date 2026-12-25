"""Each page carries its policy and runs nothing the policy would block."""

import base64
import hashlib
import re
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pages

BANNED = ("'unsafe-inline'", "'unsafe-eval'", "'unsafe-hashes'")
WILDCARDS = {"*"}
# A scheme that reaches the network: a source of it reaches any origin.
NETWORK_SCHEMES = ("http", "https", "ws", "wss")
# A scheme whose content reaches no origin, but which can run or navigate as code.
LOCAL_SCHEMES = ("data", "blob", "filesystem")
# Passive directives: the content is an image, a font or media, not code. Local schemes are allowed
# only here, because the build inlines small images and fonts as data: URLs, which are the page's own bytes.
PASSIVE_DIRECTIVES = ("img-src", "font-src", "media-src")
# The directive a browser uses for each kind of source, most specific first.
FALLBACKS = {
    "script-elem": ("script-src-elem", "script-src", "default-src"),
    "script-attr": ("script-src-attr", "script-src", "default-src"),
    "style-elem": ("style-src-elem", "style-src", "default-src"),
    "style-attr": ("style-src-attr", "style-src", "default-src"),
}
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
CONTROL = "".join(chr(code) for code in range(0x21))
ASCII_WHITESPACE = re.compile(r"[ \t\n\f\r]+")
ASCII_SPACES = " \t\n\f\r"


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


def effective(policy, kind):
    """The source list a browser checks for one kind of element or attribute (CSP3 fallback)."""
    for name in FALLBACKS[kind]:
        if name in policy:
            return policy[name]
    return []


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


def served_by_this_site(reference, base):
    """Whether a reference points at a file this site serves.

    A reference with a scheme or a host is another origin. A relative
    reference is resolved against the folder of the page, and it is this
    site when the result stays on the site's host.
    """
    # A browser drops tabs and line breaks from a URL and reads a backslash as a slash.
    cleaned = re.sub(r"[\t\n\r]", "", reference).strip(CONTROL).replace("\\", "/")
    try:
        parts = urlsplit(cleaned)
        if parts.scheme or parts.netloc:
            return False
        return urlsplit(urljoin(pages.SITE + base, cleaned)).netloc == pages.SITE_HOST
    except ValueError:
        # A reference that does not parse, such as a broken IPv6 host, is not this site.
        return False


def repeated(policy):
    names = [name for name, _ in pairs(policy)]
    return list(dict.fromkeys(name for index, name in enumerate(names) if name in names[:index]))


def runs(attrs):
    kind = attrs.get("type", "").split(";")[0].strip().lower()
    return kind in EXECUTABLE_TYPES


def is_stylesheet(attrs):
    return "stylesheet" in re.split(r"[\t\n\f\r ]+", attrs.get("rel", "").lower())


def is_javascript_url(value):
    cleaned = value.replace("\t", "").replace("\n", "").replace("\r", "")
    return cleaned.lstrip(CONTROL).lower().startswith("javascript:")


def digest(text, algorithm="sha256"):
    """The hash source a browser matches an inline block against."""
    encoded = base64.b64encode(hashlib.new(algorithm, text.encode()).digest()).decode()
    return f"'{algorithm}-{encoded}'"


def digests(text):
    """Every hash source of every algorithm CSP3 allows for this text."""
    return [digest(text, algorithm) for algorithm in ("sha256", "sha384", "sha512")]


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
    return policy, index, errors


def check_page(page):
    policy, position, errors = check_policy(page)
    errors += [f"{page.name}: {tag} repeats the attribute {name}" for tag, name in page.repeated_attributes]
    # A base element moves where every relative reference of the page resolves;
    # this site uses none, so any base element is a finding.
    if any(tag == "base" for tag, _ in page.tags):
        errors.append(f"{page.name}: carries a <base> element")
    if policy is None:
        return errors
    for index, (tag, attrs) in enumerate(page.tags):
        errors += [f"{page.name}: {tag} has {name}=" for name in attrs if name.startswith("on") or name == "style"]
        urls = [attrs.get(name, "") for name in URL_ATTRIBUTES]
        if tag in ELEMENT_URLS:
            urls.append(attrs.get(ELEMENT_URLS[tag], ""))
        if any(is_javascript_url(url) for url in urls):
            errors.append(f"{page.name}: javascript: link")
        executable = tag == "script" and attrs.get("type") != "application/ld+json"
        stylesheet = tag == "style" or (tag == "link" and is_stylesheet(attrs))
        source = attrs.get("src") if executable else attrs.get("href") if stylesheet else None
        if source and not served_by_this_site(source, page.base):
            errors.append(f"{page.name}: {source} is not served by this site")
        if (executable or stylesheet) and index < position:
            errors.append(f"{page.name}: {tag} comes before the policy")
    opened = sum(1 for tag, _ in page.tags if tag in ("script", "style"))
    if opened != len(page.blocks) or any(tag in ("script", "style") for tag in page.startend):
        errors.append(f"{page.name}: a script or style element is not closed")
    for tag, attrs, text in page.blocks:
        if tag == "script" and (not runs(attrs) or "src" in attrs):
            continue
        if not any(source in effective(policy, f"{tag}-elem") for source in digests(text)):
            errors.append(f"{page.name}: inline {tag} without a hash in the policy")
    return errors


def check(dist, built):
    errors = [error for page in built for error in check_page(page)]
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
