"""What a page fetches and submits to: the elements and their kinds, and whether an address is this site's."""

import re
from urllib.parse import urljoin, urlsplit

import pages


# The directive a browser uses for each kind of source, most specific first.
FALLBACKS = {
    "script-elem": ("script-src-elem", "script-src", "default-src"),
    "script-attr": ("script-src-attr", "script-src", "default-src"),
    "script": ("script-src-elem", "script-src", "default-src"),
    "style-elem": ("style-src-elem", "style-src", "default-src"),
    "style-attr": ("style-src-attr", "style-src", "default-src"),
    "style": ("style-src-elem", "style-src", "default-src"),
    "connect": ("connect-src", "default-src"),
    "image": ("img-src", "default-src"),
    "font": ("font-src", "default-src"),
    "media": ("media-src", "default-src"),
    "frame": ("frame-src", "child-src", "default-src"),
    "object": ("object-src", "default-src"),
    "manifest": ("manifest-src", "default-src"),
    "worker": ("worker-src", "child-src", "script-src", "default-src"),
    "default": ("default-src",),
}

# The elements that fetch a resource: the attribute that names it, and the kinds of resource a policy must allow.
RESOURCE_ELEMENTS = {
    "img": ("src", ("image",)),
    "source": ("src", ("image", "media")),
    "video": ("src", ("media",)),
    "audio": ("src", ("media",)),
    "track": ("src", ("media",)),
    "iframe": ("src", ("frame",)),
    "frame": ("src", ("frame",)),
    "object": ("data", ("object",)),
    "embed": ("src", ("object",)),
}

# The link relations that fetch a resource or open a connection, and the kinds they need.
RESOURCE_RELATIONS = {
    "manifest": ("manifest",),
    "preconnect": ("default",),
    "dns-prefetch": ("default",),
    "icon": ("image",),
    "apple-touch-startup-image": ("image",),
    "prerender": ("default",),
}

# The relations that fetch the resource their as attribute names, and the kind each as value stands for.
# An as value that is not listed, or no as at all, is the default kind.
PRELOAD_RELATIONS = ("preload", "modulepreload")

PRELOAD_KINDS = {
    "audio": "media",
    "video": "media",
    "track": "media",
    "font": "font",
    "image": "image",
    "script": "script",
    "style": "style",
    "fetch": "connect",
    "frame": "frame",
    "object": "object",
    "embed": "object",
    "manifest": "manifest",
    "worker": "worker",
    "sharedworker": "worker",
}

CONTROL = "".join(chr(code) for code in range(0x21))

ASCII_SPACES = " \t\n\f\r"

def effective(policy, kind):
    """The source list a browser checks for one kind of element or attribute (CSP3 fallback)."""
    for name in FALLBACKS[kind]:
        if name in policy:
            return policy[name]
    return []

def names_site_host(reference):
    """Whether an absolute reference names this site's host, the first thing after its slashes.

    A browser skips every slash after the scheme of an http or https reference. The host is
    compared exactly: a port, a user or a trailing dot makes it another host.
    """
    if ":" not in reference:
        return False
    authority = re.split(r"[/?#]", reference.split(":", 1)[1].lstrip("/"), maxsplit=1)[0]
    return authority.lower() == pages.SITE_HOST

def served_by_this_site(reference, base):
    """Whether a reference points at a file this site serves.

    A browser drops tabs and line breaks from a URL, trims spaces and controls at
    both ends, and reads a backslash as a slash. After that, a reference that
    starts with two slashes names a host, so it is never this site's. An absolute
    reference is this site's only over https, for this host: an http address is
    another origin on an https page, which the browser blocks as mixed content.
    A relative reference is resolved against the folder of the page, and it is this site
    when the result stays on the site's host.
    """
    cleaned = cleaned_reference(reference)
    if cleaned.startswith("//"):
        return False
    try:
        parts = urlsplit(cleaned)
        if parts.scheme:
            return parts.scheme == "https" and names_site_host(cleaned)
        return urlsplit(urljoin(pages.SITE + base, cleaned)).netloc == pages.SITE_HOST
    except ValueError:
        # A reference that does not parse, such as a broken IPv6 host, is not this site.
        return False

def cleaned_reference(reference):
    """A reference as a browser reads it: no tabs or line breaks, no controls at its ends, backslashes as slashes."""
    return re.sub(r"[\t\n\r]", "", reference).strip(CONTROL).replace("\\", "/")

def is_data_url(reference):
    try:
        return urlsplit(cleaned_reference(reference)).scheme == "data"
    except ValueError:
        return False

def fetch_allowed(page, policy, reference, kinds):
    """Whether an element may fetch a reference: a data: URL only where the policy allows data for that kind."""
    if is_data_url(reference):
        return any("data:" in [value.lower() for value in effective(policy, kind)] for kind in kinds)
    return served_by_this_site(reference, page.base)


def forbidden_kind(policy, kinds):
    """The kind whose directive allows nothing ('none'), which forbids the kind outright.

    An element that can be two kinds at once, such as a source, is forbidden only when every one
    of its kinds is: a browser reads it as the kind its parent asks for.
    """
    if all([value.lower() for value in effective(policy, kind)] == ["'none'"] for kind in kinds):
        return kinds[0]
    return None

def srcset_urls(value):
    """The URL of each candidate in a srcset, read as a browser reads it: a data: URL keeps its commas."""
    urls = []
    index = 0
    while index < len(value):
        while index < len(value) and (value[index] in ASCII_SPACES or value[index] == ","):
            index += 1
        start = index
        while index < len(value) and value[index] not in ASCII_SPACES:
            index += 1
        url = value[start:index]
        if url.endswith(","):
            url = url.rstrip(",")
        else:
            # The descriptors run to the next comma that is outside parentheses.
            depth = 0
            while index < len(value):
                char = value[index]
                index += 1
                if char == "(":
                    depth += 1
                elif char == ")" and depth:
                    depth -= 1
                elif char == "," and not depth:
                    break
        if url:
            urls.append(url)
    return urls

def form_action_allows_site(values):
    """Whether a form-action list lets a form submit to this site: 'self', its origin, or the https: scheme."""
    return any(value.lower() in ("'self'", "https:", pages.SITE.lower()) for value in values)

# The form-action of the policy the host sends on every page (public/_headers).
# A copy on purpose: a change is made in both places.
HEADER_FORM_ACTION = "'none'"


def form_findings(page, policy, reference):
    """The findings for the address a form or a button submits to.

    A browser holds a form to form-action only where the policy has that directive, so a policy without
    it restrains no form. Every submission goes to this site's hosts, whatever the policy says. The host
    also sends a form-action on every page, which the browser applies with the page's own policy.
    """
    if not served_by_this_site(reference, page.base):
        return [f"{page.name}: {reference} is not served by this site"]
    if "form-action" in policy and not form_action_allows_site(policy["form-action"]):
        return [f"{page.name}: form-action does not allow {reference}"]
    if HEADER_FORM_ACTION == "'none'":
        return [f"{page.name}: a form cannot submit: the host sends form-action 'none'"]
    return []

def submit_address(value):
    """The address a form or a button submits to; a javascript: one is a javascript link, which check_page reports."""
    return None if is_javascript_url(value or "") else value

def resource_references(tag, attrs):
    """The references an element fetches, each with the kinds of resource a policy must allow for it."""
    references = []
    if tag == "input" and attrs.get("type", "").lower() == "image":
        references.append((attrs.get("src"), ("image",)))
        references += [(url, ("image",)) for url in srcset_urls(attrs.get("srcset", ""))]
    if tag in ("image", "use"):
        references += [(attrs.get(name), ("image",)) for name in ("href", "xlink:href")]
    if tag in RESOURCE_ELEMENTS:
        name, kinds = RESOURCE_ELEMENTS[tag]
        references.append((attrs.get(name), kinds))
    if tag in ("img", "source") and attrs.get("srcset"):
        references += [(url, ("image",)) for url in srcset_urls(attrs["srcset"])]
    if tag == "video" and attrs.get("poster"):
        references.append((attrs["poster"], ("image",)))
    # A form submits to its action, and a button or an input to its formaction.
    if tag == "form":
        references.append((submit_address(attrs.get("action")), ("form-action",)))
    if tag in ("button", "input"):
        references.append((submit_address(attrs.get("formaction")), ("form-action",)))
    # A stylesheet link is checked by check_page, so it is not reported twice here.
    if tag == "link" and not is_stylesheet(attrs):
        references += [(url, ("image",)) for url in srcset_urls(attrs.get("imagesrcset", ""))]
        for relation in re.split(r"[\t\n\f\r ]+", attrs.get("rel", "").lower()):
            if relation in PRELOAD_RELATIONS:
                kind = PRELOAD_KINDS.get(attrs.get("as", "").lower(), "default")
                references.append((attrs.get("href"), (kind,)))
            elif relation == "prefetch":
                # A prefetch request is governed by default-src, whatever its as attribute names.
                references.append((attrs.get("href"), ("default",)))
            elif relation in RESOURCE_RELATIONS:
                references.append((attrs.get("href"), RESOURCE_RELATIONS[relation]))
            elif "icon" in relation.split("-"):
                references.append((attrs.get("href"), ("image",)))
    return [(reference, kinds) for reference, kinds in references if reference]

def is_stylesheet(attrs):
    return "stylesheet" in re.split(r"[\t\n\f\r ]+", attrs.get("rel", "").lower())

def is_javascript_url(value):
    cleaned = value.replace("\t", "").replace("\n", "").replace("\r", "")
    return cleaned.lstrip(CONTROL).lower().startswith("javascript:")
