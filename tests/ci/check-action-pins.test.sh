#!/usr/bin/env bash
# Pin rules for uses: pinning shapes, YAML structure, local references and symlinks.
set -euo pipefail

# shellcheck source-path=SCRIPTDIR
# shellcheck source=lib/pins-fixtures.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib/pins-fixtures.sh"

run_case pinned 0 "action pins:" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
YAML
)"

run_case tag 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: actions/checkout@v7
YAML
)"

run_case branch 1 "uses: actions/checkout@main: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: actions/checkout@main
YAML
)"

run_case short-sha 1 "uses: actions/checkout@3d3c42e: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: actions/checkout@3d3c42e
YAML
)"

run_case empty-uses 1 "uses: '': not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses:
YAML
)"

run_case quoted-key 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - "uses": actions/checkout@v7
YAML
)"

run_case flow-mapping 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - {uses: actions/checkout@v7}
YAML
)"

run_case job-reusable-tag 1 "uses: other/repo/.github/workflows/x.yml@main: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  call:
    uses: other/repo/.github/workflows/x.yml@main
YAML
)"

run_case job-reusable-pinned 0 "action pins:" "$WF" "$(cat <<'YAML'
jobs:
  call:
    uses: other/repo/.github/workflows/x.yml@3d3c42e5aac5ba805825da76410c181273ba90b1
YAML
)"

new_tree local-reference
put "$WF" "$(cat <<'YAML'
jobs:
  call:
    uses: ./.github/workflows/x.yml
YAML
)"
put ".github/workflows/x.yml" "$(cat <<YAML
jobs:
  build:
    steps:
      - uses: actions/checkout@$SHA
YAML
)"
expect local-reference 0 "action pins:"

run_case container-bare 1 "uses: docker://alpine: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: docker://alpine
YAML
)"

run_case container-tag 1 "uses: docker://alpine:3.20: not pinned by a full commit; expected a sha256 digest" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: docker://alpine:3.20
YAML
)"

run_case container-digest 0 "action pins:" "$WF" "$(cat <<EOF
jobs:
  build:
    steps:
      - uses: docker://alpine@sha256:$DIGEST
EOF
)"

run_case uppercase-sha 1 "uses: actions/checkout@3D3C42E5AAC5BA805825DA76410C181273BA90B1: not pinned by a full commit" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: actions/checkout@3D3C42E5AAC5BA805825DA76410C181273BA90B1
YAML
)"

run_case trailing-text 1 "not pinned by a full commit" "$WF" "$(cat <<EOF
jobs:
  build:
    steps:
      - uses: "actions/checkout@$SHA # v7"
EOF
)"

run_case list-value 1 "uses is not a string" "$WF" "$(cat <<EOF
jobs:
  build:
    steps:
      - uses: [actions/checkout@$SHA]
EOF
)"

run_case invalid-yaml 1 "cannot be composed as one YAML document" "$WF" "key: [unclosed"

run_case run-text 0 "action pins:" "$WF" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - run: |
          echo "a step that names the action in text"
          uses: actions/checkout@v7
YAML
)"

run_case composite-action 1 "uses: actions/checkout@v7: not pinned by a full commit" ".github/actions/x/action.yml" "$(cat <<'YAML'
runs:
  using: composite
  steps:
    - uses: actions/checkout@v7
      shell: bash
YAML
)"

run_case hidden-workflow 1 "uses: actions/checkout@v7: not pinned by a full commit" ".github/workflows/.hidden.yml" "$(cat <<'YAML'
jobs:
  build:
    steps:
      - uses: actions/checkout@v7
YAML
)"

run_case hidden-action-dir 1 "uses: actions/checkout@v7: not pinned by a full commit" ".github/actions/.x/action.yml" "$(cat <<'YAML'
runs:
  using: composite
  steps:
    - uses: actions/checkout@v7
      shell: bash
YAML
)"

new_tree local-action-unpinned
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build"
put tools/build/action.yml "$UNPINNED_ACTION"
expect local-action-unpinned 1 "uses: actions/checkout@v7: not pinned by a full commit"

new_tree local-action-pinned
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build"
put tools/build/action.yml "$PINNED_ACTION"
expect local-action-pinned 0 "action pins:"

new_tree root-action-unpinned
put "$WF" "jobs:
  b:
    steps:
      - uses: ./"
put action.yml "$UNPINNED_ACTION"
expect root-action-unpinned 1 "uses: actions/checkout@v7: not pinned by a full commit"

new_tree local-missing
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/missing"
expect local-missing 1 "local reference is missing or is neither"

new_tree local-leaves-repository
put "$WF" "jobs:
  b:
    steps:
      - uses: ./../x"
expect local-leaves-repository 1 "local reference leaves the repository"

new_tree local-reusable-unpinned
put "$WF" "jobs:
  call:
    uses: ./.github/workflows/r.yml"
put ".github/workflows/r.yml" "jobs:
  b:
    steps:
      - uses: actions/checkout@v7"
expect local-reusable-unpinned 1 "uses: actions/checkout@v7: not pinned by a full commit"

new_tree actions-cycle
put ".github/actions/a/action.yml" "runs:
  using: composite
  steps:
    - uses: ./.github/actions/b
    - uses: actions/checkout@$SHA
      shell: bash"
put ".github/actions/b/action.yml" "runs:
  using: composite
  steps:
    - uses: ./.github/actions/a
    - uses: actions/checkout@$SHA
      shell: bash"
expect actions-cycle 0 "action pins:"

new_tree symlink-action-inside
put tools/build/action.yml "$UNPINNED_ACTION"
mkdir -p "$TREE/.github/actions"
ln -s ../../tools/build "$TREE/.github/actions/build"
put "$WF" "jobs:
  b:
    steps:
      - uses: ./.github/actions/build"
expect symlink-action-inside 1 "uses: actions/checkout@v7: not pinned by a full commit"

printf 'jobs: {}\n' >"$WORK/outside.yml"
new_tree symlink-workflow-outside
mkdir -p "$TREE/.github/workflows"
ln -s "$WORK/outside.yml" "$TREE/.github/workflows/evil.yml"
expect symlink-workflow-outside 1 "symlink leaves the repository"

new_tree duplicate-unpinned-first
put "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@v7
        uses: actions/checkout@$SHA"
expect duplicate-unpinned-first 1 "duplicate key 'uses'"

new_tree duplicate-pinned-first
put "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
        uses: actions/checkout@v7"
expect duplicate-pinned-first 1 "duplicate key 'uses'"

run_case omap-unpinned 1 "explicit tag tag:yaml.org,2002:omap is not accepted in a workflow" "$WF" "$(cat <<'YAML'
jobs:
  b:
    steps: !!omap
      - uses: actions/checkout@v7
YAML
)"

run_case set-tag 1 "explicit tag tag:yaml.org,2002:set is not accepted in a workflow" "$WF" "$(cat <<'YAML'
jobs:
  b:
    steps:
      - !!set {uses: actions/checkout@v7}
YAML
)"

run_case anchor-alias 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "$(cat <<'YAML'
x: &a {uses: actions/checkout@v7}
steps: [*a]
YAML
)"

run_case merge-key 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "$(cat <<'YAML'
defaults: &d {uses: actions/checkout@v7}
jobs:
  b:
    steps:
      - {<<: *d}
YAML
)"

run_case recursive-alias 0 "action pins:" "$WF" "$(cat <<YAML
a: &r [*r]
jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
YAML
)"

run_case two-documents 1 "cannot be composed as one YAML document" "$WF" "$(cat <<'YAML'
---
jobs: {}
---
jobs: {}
YAML
)"

run_case empty-file 1 "is empty" "$WF" ""

run_case binary-uses 1 "explicit tag tag:yaml.org,2002:binary is not accepted" "$WF" "$(cat <<'YAML'
jobs:
  b:
    steps:
      - uses: !!binary YWJj
YAML
)"

new_tree local-dir-no-action
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build"
put tools/build/README.md "no action file here"
expect local-dir-no-action 1 "local action has no action.yml" "is missing or is neither"

new_tree local-action-symlink-outside
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build"
printf '%s\n' "$UNPINNED_ACTION" >"$WORK/outside-action.yml"
mkdir -p "$TREE/tools/build"
ln -s "$WORK/outside-action.yml" "$TREE/tools/build/action.yml"
expect local-action-symlink-outside 1 "local reference leaves the repository" "actions/checkout@v7"

new_tree workflows-symlink-dir
mkdir -p "$WORK/outside-workflows" "$TREE/.github"
printf '%s\n' "jobs:
  b:
    steps:
      - uses: actions/checkout@v7" >"$WORK/outside-workflows/ci.yml"
ln -s "$WORK/outside-workflows" "$TREE/.github/workflows"
expect workflows-symlink-dir 1 "symlink leaves the repository" "actions/checkout@v7"

new_tree local-yaml-workflow
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/x.yaml"
put tools/x.yaml "jobs:
  b:
    steps:
      - uses: actions/checkout@v7"
expect local-yaml-workflow 1 "uses: actions/checkout@v7: not pinned by a full commit"

run_case yaml-suffix-workflow 1 "uses: actions/checkout@v7: not pinned by a full commit" ".github/workflows/ci.yaml" "jobs:
  b:
    steps:
      - uses: actions/checkout@v7"

run_case tool-sh-not-workflow 1 "is missing or is neither an action directory nor a .yml workflow" "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build.sh"

new_tree action-yaml-pinned
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build"
put tools/build/action.yaml "$PINNED_ACTION"
expect action-yaml-pinned 0 "action pins:"

new_tree action-yaml-unpinned
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build"
put tools/build/action.yaml "$UNPINNED_ACTION"
expect action-yaml-unpinned 1 "uses: actions/checkout@v7: not pinned by a full commit"

new_tree empty-tree
expect empty-tree 1 "no workflow or action file found under"

run_case top-level-sequence 1 "the top level is not a mapping" "$WF" "- a
- b"

run_case no-ref-at-all 1 "uses: actions/checkout: not pinned by a full commit" "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout"

new_tree invalid-utf8
mkdir -p "$TREE/.github/workflows"
printf 'jobs: {}\n\xff\n' >"$TREE/$WF"
expect invalid-utf8 1 "cannot be composed as one YAML document" "Traceback"

run_case complex-key-unpinned 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "jobs:
  b:
    ? [a, b]
    : {uses: actions/checkout@v7}"

new_tree escaped-control
put "$WF" "jobs:
  b:
    steps:
      - uses: \"actions/checkout@v7\x1b[31m\""
expect escaped-control 1 "'actions/checkout@v7\x1b[31m'" $'\x1b'

new_tree escaped-control-key
put "$WF" "jobs:
  b:
    \"k\x1b\": 1
    \"k\x1b\": 2"
expect escaped-control-key 1 "duplicate key 'k\x1b'" $'\x1b'

new_tree summary-exact
put "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
      - uses: ./tools/build"
put tools/build/action.yml "runs:
  using: node20
  main: index.js"
expect_exact summary-exact 0 "action pins: 2 reference(s) in 2 file(s); the 1 remote one(s) are pinned by a full commit."

new_tree default-root
put "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA"
out="$(cd "$TREE" && timeout 60 python3 -I "$CHECK" 2>&1)" && rc=0 || rc=$?
if [ "$rc" -eq 0 ] && [ "$out" = "action pins: 1 reference(s) in 1 file(s); the 1 remote one(s) are pinned by a full commit." ]; then
	pass default-root
else
	fail default-root "exit $rc; output: $out"
fi

own_tree="$(timeout 60 python3 -I "$CHECK" "$ROOT" 2>&1)" && own_rc=0 || own_rc=$?
if [ "$own_rc" -eq 0 ] && [[ "$own_tree" == *"action pins:"* ]]; then
	pass "this repository"
else
	fail "this repository" "exit $own_rc; output: $own_tree"
fi

finish check-action-pins
