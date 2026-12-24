#!/usr/bin/env python3
"""Fail unless every action and reusable workflow a file references is pinned by a full commit, and every container image by a sha256 digest.

Walks the composed node graph of each workflow and action file, so no tag can
hide a mapping. Keys under `with:` and `env:` are inputs and variables, not
references, and are not judged. A pinned action's own inputs (such as
`with: {repository: ..., ref: ...}`) are not judged either. `uses` must be
./path (followed), docker://image@sha256:<64 hex> or owner/repo[/path]@<40
lowercase hex>. A `container` or `image` value must be pinned by a sha256
digest, and a local Dockerfile is refused. Also failing: repeated keys, explicit
tags, symlinks leaving the repository, unreadable or multi-document files, and
anything the check cannot finish. Output is escaped.

Usage: python3 -I scripts/ci/check-action-pins.py [repo-root]. Exit 0 pinned, 1 failure, 2 no PyYAML.
"""

import os
import re
import sys

try:
    import yaml
except ImportError:
    print("check-action-pins: PyYAML is not installed, so the workflows cannot be parsed", file=sys.stderr)
    sys.exit(2)

PINNED = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(/[^@\s]+)?@[0-9a-f]{40}")
LOCAL = re.compile(r"\./\S*")
CONTAINER = re.compile(r"docker://[^\s@]+@sha256:[0-9a-f]{64}")
IMAGE = re.compile(r"(?:docker://)?[^\s@]+@sha256:[0-9a-f]{64}")
ACTION_FILES = ("action.yml", "action.yaml")
WORKFLOW_SUFFIXES = (".yml", ".yaml")
ACTION, WORKFLOW = "action", "workflow"  # the role a file is read in
LOOSE_KEYS = ("with", "env")  # maps of inputs and variables: their keys are not references
NAME_MAPS = ("jobs", "services", "matrix", "inputs", "outputs", "secrets")  # keys are user-chosen names
CORE_TAGS = {f"tag:yaml.org,2002:{name}" for name in ("map", "seq", "str", "int", "float", "bool", "null", "timestamp", "merge", "value")}
FULL_COMMIT = "a full commit: owner/repo[/path]@<40 lowercase hex>"
DIGEST = "a sha256 digest for a container: docker://<image>@sha256:<64 hex>"


class Audit:
    def __init__(self, root):
        self.root = root
        self.here = ("", "", WORKFLOW)  # (path it was reached by, real path, role) of the file being walked
        self.failures = []
        self.visited = set()
        self.references = 0
        self.remote = 0

    def inside(self, path):
        return os.path.commonpath([self.root, os.path.realpath(path)]) == self.root


def printable(text):
    return "".join(ch if ch.isprintable() else repr(ch)[1:-1] for ch in text)


def enumerate_files(audit, top, accept):
    """Files under top that accept() takes; a symlink is read as its target only inside the repository."""
    found, seen, stack = [], set(), [top]
    if os.path.isdir(top) and not audit.inside(top):
        audit.failures.append(f"{os.path.relpath(top, audit.root)}: symlink leaves the repository")
        return found
    while stack:
        directory = stack.pop()
        real = os.path.realpath(directory)
        if real in seen or not os.path.isdir(directory):
            continue
        seen.add(real)
        try:
            names = sorted(os.listdir(directory))
        except OSError as error:
            audit.failures.append(f"{os.path.relpath(directory, audit.root)}: cannot be listed: {error.strerror}")
            continue
        for name in names:
            path = os.path.join(directory, name)
            if os.path.islink(path) and not audit.inside(path):
                audit.failures.append(f"{os.path.relpath(path, audit.root)}: symlink leaves the repository")
            elif os.path.isdir(path):
                stack.append(path)
            elif accept(name):
                found.append(path)
    return found


def check_uses(audit, node, rel):
    audit.references += 1
    if not isinstance(node, yaml.ScalarNode):
        audit.failures.append(f"{rel}: uses is not a string")
        return
    text = node.value
    if CONTAINER.fullmatch(text):
        return
    if LOCAL.fullmatch(text):
        resolve_local(audit, text, rel)
        return
    if PINNED.fullmatch(text):
        audit.remote += 1
        return
    expected = DIGEST if text.startswith("docker://") else FULL_COMMIT
    shown = text if text and text.isprintable() else repr(text)
    audit.failures.append(f"{rel}: uses: {shown}: not pinned by a full commit; expected {expected}")


def check_image(audit, key, node, rel):
    if isinstance(node, yaml.MappingNode):
        return  # its own pairs are walked, so an image inside it is checked
    if not isinstance(node, yaml.ScalarNode):
        audit.failures.append(f"{rel}: {key} is not a string or a mapping")
        return
    text = node.value
    audit.references += 1
    reached, real, role = audit.here
    # A value naming a file next to the file it was reached by, or next to its real path, is a build.
    if key == "image" and any(os.path.isfile(os.path.join(os.path.dirname(p), text)) for p in (reached, real)):
        audit.failures.append(f"{rel}: Docker actions built from a local Dockerfile are not accepted: "
                              "reference an image by digest")
    elif not (CONTAINER if key == "image" and role == ACTION else IMAGE).fullmatch(text):
        audit.failures.append(f"{rel}: container image {text}: not pinned by a sha256 digest")


def walk(audit, node, rel, seen, loose=False, names=False):
    """Check every pair under node; a node is visited once per state, so aliases end."""
    if (id(node), loose, names) in seen:
        return
    seen.add((id(node), loose, names))
    if node.tag not in CORE_TAGS:
        audit.failures.append(f"{rel}: explicit tag {node.tag} is not accepted in a workflow")
    if isinstance(node, yaml.SequenceNode):
        for item in node.value:
            walk(audit, item, rel, seen, loose)
    elif isinstance(node, yaml.MappingNode):
        keys = set()
        for key_node, value_node in node.value:
            inputs, value_names = loose, False
            if isinstance(key_node, yaml.ScalarNode):
                name = key_node.value
                if name in keys:
                    audit.failures.append(f"{rel}: duplicate key '{name}'")
                keys.add(name)
                if not (names or loose):  # a name, or inside inputs, is not a reference
                    if name == "uses":
                        check_uses(audit, value_node, rel)
                    elif name in ("container", "image"):
                        check_image(audit, name, value_node, rel)
                    inputs = name in LOOSE_KEYS
                    value_names = name if name in NAME_MAPS else False
                elif names == "matrix" and name in ("include", "exclude"):
                    inputs = True  # the entries of a matrix include or exclude are configuration names
            walk(audit, key_node, rel, seen, loose)
            walk(audit, value_node, rel, seen, inputs, value_names)


def check_file(audit, path, role):
    """Check one file read in one role; the same file in another role is checked again."""
    real = os.path.realpath(path)
    if (real, role) in audit.visited:
        return
    audit.visited.add((real, role))
    rel = os.path.relpath(real, audit.root)
    try:
        with open(real, encoding="utf-8") as handle:
            loader = yaml.SafeLoader(handle)
            try:
                root = loader.get_single_node()
            finally:
                loader.dispose()
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        audit.failures.append(f"{rel}: cannot be composed as one YAML document: {' '.join(str(error).split())}")
        return
    except RecursionError:
        audit.failures.append(f"{rel}: nested too deeply to be checked")
        return
    if root is None:
        audit.failures.append(f"{rel}: is empty")
    elif not isinstance(root, yaml.MappingNode):
        audit.failures.append(f"{rel}: the top level is not a mapping")
    else:
        previous, audit.here = audit.here, (path, real, role)
        try:
            walk(audit, root, rel, set())
        except RecursionError:
            audit.failures.append(f"{rel}: nested too deeply to be checked")
        finally:
            audit.here = previous


def resolve_local(audit, value, rel):
    if not value.isprintable():
        audit.failures.append(f"{rel}: uses: {value}: local reference holds a control character")
        return
    reached = os.path.join(audit.root, value)
    if not audit.inside(reached):
        audit.failures.append(f"{rel}: uses: {value}: local reference leaves the repository")
        return
    if os.path.isdir(reached):
        found = [name for name in ACTION_FILES if os.path.isfile(os.path.join(reached, name))]
        if not found:
            audit.failures.append(f"{rel}: uses: {value}: local action has no action.yml")
            return
        reached, role = os.path.join(reached, found[0]), ACTION
    elif os.path.isfile(reached) and reached.endswith(WORKFLOW_SUFFIXES):
        role = WORKFLOW
    else:
        audit.failures.append(f"{rel}: uses: {value}: local reference is missing or is neither an action directory nor a .yml workflow")
        return
    if not audit.inside(reached):
        audit.failures.append(f"{rel}: uses: {value}: local reference leaves the repository")
        return
    check_file(audit, reached, role)


def run(argv):
    root = os.path.realpath(argv[1] if len(argv) > 1 else ".")
    audit = Audit(root)
    files = [(path, WORKFLOW) for path in enumerate_files(
        audit, os.path.join(root, ".github", "workflows"), lambda name: name.endswith(WORKFLOW_SUFFIXES))]
    files += [(path, ACTION) for path in enumerate_files(
        audit, os.path.join(root, ".github", "actions"), lambda name: name in ACTION_FILES)]
    for path, role in sorted(files):
        check_file(audit, path, role)
    if audit.failures:
        print("\n".join(printable(line) for line in audit.failures), file=sys.stderr)
        return 1
    if not audit.visited:
        print(f"check-action-pins: no workflow or action file found under {printable(root)}", file=sys.stderr)
        return 1
    files_read = {real for real, _ in audit.visited}
    print(f"action pins: {audit.references} reference(s) in {len(files_read)} file(s); "
          f"the {audit.remote} remote one(s) are pinned by a full commit.")
    return 0


def main(argv):
    try:
        return run(argv)
    except Exception as error:  # one clean line, never a traceback
        print(f"check could not finish: {type(error).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
