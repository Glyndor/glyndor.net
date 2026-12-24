#!/usr/bin/env bash
# Image rules: container and image values, Docker actions, and services.
set -euo pipefail

# shellcheck source-path=SCRIPTDIR
# shellcheck source=lib/pins-fixtures.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib/pins-fixtures.sh"

new_tree image-after-local-follow
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build
    services:
      db:
        image: postgres:16"
put tools/build/action.yml "$PINNED_ACTION"
expect image-after-local-follow 1 "container image postgres:16: not pinned by a sha256 digest"

new_tree local-dockerfile
put .github/actions/x/action.yml "runs:
  using: docker
  image: Dockerfile"
put .github/actions/x/Dockerfile "FROM alpine:3.20"
expect local-dockerfile 1 "Docker actions built from a local Dockerfile are not accepted: reference an image by digest"

run_case docker-action-tag 1 "container image docker://alpine:3.20: not pinned by a sha256 digest" ".github/actions/x/action.yml" "runs:
  using: docker
  image: docker://alpine:3.20"

run_case container-scalar-tag 1 "container image alpine:3.20: not pinned by a sha256 digest" "$WF" "jobs:
  build:
    runs-on: ubuntu-latest
    container: alpine:3.20"

run_case container-mapping-tag 1 "container image alpine:3.20: not pinned by a sha256 digest" "$WF" "jobs:
  build:
    container: {image: alpine:3.20}"

run_case container-digest-ok 0 "action pins:" "$WF" "jobs:
  build:
    container: alpine@sha256:$DIGEST"

run_case container-not-scalar 1 "container is not a string or a mapping" "$WF" "jobs:
  build:
    container: [alpine]"

run_case service-image-tag 1 "container image postgres:16: not pinned by a sha256 digest" "$WF" "jobs:
  test:
    services:
      db:
        image: postgres:16"

new_tree action-image-local-digest-name
put ".github/actions/x/action.yml" "runs:
  using: docker
  image: \"Dockerfile@sha256:$DIGEST\""
put ".github/actions/x/Dockerfile@sha256:$DIGEST" "FROM alpine:3.20"
expect action-image-local-digest-name 1 "Docker actions built from a local Dockerfile are not accepted: reference an image by digest"

new_tree action-image-no-docker-prefix
put ".github/actions/x/action.yml" "runs:
  using: docker
  image: alpine@sha256:$DIGEST"
expect action-image-no-docker-prefix 1 "container image alpine@sha256:$DIGEST: not pinned by a sha256 digest"

new_tree action-image-digest-ok
put ".github/actions/x/action.yml" "runs:
  using: docker
  image: docker://alpine@sha256:$DIGEST"
expect action-image-digest-ok 0 "action pins:"

# A symlinked action file: its role comes from how it was reached, not its real name.
new_tree symlinked-action-dockerfile
put ".github/actions/x/impl.yml" "runs:
  using: docker
  image: \"Dockerfile@sha256:$DIGEST\""
put ".github/actions/x/Dockerfile@sha256:$DIGEST" "FROM alpine:3.20"
ln -s impl.yml "$TREE/.github/actions/x/action.yml"
put "$WF" "jobs:
  b:
    steps:
      - uses: ./.github/actions/x"
expect symlinked-action-dockerfile 1 "Docker actions built from a local Dockerfile are not accepted"

new_tree symlinked-action-no-docker-prefix
put ".github/actions/x/impl.yml" "runs:
  using: docker
  image: alpine@sha256:$DIGEST"
ln -s impl.yml "$TREE/.github/actions/x/action.yml"
put "$WF" "jobs:
  b:
    steps:
      - uses: ./.github/actions/x"
expect symlinked-action-no-docker-prefix 1 "container image alpine@sha256:$DIGEST: not pinned by a sha256 digest"

new_tree symlinked-action-docker-ok
put ".github/actions/x/impl.yml" "runs:
  using: docker
  image: docker://alpine@sha256:$DIGEST"
ln -s impl.yml "$TREE/.github/actions/x/action.yml"
put "$WF" "jobs:
  b:
    steps:
      - uses: ./.github/actions/x"
expect symlinked-action-docker-ok 0 "action pins:"

new_tree local-symlink-to-unpinned
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build"
put tools/build/real.yml "$UNPINNED_ACTION"
ln -s real.yml "$TREE/tools/build/action.yml"
expect local-symlink-to-unpinned 1 "uses: actions/checkout@v7: not pinned by a full commit"

new_tree file-read-in-both-roles
put tools/build/action.yml "runs:
  using: docker
  image: alpine@sha256:$DIGEST"
put "$WF" "jobs:
  b:
    steps:
      - uses: ./tools/build/action.yml
      - uses: ./tools/build"
expect file-read-in-both-roles 1 "container image alpine@sha256:$DIGEST: not pinned by a sha256 digest"

# Inputs and variables named like references are not references.
run_case with-image-input 0 "action pins:" "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
        with:
          image: node:20"

run_case with-uses-input 0 "action pins:" "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
        with:
          uses: owner/repo@v1"

run_case with-container-input 0 "action pins:" "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
        with:
          container: img:1.0"

run_case with-reusable-job-input 0 "action pins:" "$WF" "jobs:
  call:
    uses: owner/repo/.github/workflows/x.yml@$SHA
    with:
      image: node:20"

run_case env-image-input 0 "action pins:" "$WF" "jobs:
  b:
    env:
      image: node:20
    steps:
      - uses: actions/checkout@$SHA"

run_case step-env-image-input 0 "action pins:" "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
        env:
          image: node:20"

new_tree with-under-container
put "$WF" "jobs:
  b:
    container: {image: node:20, env: {image: x}}
    steps:
      - uses: actions/checkout@$SHA"
rc=0
out="$(timeout 60 python3 -I "$CHECK" "$TREE" 2>&1)" || rc=$?
if [ "$rc" -eq 1 ] && [ "$(printf '%s\n' "$out" | wc -l)" -eq 1 ] && [[ "$out" == *"container image node:20: not pinned by a sha256 digest"* ]]; then
	pass with-under-container
else
	fail with-under-container "exit $rc, expected one container-image line; output: $out"
fi

run_case services-digest-ok 0 "action pins:" "$WF" "jobs:
  t:
    services:
      db:
        image: postgres@sha256:$DIGEST"

new_tree docker-action-build-dockerfile
put ".github/actions/x/action.yml" "runs:
  using: docker
  image: build/Dockerfile"
put ".github/actions/x/build/Dockerfile" "FROM alpine:3.20"
expect docker-action-build-dockerfile 1 "Docker actions built from a local Dockerfile are not accepted"

# An anchor used as an input and as a real container is checked as the container.
new_tree alias-shared-with-container
put "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA
        with: &a {v: 1, image: alpine:3.20}
    container: *a"
expect alias-shared-with-container 1 "container image alpine:3.20: not pinned by a sha256 digest"

# Job and service names are user-chosen identifiers, even when they read as input keys.
run_case job-named-env-uses 1 "uses: owner/repo@v1: not pinned by a full commit" "$WF" "jobs:
  env:
    uses: owner/repo@v1"

run_case job-named-with-container 1 "container image node:20: not pinned by a sha256 digest" "$WF" "jobs:
  with:
    runs-on: x
    container: node:20"

run_case service-named-env-image 1 "container image postgres:16: not pinned by a sha256 digest" "$WF" "jobs:
  a:
    services:
      env:
        image: postgres:16"

run_case job-named-uses-pinned 0 "action pins:" "$WF" "jobs:
  uses:
    steps:
      - uses: actions/checkout@$SHA"

run_case job-named-uses-unpinned 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "jobs:
  uses:
    steps:
      - uses: actions/checkout@v7"

run_case job-named-image-pinned 0 "action pins:" "$WF" "jobs:
  image:
    steps:
      - uses: actions/checkout@$SHA"

run_case service-named-with-unpinned 1 "container image postgres:16: not pinned by a sha256 digest" "$WF" "jobs:
  a:
    services:
      with:
        image: postgres:16"

run_case service-named-image-pinned 0 "action pins:" "$WF" "jobs:
  a:
    services:
      image:
        image: postgres@sha256:$DIGEST"

run_case job-named-env-input-pinned 0 "action pins:" "$WF" "jobs:
  env:
    steps:
      - uses: actions/checkout@$SHA
        with:
          image: x"

new_tree job-env-shared-anchor
put "$WF" "jobs:
  env: &a
    uses: owner/repo@v1
  b:
    steps:
      - uses: actions/checkout@$SHA
        env: *a"
expect job-env-shared-anchor 1 "uses: owner/repo@v1: not pinned by a full commit"

# Matrix dimensions are user-chosen names; the expressions that use them are still judged.
run_case matrix-dimension-named-uses 0 "action pins:" "$WF" "jobs:
  b:
    strategy:
      matrix:
        uses: [x]
    steps:
      - uses: actions/checkout@$SHA"

run_case matrix-expression-image 1 "container image \${{ matrix.image }}: not pinned by a sha256 digest" "$WF" "jobs:
  b:
    strategy:
      matrix:
        image: [node:20]
    container:
      image: \${{ matrix.image }}"

run_case declared-inputs-named-uses 0 "action pins:" "$WF" "on:
  workflow_call:
    inputs:
      uses:
        type: string
jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA"

run_case job-outputs-named-image 0 "action pins:" "$WF" "jobs:
  b:
    outputs:
      image: \${{ steps.x.outputs.image }}
    steps:
      - uses: actions/checkout@$SHA"

# Job, service and identifier names that read as schema words are still jobs and services.
run_case job-named-secrets-reusable 1 "uses: owner/repo/.github/workflows/x.yml@v1: not pinned by a full commit" "$WF" "jobs: {secrets: {uses: owner/repo/.github/workflows/x.yml@v1}}"

run_case job-named-outputs-container 1 "container image alpine:3.20: not pinned by a sha256 digest" "$WF" "jobs: {outputs: {runs-on: ubuntu-latest, container: alpine:3.20, steps: [{run: echo hi}]}}"

run_case service-named-matrix-image 1 "container image postgres:16: not pinned by a sha256 digest" "$WF" "jobs: {build: {runs-on: ubuntu-latest, services: {matrix: {image: postgres:16}}, steps: [{run: echo hi}]}}"

run_case job-named-env-unpinned-step 1 "uses: actions/checkout@v7: not pinned by a full commit" "$WF" "jobs: {env: {runs-on: ubuntu-latest, steps: [{uses: actions/checkout@v7}]}}"

run_case job-named-inputs-reusable 1 "uses: owner/repo/.github/workflows/x.yml@v1: not pinned by a full commit" "$WF" "jobs: {inputs: {uses: owner/repo/.github/workflows/x.yml@v1}}"

run_case job-named-jobs-container 1 "container image node:20: not pinned by a sha256 digest" "$WF" "jobs: {jobs: {runs-on: x, container: node:20, steps: [{run: a}]}}"

run_case job-named-services-nested-service 1 "container image redis:7: not pinned by a sha256 digest" "$WF" "jobs: {services: {runs-on: x, services: {services: {image: redis:7}}, steps: [{run: a}]}}"

# Matrix include and exclude entries are configuration maps: their keys are variable names.
run_case matrix-include-image 0 "action pins:" "$WF" "jobs:
  b:
    strategy:
      matrix:
        include:
          - image: \"node:20\"
    steps:
      - uses: actions/checkout@$SHA"

run_case matrix-exclude-uses 0 "action pins:" "$WF" "jobs:
  b:
    strategy:
      matrix:
        exclude:
          - uses: \"owner/repo@v1\"
    steps:
      - uses: actions/checkout@$SHA"

run_case matrix-include-container 0 "action pins:" "$WF" "jobs:
  b:
    strategy:
      matrix:
        include:
          - container: \"node:20\"
    steps:
      - uses: actions/checkout@$SHA"

# A nested map in an include entry is a matrix value, not a job key: the runner reads it through an expression only.
run_case matrix-include-nested-map 0 "action pins:" "$WF" "jobs:
  b:
    strategy:
      matrix:
        include:
          - x: {uses: owner/repo@v1}
    steps:
      - uses: actions/checkout@$SHA"

run_case job-named-include-uses 1 "uses: owner/repo@v1: not pinned by a full commit" "$WF" "jobs:
  include:
    uses: owner/repo@v1"

run_case job-named-exclude-container 1 "container image node:20: not pinned by a sha256 digest" "$WF" "jobs:
  exclude:
    runs-on: x
    container: node:20
    steps:
      - run: a"

run_case job-named-matrix-container 1 "container image node:20: not pinned by a sha256 digest" "$WF" "jobs:
  matrix:
    runs-on: x
    container: node:20
    steps:
      - run: a"

run_case top-level-include-uses 1 "uses: owner/repo@v1: not pinned by a full commit" "$WF" "include:
  - uses: owner/repo@v1
jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA"

# The free-form matrix entries do not reach a real reference through an anchor.
new_tree matrix-anchor-under-unknown-key
put "$WF" "x: &m {include: [{uses: owner/repo@v1}]}
jobs:
  b:
    strategy:
      matrix: *m
    steps:
      - run: a"
expect matrix-anchor-under-unknown-key 1 "uses: owner/repo@v1: not pinned by a full commit"

new_tree matrix-include-anchor-shared-with-container
put "$WF" "jobs:
  b:
    strategy:
      matrix:
        include: &c
          - container: node:20
    container: *c
    steps:
      - run: a"
expect matrix-include-anchor-shared-with-container 1 "container image node:20: not pinned by a sha256 digest"

new_tree matrix-anchor-used-as-uses
put "$WF" "jobs:
  b:
    strategy:
      matrix: &m
        include:
          - image: node:20
    steps:
      - uses: *m"
expect matrix-anchor-used-as-uses 1 "uses is not a string"

finish check-container-images
