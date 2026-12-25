#!/usr/bin/env bash
# A compare that cannot be read never leaves an auto-merge on: the proposal it concerns is
# withdrawn after the fresh read, the other open proposals are still judged, and the run fails.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SCRIPT="${SCRIPT:-$ROOT/scripts/ci/version-bump.sh}"
WF="$ROOT/.github/workflows/version-bump.yml"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/version-bump-compare.XXXXXX")"
trap 'rm -rf "${WORK:?}"' EXIT

passed=0
failed=0
pass() {
	passed=$((passed + 1))
	echo "ok    $1"
}

fail() {
	failed=$((failed + 1))
	echo "FAIL  $1: $2"
}

finish() {
	echo "DONE $1 $passed $failed"
	if [ "$failed" -ne 0 ]; then
		exit 1
	fi
}

# shellcheck source-path=SCRIPTDIR
# shellcheck source=lib/version-bump-fixtures.sh
source "$HERE/lib/version-bump-fixtures.sh"

BR2="chore/version-bump-6-1"
BR2_SHA="6666666666666666666666666666666666666666"

# open_case NAME AUTO: the job's open proposal #7 at BR_OLD_SHA, its auto-merge as AUTO
open_case() {
	new_case "$1"
	put "$CASE/src/data/versions.json" "$V_NEW"
	answer GET 'users/glyndor-net-bot%5Bbot%5D' '{"id":373168152}'
	open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" "$2")"
	answer POST graphql-disable '{"data":{"disablePullRequestAutoMerge":{"pullRequest":{"id":"PR_kwDOA"}}}}'
}

# open_two NAME AUTO7 AUTO8: the job's open proposals #7 and #8, their auto-merge as given
open_two() {
	open_case "$1" "$2"
	open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" "$2")" \
		"$(pr_json 8 "$BR2" Glyndor/glyndor.net 373168152 "$BR2_SHA" "$3")"
}

# ---- watch and two open proposals -------------------------------------------

# G1: two proposals, the first compare fails, the second is unfit with its auto-merge on: both are
# withdrawn, both are named, the run fails, and no auto-merge is enabled
open_two g1-first-compare-fails true true
marker GET "$RP/compare/develop...$BR" fail
compare_answer "$BR2" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script watch
expect g1-first-compare-fails 1 "more than one proposal is open (#7, #8)"
check g1-both-named out_has "#7 does not qualify: holds commits that could not be read"
check g1-both-withdrawn seq_is "$(lines disable disable)"
check g1-no-enable no_automerge

# G2: the first compare fails and its withdrawal fails too: the second is still withdrawn, and the
# first is named as possibly still on
open_two g2-withdrawal-of-first-fails true true
marker GET "$RP/compare/develop...$BR" fail
compare_answer "$BR2" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
answer POST graphql-disable '{"errors":[{"message":"boom"}]}'
then_answer POST graphql-disable '{"data":{"disablePullRequestAutoMerge":{"pullRequest":{"id":"PR_kwDOA"}}}}'
marker GET "$RP/pulls/7" fail
run_script watch
expect g2-withdrawal-of-first-fails 1 "::error::#7 does not qualify and turning its auto-merge off failed: auto-merge may still be on"
check g2-second-withdrawn seq_is "$(lines disable disable)"
check g2-named-at-the-end out_has "the auto-merge of #7 could not be turned off"

# G3: one open proposal whose compare fails, its auto-merge on: withdrawn, the run fails
open_case g3-one-compare-fails true
marker GET "$RP/compare/develop...$BR" fail
run_script watch
expect g3-one-compare-fails 1 "#7 holds commits that could not be read"
check g3-withdrawn seq_is disable

# G6: the compare fails and the fresh state says the auto-merge is off: no withdrawal is made
open_case g6-fresh-off-no-withdrawal false
marker GET "$RP/compare/develop...$BR" fail
run_script watch
expect g6-fresh-off-no-withdrawal 1 "#7 holds commits that could not be read"
check g6-no-write no_writes

# ---- propose -----------------------------------------------------------------

# G4: an update whose compare fails before the commit: withdrawn, no commit, the run fails
update_case g4-update-compare-fails "$V_OLD" true
marker GET "$RP/compare/develop...$BR" fail
run_script propose
expect g4-update-compare-fails 1 "#7 holds commits that could not be read"
check g4-withdrawn-no-commit seq_is disable

# G5: after the commit the second read of the compare fails: the auto-merge is not enabled, and it
# is withdrawn when it was on; the run fails
update_case g5-after-commit-compare-fails "$V_OLD" true
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
then_answer GET "$RP/compare/develop...$BR" 'not json'
run_script propose
expect g5-after-commit-compare-fails 1 "#7 holds commits that could not be read"
check g5-commit-then-withdrawn seq_is "$(lines graphql disable)"
check g5-no-enable no_automerge

finish version-bump-compare
