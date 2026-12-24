# shellcheck shell=bash
# shellcheck disable=SC2034 # the variables here are read by the suites that source this file
# Shared fixtures for the pin-check suites. Sourced, not executed: it builds a
# throwaway work directory, runs the checker on trees, and counts the results.

HERE_LIB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE_LIB/../../.." && pwd)"
CHECK="$ROOT/scripts/ci/check-action-pins.py"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/check-action-pins.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

passed=0
failed=0
TREE=""
WF=".github/workflows/ci.yml"
SHA="3d3c42e5aac5ba805825da76410c181273ba90b1"
DIGEST="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"

pass() {
	passed=$((passed + 1))
	echo "ok    $1"
}

fail() {
	failed=$((failed + 1))
	echo "FAIL  $1: $2"
}

# new_tree NAME: an empty tree for the following put and expect calls
new_tree() {
	TREE="$WORK/$1"
	mkdir -p "$TREE"
}

# put RELPATH CONTENT: writes one file into TREE
put() {
	mkdir -p "$TREE/$(dirname "$1")"
	printf '%s\n' "$2" >"$TREE/$1"
}

# expect NAME EXPECTED_RC NEEDLE [FORBIDDEN]: runs the checker on TREE
expect() {
	local name="$1" want="$2" needle="$3" forbidden="${4:-}" rc=0 out=""
	out="$(timeout 60 python3 -I "$CHECK" "$TREE" 2>&1)" || rc=$?
	if [ "$rc" -ne "$want" ]; then
		fail "$name" "exit $rc, expected $want; output: $out"
	elif [[ "$out" != *"$needle"* ]]; then
		fail "$name" "output lacks '$needle'; output: $out"
	elif [ -n "$forbidden" ] && [[ "$out" == *"$forbidden"* ]]; then
		fail "$name" "output contains forbidden text; output: $out"
	else
		pass "$name"
	fi
}

# expect_exact NAME EXPECTED_RC LINE: the whole output must be LINE
expect_exact() {
	local name="$1" want="$2" line="$3" rc=0 out=""
	out="$(timeout 60 python3 -I "$CHECK" "$TREE" 2>&1)" || rc=$?
	if [ "$rc" -ne "$want" ] || [ "$out" != "$line" ]; then
		fail "$name" "exit $rc, expected $want; output: $out"
	else
		pass "$name"
	fi
}

# run_case NAME EXPECTED_RC NEEDLE RELPATH CONTENT
run_case() {
	new_tree "$1"
	put "$4" "$5"
	expect "$1" "$2" "$3"
}

UNPINNED_ACTION="runs:
  using: composite
  steps:
    - uses: actions/checkout@v7
      shell: bash"

PINNED_ACTION="runs:
  using: composite
  steps:
    - uses: actions/checkout@$SHA
      shell: bash"

# finish NAME: prints the DONE line and exits 1 when any case failed
finish() {
	echo "DONE $1 $passed $failed"
	if [ "$failed" -ne 0 ]; then
		exit 1
	fi
}
