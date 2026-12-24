#!/usr/bin/env bash
# Watch and two-proposal cases of the version sync: the run with nothing to propose judges the
# job's open proposal, and more than one open proposal is judged in both modes.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SCRIPT="${SCRIPT:-$ROOT/scripts/ci/version-bump.sh}"
WF="$ROOT/.github/workflows/version-bump.yml"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/version-bump-watch.XXXXXX")"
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

# watch_case NAME AUTO: the job's open proposal #7 at BR_OLD_SHA, its auto-merge as AUTO
watch_case() {
	new_case "$1"
	put "$CASE/src/data/versions.json" "$V_NEW"
	answer GET 'users/glyndor-net-bot%5Bbot%5D' '{"id":373168152}'
	open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" "$2")"
	answer POST graphql-disable '{"data":{"disablePullRequestAutoMerge":{"pullRequest":{"id":"PR_kwDOA"}}}}'
}

# watch_two NAME AUTO7 AUTO8: the job's open proposals #7 and #8, their auto-merge as given
watch_two() {
	watch_case "$1" "$2"
	open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" "$2")" \
		"$(pr_json 8 "$BR2" Glyndor/glyndor.net 373168152 "$BR2_SHA" "$3")"
}

# ---- watch ------------------------------------------------------------------

# A1: no open proposal of the job: exit 0, silent, nothing written
new_case a1-no-proposal
put "$CASE/src/data/versions.json" "$V_NEW"
answer GET 'users/glyndor-net-bot%5Bbot%5D' '{"id":373168152}'
open_prs
run_script watch
expect a1-no-proposal 0 ""
check a1-silent [ -z "$OUT" ]
check a1-no-write no_writes

# A2: the open proposal qualifies: exit 0, one line that says it is waiting, nothing written
watch_case a2-qualifies false
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script watch
expect a2-qualifies 0 "#7 is waiting for its checks"
check a2-no-write no_writes

# A3 to A8: each of the three reasons, with the auto-merge off and on
watch_case a3-foreign-off false
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script watch
expect a3-foreign-off 1 "::error::#7 holds a commit this job did not make"
check a3-no-write no_writes

watch_case a4-foreign-on true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script watch
expect a4-foreign-on 1 "::error::#7 holds a commit this job did not make"
check a4-disabled-once seq_is disable

watch_case a5-files-off false
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json","src/other.json"]'
run_script watch
expect a5-files-off 1 "::error::#7 holds a file other than the version file"
check a5-no-write no_writes

watch_case a6-files-on true
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json","src/other.json"]'
run_script watch
expect a6-files-on 1 "::error::#7 holds a file other than the version file"
check a6-disabled-once seq_is disable

watch_case a7-count-off false
compare_answer "$BR" 373168152 19864447 true '"valid"' 21 '["src/data/versions.json"]'
run_script watch
expect a7-count-off 1 "::error::#7 holds more than 20 commits"
check a7-no-write no_writes

watch_case a8-count-on true
compare_answer "$BR" 373168152 19864447 true '"valid"' 21 '["src/data/versions.json"]'
run_script watch
expect a8-count-on 1 "::error::#7 holds more than 20 commits"
check a8-disabled-once seq_is disable

# A9 to A11: the withdrawal fails; the reread decides what the run says
watch_case a9-withdrawal-reads-on true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
answer POST graphql-disable '{"errors":[{"message":"boom"}]}'
answer GET "$RP/pulls/7" '{"auto_merge":{"enabled_by":{"id":1}}}'
run_script watch
expect a9-withdrawal-reads-on 1 "::error::#7 does not qualify and turning its auto-merge off failed: auto-merge may still be on"

watch_case a10-withdrawal-reads-off true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
answer POST graphql-disable '{"errors":[{"message":"Auto merge is not enabled on this pull request"}]}'
answer GET "$RP/pulls/7" '{"auto_merge":null}'
run_script watch
expect a10-withdrawal-reads-off 1 "::error::#7 holds a commit this job did not make"
check a10-plain-line out_has "#7: its auto-merge is already off"

watch_case a11-withdrawal-unread true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
answer POST graphql-disable '{"errors":[{"message":"boom"}]}'
marker GET "$RP/pulls/7" fail
run_script watch
expect a11-withdrawal-unread 1 "::error::#7 does not qualify and turning its auto-merge off failed: auto-merge may still be on"

# A12 to A14: two open proposals of the job, judged in watch mode
watch_two a12-two-both-fit false false
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_answer "$BR2" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script watch
expect a12-two-both-fit 1 "::error::more than one proposal is open (#7, #8); close all but one, or all: the next run opens a fresh one"
check a12-no-write no_writes

watch_two a13-two-one-unfit true false
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_answer "$BR2" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script watch
expect a13-two-one-unfit 1 "more than one proposal is open (#7, #8)"
check a13-disabled-once-the-unfit seq_is disable

watch_two a14-two-both-unfit true true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_answer "$BR2" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script watch
expect a14-two-both-unfit 1 "more than one proposal is open (#7, #8)"
check a14-disabled-each seq_is "$(lines disable disable)"

# A15: three open proposals of the job are refused before any judging
watch_two a15-three-open false false
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" false)" \
	"$(pr_json 8 "$BR2" Glyndor/glyndor.net 373168152 "$BR2_SHA" false)" \
	"$(pr_json 9 chore/version-bump-9-1 Glyndor/glyndor.net 373168152 "$BR_SHA" false)"
run_script watch
expect a15-three-open 1 "more than one proposal is open (#7, #8, #9)"
check a15-no-compare no_route "compare/"
check a15-no-write no_writes

# ---- propose with two open proposals ----------------------------------------

# P-two-1: both fit: refused, nothing written
propose_case p2-two-both-fit "$V_OLD" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" false)" \
	"$(pr_json 8 "$BR2" Glyndor/glyndor.net 373168152 "$BR2_SHA" false)"
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_answer "$BR2" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect p2-two-both-fit 1 "more than one proposal is open (#7, #8)"
check p2-no-write no_writes

# P-two-2: one does not fit and has auto-merge on: its auto-merge is turned off, nothing else
propose_case p2-two-one-unfit "$V_OLD" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" true)" \
	"$(pr_json 8 "$BR2" Glyndor/glyndor.net 373168152 "$BR2_SHA" false)"
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_answer "$BR2" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect p2-two-one-unfit 1 "more than one proposal is open (#7, #8)"
check p2-disabled-the-unfit seq_is disable

# P-two-3: both do not fit and have auto-merge on: each is turned off
propose_case p2-two-both-unfit "$V_OLD" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" true)" \
	"$(pr_json 8 "$BR2" Glyndor/glyndor.net 373168152 "$BR2_SHA" true)"
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_answer "$BR2" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect p2-two-both-unfit 1 "more than one proposal is open (#7, #8)"
check p2-disabled-each seq_is "$(lines disable disable)"

finish version-bump-watch
