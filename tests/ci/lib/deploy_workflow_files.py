"""The files the deploy workflow policy reads: the YAML and JSON loaders, the wrangler configuration,
the deploy tool's manifest and lockfile, the package-manager files, and the files under .github/.
Every file is read as UTF-8; a file that is not is refused with a message, never a traceback.
"""

import json
import os
import re

import yaml
from yaml.composer import ComposerError
from yaml.events import AliasEvent
from yaml.nodes import ScalarNode

SECRET_NAME = "glyndor_cf_deploy_token"
DEPLOY_FILE = os.path.join("workflows", "deploy.yml")
# Nothing under .github/ may name the approval command or the approved form. A substring check: it stops
# a file that names them, not one that builds them at run time or a change to this check (the diff review does).
APPROVAL_MARKS = ("--approve", "deploy-workflow.approved.json", "deploy_workflow_rules")
# The secrets other files may name, as secrets.<NAME> exactly: GITHUB_TOKEN is the token GitHub gives
# every run (no file uses it today; it is the name a workflow may use); GLYNDOR_NET_BOT_PRIVATE_KEY is
# the app key that version-bump.yml passes to its token action. The deploy secret is never on this list.
ALLOWED_SECRET_USE = re.compile(r"\bsecrets\.(GITHUB_TOKEN|GLYNDOR_NET_BOT_PRIVATE_KEY)\b")
# The dotenv and dev-vars files wrangler reads in a development run, in the configuration's folder.
DOTENV_EXACT = (".env", ".dev.vars")
DOTENV_PREFIXES = (".env.", ".dev.vars.")
# Configuration files that wrangler or the package manager would read besides the ones in use.
WRANGLER_ALTERNATIVES = ("wrangler.json", "wrangler.toml", os.path.join(".wrangler", "deploy", "config.json"))
DEPLOY_ALTERNATIVES = ("wrangler.json", "wrangler.toml")
PACKAGE_MANAGER_FILES = ("bunfig.toml", ".npmrc")
# The only fields of the deploy manifest, and the exact version of a dependency (no range, tag, path,
# URL, git or npm: alias).
MANIFEST_FIELDS = {"name", "private", "packageManager", "devDependencies"}
EXACT_VERSION = re.compile(r"\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?")
INTEGRITY = re.compile(r"sha(512|384|256|1)-[A-Za-z0-9+/]+={0,2}")
CORE_BOOL = re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$")
JSONC_TOKEN = re.compile(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', re.DOTALL)


class StrictLoader(yaml.SafeLoader):
    """The loader of the workflow, as GitHub reads it. Booleans are only true and false (YAML 1.2 core
    schema), so the key `on` stays the text on. Refused: an anchor, an alias, an explicit tag, a merge
    key, and two keys that load as the same value."""

    def compose_node(self, parent, index):
        if self.check_event(AliasEvent):
            raise ComposerError(None, None, "an alias (*name) is not allowed", self.peek_event().start_mark)
        event = self.peek_event()
        if event.anchor is not None:
            raise ComposerError(None, None, "an anchor (&name) is not allowed", event.start_mark)
        if getattr(event, "tag", None) is not None:
            raise ComposerError(None, None, f"an explicit tag ({event.tag}) is not allowed", event.start_mark)
        return super().compose_node(parent, index)

    def compose_mapping_node(self, anchor):
        node = super().compose_mapping_node(anchor)
        seen = set()
        for key, _ in node.value:
            if not isinstance(key, ScalarNode):
                raise ComposerError(None, None, "a key that is not a plain scalar is not allowed", key.start_mark)
            if key.tag == "tag:yaml.org,2002:merge":
                raise ComposerError(None, None, "a merge key (<<) is not allowed", key.start_mark)
            value = self.construct_object(key, deep=True)
            if value in seen:
                raise ComposerError(None, None, f"a duplicate key is not allowed: {key.value}", key.start_mark)
            seen.add(value)
        return node


StrictLoader.yaml_implicit_resolvers = {
    first: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:bool"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
StrictLoader.add_implicit_resolver("tag:yaml.org,2002:bool", CORE_BOOL, list("tTfF"))


def load(text):
    """The text as the strict loader reads it; raises yaml.YAMLError on a refused shape."""
    loader = StrictLoader(text)
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()


def one_line(error):
    return " ".join(str(error).split())


def read(path):
    """The text of a file, read as UTF-8; a file that is not raises ValueError with a message."""
    with open(path, "rb") as handle:
        data = handle.read()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"{os.path.basename(path)} is not UTF-8 text") from None


def unique_keys(pairs):
    keys = [key for key, _ in pairs]
    if len(set(keys)) != len(keys):
        raise ValueError("a key occurs twice")
    return dict(pairs)


def refuse(message):
    raise ValueError(message)


def load_json(text):
    return json.loads(text, object_pairs_hook=unique_keys, parse_constant=lambda name: refuse(f"{name} is not JSON"))


def strip_comments(text):
    """The JSONC text without comments; a string is kept whole, so a marker inside it is text.
    An unfinished comment or string is left in place and fails the JSON parse."""
    return JSONC_TOKEN.sub(lambda match: match.group(1) or ("" if match.group(0).startswith("//") else " "), text)


def nested_keys(value, keys):
    """Every key of a document, at any depth, that is one of keys."""
    children = list(value.values()) if isinstance(value, dict) else value if isinstance(value, list) else []
    own = [key for key in value if key in keys] if isinstance(value, dict) else []
    return own + [hit for child in children for hit in nested_keys(child, keys)]


def other_secret_use(text):
    """Whether text uses the word secrets, in any letter case, once the allowed names are removed."""
    return re.search("secrets", ALLOWED_SECRET_USE.sub("", text), re.IGNORECASE) is not None


def texts(value):
    """Every key and every string of a loaded document."""
    if isinstance(value, dict):
        return [text for key, child in value.items() for text in ([key] if isinstance(key, str) else []) + texts(child)]
    if isinstance(value, list):
        return [text for child in value for text in texts(child)]
    return [value] if isinstance(value, str) else []


def config_problems(config):
    """wrangler.jsonc: readable JSONC, and no build command or script that wrangler would run with the token."""
    problems = []
    try:
        document = load_json(strip_comments(read(config).removeprefix("\ufeff")))
    except ValueError as error:
        return [f"wrangler.jsonc cannot be read as JSONC: {one_line(error)}"]
    if nested_keys(document, {"build", "main"}):
        problems.append("wrangler.jsonc has a build command or a script, which wrangler would run with the token")
    return problems


def tree_problems(root, deploy):
    """Files that would change what wrangler and the package manager read: next to the configuration in
    use, and in the deploy folder."""
    problems = []
    for rel in WRANGLER_ALTERNATIVES:
        if os.path.exists(os.path.join(root, rel)):
            problems.append(f"another wrangler configuration is in the tree: {rel}")
    for rel in PACKAGE_MANAGER_FILES:
        if os.path.exists(os.path.join(root, rel)):
            problems.append(f"a package-manager configuration is in the tree: {rel}")
    for rel in DEPLOY_ALTERNATIVES:
        if os.path.exists(os.path.join(deploy, rel)):
            problems.append(f"another wrangler configuration is in the tree: deploy/{rel}")
    for rel in PACKAGE_MANAGER_FILES:
        if os.path.exists(os.path.join(deploy, rel)):
            problems.append(f"a package-manager configuration is in the tree: deploy/{rel}")
    for name in dotenv_files(root):
        problems.append(f"a dotenv or dev-vars file is in the tree: {name}")
    for name in dotenv_files(deploy):
        problems.append(f"a dotenv or dev-vars file is in the tree: deploy/{name}")
    return problems


def dotenv_files(folder):
    """The dotenv and dev-vars files present in a folder: .env, .env.*, .dev.vars and .dev.vars.*."""
    return [name for name in sorted(os.listdir(folder)) if name in DOTENV_EXACT or name.startswith(DOTENV_PREFIXES)]


def deploy_tool_problems(deploy):
    """The deploy tool's manifest and lockfile: wrangler at one exact version, from the default registry,
    with an integrity hash, and nothing else that a token-holding step could run."""
    problems = []
    try:
        manifest = load_json(read(os.path.join(deploy, "package.json")))
        lock = load_json(re.sub(r",(\s*[}\]])", r"\1", read(os.path.join(deploy, "bun.lock"))))
    except (OSError, ValueError) as error:
        return [f"the deploy tool files cannot be read: {one_line(error)}"]
    for field in manifest:
        if field not in MANIFEST_FIELDS:
            problems.append(f"the deploy manifest has a field the tool does not allow: {field}")
    dependencies = manifest.get("devDependencies") if isinstance(manifest.get("devDependencies"), dict) else {}
    if set(dependencies) != {"wrangler"}:
        problems.append(f"the deploy tool names other dependencies than wrangler: {', '.join(sorted(dependencies))}")
    for name, version in dependencies.items():
        if not isinstance(version, str) or not EXACT_VERSION.fullmatch(version):
            problems.append(f"the deploy tool {name} is not an exact version: {version}")
    workspace = (lock.get("workspaces") or {}).get("") if isinstance(lock.get("workspaces"), dict) else None
    if not isinstance(workspace, dict) or set(workspace) - {"name", "devDependencies"}:
        problems.append("the deploy lockfile workspace has a field the tool does not allow")
    elif workspace.get("devDependencies") != dependencies:
        problems.append("the deploy lockfile does not name the dependencies of the manifest")
    packages = lock.get("packages") if isinstance(lock.get("packages"), dict) else {}
    for key, entry in packages.items():
        if not isinstance(entry, list) or len(entry) < 4:
            problems.append(f"the deploy lockfile entry {key} has no integrity hash")
            continue
        if len(entry) != 4:
            problems.append(f"the deploy lockfile entry {key} is not a registry entry")
            continue
        spec, source, _, integrity = entry
        name, _, version = spec.rpartition("@") if isinstance(spec, str) else ("", "", "")
        if name != key or not EXACT_VERSION.fullmatch(version):
            problems.append(f"the deploy lockfile entry {key} is not an exact version: {spec}")
        if source != "":
            problems.append(f"the deploy lockfile entry {key} is not from the default registry: {source}")
        if not isinstance(integrity, str) or not INTEGRITY.fullmatch(integrity):
            problems.append(f"the deploy lockfile entry {key} has no integrity hash")
    return problems


def github_problems(github):
    """The files under .github/: the deploy secret's name, and the word secrets once the allowed names are
    removed. A YAML file is judged by its decoded keys and strings (an escape cannot hide a use); every other
    file by its raw text. deploy.yml is judged by the policy, not here."""
    problems = []
    for folder, _, files in os.walk(github):
        for name in sorted(files):
            rel = os.path.relpath(os.path.join(folder, name), github)
            try:
                text = read(os.path.join(folder, name))
            except ValueError:
                problems.append(f"{rel} is not UTF-8 text")
                continue
            if any(mark in text for mark in APPROVAL_MARKS):
                problems.append(f"{rel} names the approval command or the approved form")
            if rel == DEPLOY_FILE:
                continue
            if SECRET_NAME in text.lower():
                problems.append(f"{rel} names the deploy secret")
            if not name.endswith((".yml", ".yaml")):
                if other_secret_use(text):
                    problems.append(f"{rel} uses the secrets context other than by an allowed name")
                continue
            try:
                document = load(text)
            except yaml.YAMLError as error:
                problems.append(f"{rel} is not read by the strict loader: {one_line(error)}")
                continue
            for string in texts(document):
                if SECRET_NAME in string.lower():
                    problems.append(f"{rel} names the deploy secret")
                if other_secret_use(string):
                    problems.append(f"{rel} uses the secrets context other than by an allowed name")
    return problems
