#!/usr/bin/env bash
# Robustness: inputs that must end in one clean failure line, never a traceback.
set -euo pipefail

# shellcheck source-path=SCRIPTDIR
# shellcheck source=lib/pins-fixtures.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib/pins-fixtures.sh"

# clean_run NAME EXPECTED_RC NEEDLE: runs the checker on TREE with its output in
# a file, so a raw NUL or control byte can be counted, then asserts the output.
clean_run() {
	local name="$1" want="$2" needle="$3" rc=0 out="$WORK/out.txt" text=""
	timeout 60 python3 -I "$CHECK" "$TREE" >"$out" 2>&1 || rc=$?
	text="$(cat "$out")"
	if [ "$rc" -ne "$want" ]; then
		fail "$name" "exit $rc, expected $want; output: $text"
	elif [[ "$text" != *"$needle"* ]]; then
		fail "$name" "output lacks '$needle'; output: $text"
	elif [[ "$text" == *Traceback* ]]; then
		fail "$name" "output has a traceback"
	elif [ "$(LC_ALL=C tr -d '\n[:print:]' <"$out" | wc -c)" -ne 0 ]; then
		fail "$name" "output has raw control bytes"
	else
		pass "$name"
	fi
}

new_tree nul-in-local-reference
put "$WF" 'jobs:
  b:
    steps:
      - uses: "./tools/build\0"'
clean_run nul-in-local-reference 1 "local reference holds a control character"

new_tree nested-1000
open=""
close=""
for ((i = 0; i < 1000; i++)); do
	open+="["
	close+="]"
done
put "$WF" "jobs:
  b:
    steps: ${open}${close}"
clean_run nested-1000 1 "nested too deeply to be checked"

new_tree self-symlink-workflows
put "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA"
ln -s . "$TREE/.github/workflows/self"
expect_exact self-symlink-workflows 0 "action pins: 1 reference(s) in 1 file(s); the 1 remote one(s) are pinned by a full commit."

new_tree unenumerated-action-file
put "$WF" "jobs:
  b:
    steps:
      - uses: actions/checkout@$SHA"
put ".github/actions/x/impl.yml" "runs:
  using: composite
  steps:
    - uses: actions/checkout@v7
      shell: bash"
expect_exact unenumerated-action-file 0 "action pins: 1 reference(s) in 1 file(s); the 1 remote one(s) are pinned by a full commit."

new_tree container-esc
put "$WF" 'jobs:
  build:
    container: "alpine:3.20\x1b"'
clean_run container-esc 1 'container image alpine:3.20\x1b: not pinned by a sha256 digest'

new_tree workflow-in-subdirectory
put ".github/workflows/sub/ci.yml" "jobs:
  b:
    steps:
      - uses: actions/checkout@v7"
expect workflow-in-subdirectory 1 "uses: actions/checkout@v7: not pinned by a full commit"

finish check-pins-robustness
