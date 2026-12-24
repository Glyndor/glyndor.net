#!/usr/bin/env bash
# Version sync and proposal: the sync rewrites the version file from the latest
# releases, the proposal goes through the API, and the workflow keeps its gates.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SCRIPT="${SCRIPT:-$ROOT/scripts/ci/version-bump.sh}"
WF="$ROOT/.github/workflows/version-bump.yml"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/version-bump.XXXXXX")"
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

# ---- sync -------------------------------------------------------------------

# S1: one repository has a new tag; only its value changes, bytes kept
new_case s1
seed "$V_TWO"
answer GET repos/Glyndor/podup/releases/latest '{"tag_name":"v3.4.2"}'
answer GET repos/Glyndor/epistle/releases/latest '{"tag_name":"v0.3.4"}'
put "$CASE/expected" $'{\n\t"Glyndor/podup": "v3.4.2",\n\t"Glyndor/epistle": "v0.3.4"\n}'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s1-one-change 0 "Glyndor/podup: v3.4.1 -> v3.4.2"
check s1-bytes-and-order same_bytes "$CASE/src/data/versions.json" "$CASE/expected"
check s1-changed-1 line_in "$CASE/out" changed=1

# S2: nothing new; the file is byte-identical and changed=0
new_case s2
seed "$V_TWO"
answer GET repos/Glyndor/podup/releases/latest '{"tag_name":"v3.4.1"}'
answer GET repos/Glyndor/epistle/releases/latest '{"tag_name":"v0.3.4"}'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s2-nothing-new 0 ""
check s2-no-line-printed absent "->"
check s2-bytes-identical same_bytes "$CASE/src/data/versions.json" "$CASE/before"
check s2-changed-0 line_in "$CASE/out" changed=0

# S3: one lookup fails with a warning that names it; the other is updated
new_case s3
seed "$V_TWO"
marker GET repos/Glyndor/podup/releases/latest fail
answer GET repos/Glyndor/epistle/releases/latest '{"tag_name":"v0.3.5"}'
put "$CASE/expected" $'{\n\t"Glyndor/podup": "v3.4.1",\n\t"Glyndor/epistle": "v0.3.5"\n}'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s3-warns-and-goes-on 0 "::warning::Glyndor/podup: no latest release could be read"
check s3-error-annotation out_has "::error::Glyndor/podup: no latest release could be read; its version stays as it is"
check s3-other-updated out_has "Glyndor/epistle: v0.3.4 -> v0.3.5"
check s3-bytes same_bytes "$CASE/src/data/versions.json" "$CASE/expected"

# S4: every lookup fails; exit 1 and the file untouched
new_case s4
seed "$V_TWO"
marker GET repos/Glyndor/podup/releases/latest fail
marker GET repos/Glyndor/epistle/releases/latest fail
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s4-every-lookup-fails 1 "::error::no release could be read: the token or the network, not the projects"
check s4-file-untouched same_bytes "$CASE/src/data/versions.json" "$CASE/before"

# S5: a tag of a bad shape is skipped with a warning; its text is not printed
bad_tags=("v1\"; rm -rf /" $'v1\n2' "$(printf 'a%.0s' {1..65})" "-rf")
bad_names=(quote newline sixty-five dash)
for i in 0 1 2 3; do
	new_case "s5-${bad_names[$i]}"
	seed "$V_OLD"
	answer GET repos/Glyndor/podup/releases/latest "$(jq -cn --arg t "${bad_tags[$i]}" '{tag_name: $t}')"
	run_script sync GITHUB_OUTPUT="$CASE/out"
	expect "s5-${bad_names[$i]}-skipped" 0 "::warning::Glyndor/podup: the latest tag is not a version this page shows"
	check "s5-${bad_names[$i]}-tag-not-printed" absent "${bad_tags[$i]}"
	check "s5-${bad_names[$i]}-file-untouched" same_bytes "$CASE/src/data/versions.json" "$CASE/before"
done

# S6: dashboard@1.5.0 and 6.2.1+r8 are accepted
new_case s6
seed $'{\n\t"Glyndor/helmly": "v0.0.1",\n\t"Glyndor/epistle": "v0.0.1"\n}'
answer GET repos/Glyndor/helmly/releases/latest '{"tag_name":"dashboard@1.5.0"}'
answer GET repos/Glyndor/epistle/releases/latest '{"tag_name":"6.2.1+r8"}'
put "$CASE/expected" $'{\n\t"Glyndor/helmly": "dashboard@1.5.0",\n\t"Glyndor/epistle": "6.2.1+r8"\n}'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s6-accepted 0 "Glyndor/helmly: v0.0.1 -> dashboard@1.5.0"
check s6-plus-accepted out_has "Glyndor/epistle: v0.0.1 -> 6.2.1+r8"
check s6-bytes same_bytes "$CASE/src/data/versions.json" "$CASE/expected"

# S7: a file that is not a map of Glyndor repositories to tags stops before any call
s7_names=(array number other-owner dot-dot parent-dot dot-only)
s7_files=('[]' '{"Glyndor/podup": 3}' '{"Other/repo": "v1"}' '{"Glyndor/../x": "v1"}' '{"Glyndor/..": "v1"}' '{"Glyndor/.": "v1"}')
for i in 0 1 2 3 4 5; do
	new_case "s7-${s7_names[$i]}"
	seed "${s7_files[$i]}"
	run_script sync GITHUB_OUTPUT="$CASE/out"
	expect "s7-${s7_names[$i]}" 1 "::error::src/data/versions.json is not a map of Glyndor repositories to tags"
	check "s7-${s7_names[$i]}-no-call" no_log
done

# S8: a call that outlasts API_TIMEOUT ends the run fast and counts as unread
new_case s8
seed "$V_OLD"
marker GET repos/Glyndor/podup/releases/latest sleep
start="$(date +%s%N)"
run_script sync API_TIMEOUT=1 GITHUB_OUTPUT="$CASE/out"
end="$(date +%s%N)"
elapsed_ms=$(((end - start) / 1000000))
expect s8-timeout-counts-unread 1 "::error::no release could be read: the token or the network, not the projects"
check s8-ends-under-4s [ "$elapsed_ms" -lt 4000 ]

# S9: without GITHUB_OUTPUT the run still succeeds
new_case s9
seed "$V_OLD"
answer GET repos/Glyndor/podup/releases/latest '{"tag_name":"v3.4.2"}'
run_script sync
expect s9-no-github-output 0 "Glyndor/podup: v3.4.1 -> v3.4.2"

# ---- propose ----------------------------------------------------------------

# P1: the base's copy equals the file; nothing is written
propose_case p1-base-equals-file "$V_NEW" "$V_NEW"
run_script propose
expect p1-nothing-to-propose 0 "nothing to propose"
check p1-last-line last_line_is "nothing to propose"
check p1-no-write-no-graphql no_writes

# P2: no proposal and no branch: create the ref, commit, open, label
propose_case p2-new-proposal "$V_OLD" "$V_NEW"
run_script propose
expect p2-opened 0 "opened #7"
check p2-last-line last_line_is "opened #7"
check p2-call-order seq_is "$(lines "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels")"
commit_body
check p2-branch field_is '.variables.input.branch.branchName' 'chore/version-bump'
check p2-repository field_is '.variables.input.branch.repositoryNameWithOwner' 'Glyndor/glyndor.net'
check p2-expected-head field_is '.variables.input.expectedHeadOid' "$BASE_SHA"
check p2-path field_is '.variables.input.fileChanges.additions[0].path' 'src/data/versions.json'
check p2-contents-decode contents_match
check p2-headline field_is '.variables.input.message.headline' 'chore: bump project versions'
check p2-signoff field_is '.variables.input.message.body' 'Signed-off-by: glyndor-net-bot[bot] <373168152+glyndor-net-bot[bot]@users.noreply.github.com>'

# P3: no proposal, a stale branch whose head is the job's own verified commit: deleted, recreated
propose_case p3-branch-exists "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BR_OLD_SHA\"}}"
commit_answer "$BR_OLD_SHA" 373168152 true
run_script propose
expect p3-recreated 0 "opened #7"
check p3-delete-before-create seq_is "$(lines "DELETE $RP/git/refs/heads/chore/version-bump" "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels")"

# P3b: the stale branch's head equals base_sha: deleted without reading the commit
propose_case p3b-head-is-base "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BASE_SHA\"}}"
run_script propose
expect p3b-deleted-at-base 0 "opened #7"
check p3b-no-commit-read no_route "commits/"
check p3b-delete-before-create seq_is "$(lines "DELETE $RP/git/refs/heads/chore/version-bump" "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels")"

# P16: a stale branch whose commit the bot's id made but GitHub does not verify: refused, nothing written
propose_case p16-unverified "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BR_OLD_SHA\"}}"
commit_answer "$BR_OLD_SHA" 373168152 false
run_script propose
expect p16-unverified 1 "::error::the branch chore/version-bump holds a commit this job did not make; it is left alone"
check p16-no-write no_writes

# P17: a stale branch whose commit another id made, though verified: refused, nothing written
propose_case p17-other-author "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BR_OLD_SHA\"}}"
commit_answer "$BR_OLD_SHA" 999 true
run_script propose
expect p17-other-author 1 "::error::the branch chore/version-bump holds a commit this job did not make; it is left alone"
check p17-no-write no_writes

# P18: the commit read fails: one error line, nothing written
propose_case p18-commit-read-fails "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BR_OLD_SHA\"}}"
marker GET "$RP/commits/$BR_OLD_SHA" fail
run_script propose
expect p18-commit-read-fails 1 "::error::reading the commit on chore/version-bump failed"
check p18-no-write no_writes

# P18b: the bot's id read fails while checking the stale branch: nothing written
propose_case p18b-id-read-fails "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BR_OLD_SHA\"}}"
marker GET 'users/glyndor-net-bot%5Bbot%5D' fail
run_script propose
expect p18b-id-read-fails 1 "::error::reading the bot's identity failed"
check p18b-no-write no_writes

# P18c: the branch read fails with something other than "not found": stop, no delete
propose_case p18c-probe-fails "$V_OLD" "$V_NEW"
marker GET "$RP/git/ref/heads/chore/version-bump" fail
run_script propose
expect p18c-probe-fails 1 "::error::reading chore/version-bump failed"
check p18c-no-write no_writes

# P4: an open proposal whose branch holds the same file: label only
propose_case p4-open-same "$V_OLD" "$V_NEW"
open_proposal "$V_NEW"
run_script propose
expect p4-already-proposed 0 "already proposed in #7"
check p4-last-line last_line_is "already proposed in #7"
check p4-only-label seq_is "$(lines "POST $RP/issues/7/labels")"

# P5: an open proposal whose branch holds other content: commit on the branch head
propose_case p5-open-other "$V_OLD" "$V_NEW"
open_proposal "$V_BRANCH"
commit_answer "$BR_SHA" 373168152 true
run_script propose
expect p5-updated 0 "updated #7"
check p5-last-line last_line_is "updated #7"
check p5-only-graphql seq_is "graphql"
commit_body
check p5-expected-head field_is '.variables.input.expectedHeadOid' "$BR_SHA"

# P19: an open proposal whose head is a commit this job did not make: refused, nothing written
propose_case p19-open-foreign-head "$V_OLD" "$V_NEW"
open_proposal "$V_BRANCH"
commit_answer "$BR_SHA" 999 true
run_script propose
expect p19-open-foreign-head 1 "::error::#7 holds a commit this job did not make; it is left alone"
check p19-no-write no_writes

# P6: the commit answer carries errors and no oid
propose_case p6-refused "$V_OLD" "$V_NEW"
answer POST graphql '{"errors":[{"message":"refused"}]}'
run_script propose
expect p6-refused 1 "::error::the commit on chore/version-bump was refused"
check p6-no-pull-request seq_is "$(lines "POST $RP/git/refs" graphql)"

# P7: opening the pull request fails
propose_case p7-pull-fails "$V_OLD" "$V_NEW"
marker POST "$RP/pulls" fail
run_script propose
expect p7-pull-fails 1 "::error::opening the pull request failed"

# P8: the label call fails after the pull request is open
propose_case p8-label-fails "$V_OLD" "$V_NEW"
marker POST "$RP/issues/7/labels" fail
run_script propose
expect p8-label-fails 1 "::error::#7 is open but could not be labelled"

# P9: the open-proposal query names the owner:branch head and the base
propose_case p9-query "$V_OLD" "$V_NEW"
run_script propose
check p9-head-and-base log_has "$RP/pulls?state=open&base=develop&head=Glyndor:chore/version-bump"

# P10: refused before any call
refuse_case p10-repo-x REPO=x
refuse_case p10-branch-develop BRANCH=develop
refuse_case p10-branch-main BRANCH=main
refuse_case p10-branch-dash BRANCH=-x
refuse_case p10-branch-equals-base BASE=feature/x BRANCH=feature/x
refuse_case p10-file-absent FILE=missing.json
refuse_case p10-base-query 'BASE=develop&per_page=100'
refuse_case p10-branch-dot-dot 'BRANCH=../heads/develop'

# P13: a branch that the job may not write is refused before any call
refuse_case p13-branch-space BRANCH="a b"
refuse_case p13-branch-colon BRANCH="a:b"

# P11: the token is never printed on a successful run
propose_case p11-token-not-printed "$V_OLD" "$V_NEW"
run_script propose
check p11-token-absent absent "$TOKEN"

# P12: the bot's id is not digits; refused before the commit
propose_case p12-bot-id-not-digits "$V_OLD" "$V_NEW"
answer GET 'users/glyndor-net-bot%5Bbot%5D' '{"id":"abc"}'
run_script propose
expect p12-id-refused 1 "::error::reading the bot's identity failed"
check p12-no-commit no_graphql

# P14: an answer that is not a number is refused
propose_case p14-open-not-a-number "$V_OLD" "$V_NEW"
answer GET "$RP/pulls?state=open&base=develop&head=Glyndor:chore/version-bump" '[{"number":"7; DROP"}]'
run_script propose
expect p14-open-not-a-number 1 "::error::reading the open proposals failed"

propose_case p14-pr-not-a-number "$V_OLD" "$V_NEW"
answer POST "$RP/pulls" '{"number":"7; DROP"}'
run_script propose
expect p14-pr-not-a-number 1 "::error::opening the pull request failed"

# P15: a sha the API returns that is not 40 lower-case hexadecimal characters is refused
propose_case p15-base-sha-invalid "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/develop" '{"object":{"sha":"a b"}}'
run_script propose
expect p15-base-sha-invalid 1 "::error::reading develop failed"

propose_case p15-head-sha-invalid "$V_OLD" "$V_NEW"
open_proposal "$V_BRANCH"
answer GET "$RP/git/ref/heads/chore/version-bump" '{"object":{"sha":"a b"}}'
run_script propose
expect p15-head-sha-invalid 1 "::error::reading chore/version-bump failed"

propose_case p15-commit-oid-invalid "$V_OLD" "$V_NEW"
answer POST graphql '{"data":{"createCommitOnBranch":{"commit":{"oid":"not-a-sha"}}}}'
run_script propose
expect p15-commit-oid-invalid 1 "::error::the commit on chore/version-bump was refused"

# ---- workflow ---------------------------------------------------------------

# W1: the workflow-level permissions are exactly contents: read
check w1-permissions-contents-read [ "$(top_block permissions)" = "  contents: read" ]

# W2: the checkout runs develop without stored credentials
check w2-checkout-ref has "$(step '- uses: actions/checkout@')" 'ref: develop'
check w2-checkout-no-credentials has "$(step '- uses: actions/checkout@')" 'persist-credentials: false'

# W3: the app step and the proposal run only when the sync changed the file
check w3-app-gated has "$(step '- name: Mint a token')" "if: steps.sync.outputs.changed == '1'"
check w3-propose-gated has "$(step '- name: Propose the change')" "if: steps.sync.outputs.changed == '1'"

# W4: the proposal runs as the app; the sync reads with the workflow token
# shellcheck disable=SC2016 # the expressions are GitHub's, written literally
check w4-propose-app-token has "$(step '- name: Propose the change')" 'GH_TOKEN: ${{ steps.app.outputs.token }}'
# shellcheck disable=SC2016
check w4-sync-workflow-token has "$(step '- name: Read the latest release')" 'GH_TOKEN: ${{ github.token }}'

# W5: no run: line holds a GitHub expression
check w5-no-expression-in-run no_expr_in_run

# W6: the app asks for contents and pull requests, and nothing else
check w6-app-permissions [ "$(app_perms)" = "$(lines "permission-contents: write" "permission-pull-requests: write")" ]

# W7: the job caps every API call at 10 seconds, the bound the header of the script states
check w7-api-timeout has "$(cat "$WF")" 'API_TIMEOUT: "10"'

finish version-bump
