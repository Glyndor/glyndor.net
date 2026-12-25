"""The deploy workflow policy: the parsed workflow must equal the approved form.

Usage: python3 -I -B tests/ci/lib/deploy_workflow_rules.py check WORKFLOW APPROVED CONFIG HEADERS SITE_DIR GITHUB_DIR DEPLOY_DIR
       python3 -I -B tests/ci/lib/deploy_workflow_rules.py mutate WORKFLOW APPROVED CONFIG HEADERS SITE_DIR GITHUB_DIR DEPLOY_DIR WORK
       python3 -I -B tests/ci/lib/deploy_workflow_rules.py --approve WORKFLOW APPROVED

check prints each broken rule and exits 1 when there is any. --approve writes the approved form
(once the rules that stay pass) and prints the paths that changed; the test never runs it.
mutate checks that each planted edit is refused with its message and each accepted edit is accepted.
The file rules are in deploy_workflow_files.py.
"""

import ast
import json
import math
import os
import re
import shutil
import subprocess
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deploy_workflow_files as files  # noqa: E402
from deploy_workflow_files import SECRET_NAME, config_problems, deploy_tool_problems, other_secret_use, github_problems, load, one_line, load_json, read, tree_problems
from deploy_workflow_cases import CASES
from deploy_workflow_cases_scope import ACCEPTED, ACCEPTED_BUMPS, CASES as SCOPE_CASES
from deploy_workflow_cases_files import CASES as FILE_CASES

CASES = CASES + SCOPE_CASES + FILE_CASES
# Accepted edits as (name, [(target, old, new), ...]); an old of None in ACCEPTED means no edit.
ACCEPTED_EDITS = [(name, [] if old is None else [(target, old, new)]) for name, target, old, new in ACCEPTED] + ACCEPTED_BUMPS
# The three steps of the deploy job that hold the token: the only places that may name it.
NAMED = ("Note the version now in service", "Deploy", "Roll back")
# A token-holding step may only test the token, with [ -z ... ]; any other read is refused.
TOKEN_READ = re.compile(r"\$\{?CLOUDFLARE_API_TOKEN\}?")
TOKEN_REFERENCE = re.compile(r"\bsecrets\.GLYNDOR_CF_DEPLOY_TOKEN\b")
TOKEN_TEST = re.compile(r'\[\s*-z\s+"\$\{?CLOUDFLARE_API_TOKEN\}?"\s*\]')
PERMISSIONS = {"ready": {}, "build": {"contents": "read"}, "deploy": {"contents": "read"}, "report": {"issues": "write"}}
# owner/name[/path]@commit: the commit becomes <commit>; scripts/ci/check-action-pins.py (action-pins job of ci.yml) checks pins.
PIN = re.compile(r"([A-Za-z0-9][\w.-]*/[\w.-]+(?:/[\w./-]+)?)@[0-9a-fA-F]{40}")
WRANGLER_CONFIG_ARGUMENT = "--config wrangler.jsonc"
# The API address wrangler uses when CLOUDFLARE_API_BASE_URL is not set; the token-holding steps set it, so
# no file that wrangler reads can point the deploy elsewhere.
API_BASE = "https://api.cloudflare.com/client/v4"


def plain(value):
    """JSON values of the document. A key that is not text is written as its JSON form; a pinned uses:
    value becomes <commit>. The trigger key `on` keeps its text."""
    if isinstance(value, dict):
        out = {}
        for key, child in value.items():
            name = key if isinstance(key, str) else json.dumps(key)
            match = PIN.fullmatch(child) if name == "uses" and isinstance(child, str) else None
            out[name] = f"{match.group(1)}@<commit>" if match else plain(child)
        return out
    if isinstance(value, list):
        return [plain(child) for child in value]
    if value is None or isinstance(value, (str, bool, int)) or (isinstance(value, float) and math.isfinite(value)):
        return value
    raise ValueError(type(value).__name__)


def parse(text):
    """The loaded workflow, its JSON form, and the problems that stop the reading."""
    try:
        document = load(text)
    except yaml.YAMLError as error:
        return None, None, [f"the workflow is not read: {one_line(error)}"]
    try:
        return document, plain(document), []
    except ValueError as error:
        return document, None, [f"the workflow holds a value JSON cannot hold, of type {error}"]


def show(path):
    """A path as the messages print it: jobs.deploy.steps[4].run."""
    text = "".join(f"[{part}]" if isinstance(part, int) else f".{part}" for part in path).lstrip(".")
    return text or "(the whole workflow)"


def differences(approved, actual, path=()):
    """The paths where two values differ; a value of another type is a difference."""
    if type(approved) is not type(actual):
        return [path]
    if isinstance(approved, dict):
        found = []
        for key in sorted(set(approved) | set(actual)):
            if key not in approved or key not in actual:
                found.append(path + (key,))
            else:
                found.extend(differences(approved[key], actual[key], path + (key,)))
        return found
    if isinstance(approved, list):
        if len(approved) != len(actual):
            return [path]
        return [hit for index, (left, right) in enumerate(zip(approved, actual))
                for hit in differences(left, right, path + (index,))]
    return [] if approved == actual else [path]


def canonical(value):
    """The text --approve writes: keys sorted, two-space indent, a trailing newline."""
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def string_paths(value, path=()):
    """Every (path, text) of a loaded document: each key, with its path, and each string."""
    found = []
    if isinstance(value, dict):
        for key, child in value.items():
            here = path + (str(key),)
            if isinstance(key, str):
                found.append((here, key))
            found.extend(string_paths(child, here))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(string_paths(child, path + (index,)))
    elif isinstance(value, str):
        found.append((path, value))
    return found


def steps_of(jobs, name):
    job = jobs.get(name)
    steps = job.get("steps") if isinstance(job, dict) else None
    return steps if isinstance(steps, list) else []


def policy(doc):
    """The rules that stay on the approved form: the trigger, the permissions, where the secret is named,
    the token read only as a test, the re-read of the switch, and the configuration every wrangler call names."""
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    if not isinstance(jobs, dict):
        return ["the workflow has no jobs"]
    problems = []
    if doc.get("on") != {"push": {"branches": ["main"]}}:
        problems.append("the workflow runs on something other than a push to main")
    if doc.get("permissions") != {}:
        problems.append("top-level permissions are not empty")
    for name, granted in PERMISSIONS.items():
        if not isinstance(jobs.get(name), dict) or jobs[name].get("permissions") != granted:
            problems.append(f"a job has permissions other than approved: {name}")
    # The token may be given only to the env of a token-holding step, whose run text may carry the bare
    # name (in a message); a token-holding step may read the token only in a test.
    holders = [index for index, step in enumerate(steps_of(jobs, "deploy"))
               if isinstance(step, dict) and step.get("name") in NAMED]
    allowed = {("jobs", "deploy", "steps", index, "env", "CLOUDFLARE_API_TOKEN") for index in holders}
    named_in_run = {("jobs", "deploy", "steps", index, "run") for index in holders}
    for path, text in string_paths(doc):
        # The token reference is allowed only at the three places; the bare name only in their run text.
        rest = TOKEN_REFERENCE.sub("", text) if path in allowed else text
        if other_secret_use(rest) or (SECRET_NAME in rest.lower() and path not in named_in_run):
            problems.append(f"a secret is named outside the token-holding steps: {show(path)}")
    for index in holders:
        step = steps_of(jobs, "deploy")[index]
        where = show(("jobs", "deploy", "steps", index))
        for line in str(step.get("run", "")).splitlines():
            if TOKEN_READ.search(TOKEN_TEST.sub("", line)):
                problems.append(f"a token-holding step reads the token: {where}")
        env = step.get("env") if isinstance(step.get("env"), dict) else {}
        if env.get("CLOUDFLARE_API_BASE_URL") != API_BASE:
            problems.append(f"a token-holding step does not set the API address to the official one: {where}")
    steps = steps_of(jobs, "deploy")
    names = [step.get("name") if isinstance(step, dict) else None for step in steps]
    reread = names.index("The switch is still on") if "The switch is still on" in names else -1
    deploy = names.index("Deploy") if "Deploy" in names else len(steps)
    step = steps[reread] if reread >= 0 else {}
    env = step.get("env") if isinstance(step.get("env"), dict) else {}
    if reread < 0 or reread > deploy or env.get("SWITCH") != "${{ vars.SITE_DEPLOY }}" \
            or '"$SWITCH" != on' not in str(step.get("run", "")):
        problems.append("the switch is not read again before the deploy")
    for name in jobs:
        for step in steps_of(jobs, name):
            for line in str(step.get("run", "") if isinstance(step, dict) else "").splitlines():
                if "bin/wrangler" in line and WRANGLER_CONFIG_ARGUMENT not in line:
                    problems.append(f"a wrangler call does not name its configuration ({WRANGLER_CONFIG_ARGUMENT}): {name}")
    return problems


def pattern_matches(pattern, path):
    """Whether a _headers pattern matches the path; None when it cannot be decided. A placeholder is not modelled."""
    if "://" in pattern:
        rest = pattern.split("://", 1)[1]
        cut = rest.find("/")
        if cut < 0 or "*" in rest[:cut]:
            return None
        pattern = rest[cut:]
    if ":" in pattern:
        return None
    return re.fullmatch(".*".join(re.escape(part) for part in pattern.split("*")), path) is not None


def headers_problems(headers, site):
    """The host's rule: no pattern that sets Cache-Control may match the build marker (check_headers.py's parser)."""
    sys.path.insert(0, site)
    import check_headers
    try:
        text = read(headers).removeprefix("\ufeff")
    except ValueError as error:
        return [f"public/_headers cannot be read: {one_line(error)}"]
    problems = []
    rules, _ = check_headers.parse(text)
    for pattern, values in rules.items():
        matches = pattern_matches(pattern, "/build.json") if "cache-control" in values else False
        if matches is None:
            problems.append(f"public/_headers: the pattern {pattern} sets Cache-Control and cannot be checked against /build.json")
        elif matches:
            problems.append(f"public/_headers: the pattern {pattern} sets Cache-Control and matches /build.json")
    return problems


def approved_problems(path, actual):
    """The approved form: missing, empty, not JSON, not UTF-8, not in the form --approve writes, or differing."""
    try:
        text = read(path)
    except OSError:
        return [f"the approved form is missing: {os.path.basename(path)}"]
    except ValueError as error:
        return [one_line(error)]
    if not text.strip():
        return ["the approved form is empty"]
    try:
        approved = load_json(text)
    except ValueError as error:
        return [f"the approved form is not JSON: {one_line(error)}"]
    problems = [] if text == canonical(approved) else ["the approved form is not in the form --approve writes"]
    changed = differences(approved, actual)
    problems += [f"the workflow differs from the approved form at {show(path_of_change)}" for path_of_change in changed]
    if changed:
        problems.append(
            "read the change with the token in mind; if it is right, regenerate the approved form with: "
            "python3 -I -B tests/ci/lib/deploy_workflow_rules.py --approve .github/workflows/deploy.yml "
            "tests/ci/lib/deploy-workflow.approved.json")
    return problems


def check(workflow, approved, config, headers, site, github, deploy):
    """The broken rules, as messages."""
    try:
        document, actual, problems = parse(read(workflow))
    except ValueError as error:
        return [one_line(error)]
    if actual is None:
        return problems
    root = os.path.dirname(os.path.abspath(config))
    return (problems + approved_problems(approved, actual) + policy(document) + config_problems(config)
            + headers_problems(headers, site) + tree_problems(root, deploy) + deploy_tool_problems(deploy)
            + github_problems(github))


def approve(workflow, approved):
    """Write the approved form once the rules that stay pass; print the paths that changed."""
    try:
        document, actual, problems = parse(read(workflow))
    except ValueError as error:
        print(one_line(error))
        print("nothing was written")
        return 1
    if actual is not None:
        problems += policy(document)
    if problems:
        print("\n".join(problems))
        print("nothing was written")
        return 1
    try:
        previous = load_json(read(approved))
    except (OSError, ValueError):
        previous = {}
    changed = differences(previous, actual)
    with open(approved, "w", encoding="utf-8") as handle:
        handle.write(canonical(actual))
    print("\n".join(show(path) for path in changed))
    print(f"approved form written; {len(changed)} path(s) changed")
    return 0


def rule_messages():
    """Each message the check prints, in this file and in the files module: its text, its variable parts as
    {...}, and a pattern for it."""
    found = []
    for path in (os.path.abspath(__file__), files.__file__):
        for node in ast.walk(ast.parse(read(path))):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "append"
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "problems"):
                continue
            argument = node.args[0]
            if isinstance(argument, ast.Constant):
                parts = [argument.value]
            elif isinstance(argument, ast.JoinedStr):
                parts = [value.value if isinstance(value, ast.Constant) else None for value in argument.values]
            else:
                found.append((ast.unparse(argument), None))
                continue
            text = "".join(part if part is not None else "{...}" for part in parts)
            found.append((text, re.compile("".join(re.escape(part) if part is not None else ".*" for part in parts))))
    return found


def edited(name, target, old, new, paths, work):
    """The paths with the target edited in a copy; None and the count when old is not found once.
    An old of "" replaces the file; a new of None makes it absent; bytes are written as they are.
    github:REL and deploy:REL edit a copy of their folder, root:REL plants a file next to a copy of
    wrangler.jsonc. Later edits of the same case reuse the copies."""
    key, _, rel = target.partition(":")
    paths = dict(paths)
    if key == "root":
        tree = os.path.join(work, name + "-root")
        config = os.path.basename(paths["config"])
        os.makedirs(tree, exist_ok=True)
        if not os.path.exists(os.path.join(tree, config)):
            shutil.copy(paths["config"], os.path.join(tree, config))
        paths["config"] = os.path.join(tree, config)
        source = dest = os.path.join(tree, rel)
    elif key in ("github", "deploy"):
        tree = os.path.join(work, name + f"-{key}")
        if not os.path.isdir(tree):
            shutil.copytree(paths[key], tree)
        paths[key] = tree
        source = dest = os.path.join(tree, rel)
    else:
        source = paths[key]
        dest = paths[key] = os.path.join(work, name + os.path.splitext(source)[1])
    if new is None:
        paths[key] = os.path.join(work, name + ".absent")
        return paths, None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    text = read(source) if os.path.exists(source) else ""
    if old == "":
        result = new
    elif text.count(old) != 1:
        return None, text.count(old)
    else:
        result = text.replace(old, new)
    with open(dest, "wb") as handle:
        handle.write(result if isinstance(result, bytes) else result.encode("utf-8"))
    return paths, None


def run_check(paths):
    arguments = [paths["wf"], paths["approved"], paths["config"], paths["headers"], paths["site"], paths["github"], paths["deploy"]]
    return subprocess.run([sys.executable, "-I", "-B", os.path.abspath(__file__), "check", *arguments],
                          capture_output=True, text=True)


def mutate(workflow, approved, config, headers, site, github, deploy, work):
    base = {"wf": workflow, "approved": approved, "config": config, "headers": headers, "site": site,
            "github": github, "deploy": deploy}
    failed = refused = accepted = 0
    fired = set()
    for name, target, old, new, message in CASES:
        paths, count = edited(name, target, old, new, base, work)
        if paths is None:
            print(f"{name}: the text to change occurs {count} times")
            failed += 1
            continue
        run = run_check(paths)
        fired.update(run.stdout.splitlines())
        if run.returncode == 1 and message in run.stdout:
            refused += 1
        else:
            print(f"{name}: not refused with the message; exit {run.returncode}: {run.stdout.strip()}")
            failed += 1
    for name, edits in ACCEPTED_EDITS:
        paths, problem = base, None
        for target, old, new in edits:
            paths, count = edited(name, target, old, new, paths, work)
            if paths is None:
                problem = f"the text to change occurs {count} times"
                break
        if problem:
            print(f"{name}: {problem}")
            failed += 1
            continue
        run = run_check(paths)
        if run.returncode == 0 and run.stdout == "":
            accepted += 1
        else:
            print(f"{name}: not accepted; exit {run.returncode}: {run.stdout.strip()}")
            failed += 1
    # Every rule has a planted case: a message that no case prints is a rule the suite does not test.
    for text, pattern in rule_messages():
        if pattern is None or not any(pattern.fullmatch(line) for line in fired):
            print(f"rule without a planted case: {text}")
            failed += 1
    print(f"cases: {refused} refused, {accepted} accepted")
    return 1 if failed else 0


if __name__ == "__main__":
    mode, arguments = sys.argv[1], sys.argv[2:]
    if mode == "check":
        problems = check(*arguments[:7])
        if problems:
            print("\n".join(problems))
        sys.exit(1 if problems else 0)
    if mode == "--approve":
        sys.exit(approve(*arguments[:2]))
    sys.exit(mutate(*arguments[:8]))
