#!/usr/bin/env bash
# Policy for the deploy workflow: the parsed workflow must equal the approved form kept next to the
# rules (tests/ci/lib/deploy-workflow.approved.json). An edit that is not approved on purpose fails,
# and the failure prints each path that differs. The approved form is written only by the explicit
# --approve mode of tests/ci/lib/deploy_workflow_rules.py, which no test or workflow runs. The rules
# that stay on the approved form, the planted edits and their accepted twins are in
# tests/ci/lib/deploy_workflow_rules.py and tests/ci/lib/deploy_workflow_cases*.py.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WF="$ROOT/.github/workflows/deploy.yml"
APPROVED="$ROOT/tests/ci/lib/deploy-workflow.approved.json"
CONFIG="$ROOT/wrangler.jsonc"
HEADERS="$ROOT/public/_headers"
SITE_DIR="$ROOT/scripts/ci/site"
GITHUB_DIR="$ROOT/.github"
DEPLOY_DIR="$ROOT/deploy"
RULES="$ROOT/tests/ci/lib/deploy_workflow_rules.py"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

if output="$(python3 -I -B "$RULES" check "$WF" "$APPROVED" "$CONFIG" "$HEADERS" "$SITE_DIR" "$GITHUB_DIR" "$DEPLOY_DIR" 2>&1)"; then
    echo "deploy workflow: clean"
else
    echo "$output" >&2
    exit 1
fi

python3 -I -B "$RULES" mutate "$WF" "$APPROVED" "$CONFIG" "$HEADERS" "$SITE_DIR" "$GITHUB_DIR" "$DEPLOY_DIR" "$WORK"
echo "deploy workflow policy: all cases pass"
