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
check s3-no-error-annotation absent "::error::"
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

# S10: a version file with more repositories than one run may read is refused before any call
new_case s10
seed "$(jq -n '[range(30) | {("Glyndor/r\(.)"): "v1"}] | add')"
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s10-too-many 1 "::error::the version file lists more repositories than this job may read"
check s10-no-call no_log

# S11: sync refuses a FILE other than the version file before reading it
new_case s11
seed "$V_OLD"
mkdir -p "$CASE/.github/workflows"
put "$CASE/.github/workflows/version-bump.yml" "$V_OLD"
run_script sync FILE=.github/workflows/version-bump.yml
expect s11-foreign-file 1 "::error::FILE is not the version file"
check s11-no-call no_log

# S12: a project with no published release (HTTP 404 on the latest release): one plain line, its
# version stays as it is, no warning and no error annotation; the other project is updated
new_case s12-no-release
seed "$V_TWO"
marker GET repos/Glyndor/podup/releases/latest notfound
answer GET repos/Glyndor/epistle/releases/latest '{"tag_name":"v0.3.5"}'
put "$CASE/expected" $'{\n\t"Glyndor/podup": "v3.4.1",\n\t"Glyndor/epistle": "v0.3.5"\n}'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s12-no-release 0 "Glyndor/podup: has no published release; its version stays as it is"
check s12-no-warning absent "::warning::"
check s12-no-error absent "::error::"
check s12-bytes same_bytes "$CASE/src/data/versions.json" "$CASE/expected"

# S13: a read that fails for another reason (HTTP 500): the warning stays, the run is green, the
# other project is updated, and no error annotation is written
new_case s13-read-fails
seed "$V_TWO"
marker GET repos/Glyndor/podup/releases/latest fail
answer GET repos/Glyndor/epistle/releases/latest '{"tag_name":"v0.3.5"}'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s13-read-fails 0 "::warning::Glyndor/podup: no latest release could be read"
check s13-no-error absent "::error::"
check s13-other-updated out_has "Glyndor/epistle: v0.3.4 -> v0.3.5"

# S14: the read answers, but the body holds no tag: a warning, the run is green
new_case s14-body-unexpected
seed "$V_TWO"
answer GET repos/Glyndor/podup/releases/latest '{"tag_name":null}'
answer GET repos/Glyndor/epistle/releases/latest '{"tag_name":"v0.3.4"}'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s14-body-unexpected 0 "::warning::Glyndor/podup: no latest release could be read"
check s14-no-error absent "::error::"

# S15: no project has a published release: every one is a plain line, the run is green, and
# nothing changes
new_case s15-no-releases
seed "$V_TWO"
marker GET repos/Glyndor/podup/releases/latest notfound
marker GET repos/Glyndor/epistle/releases/latest notfound
run_script sync GITHUB_OUTPUT="$CASE/out"
expect s15-no-releases 0 "Glyndor/epistle: has no published release; its version stays as it is"
check s15-no-warning absent "::warning::"
check s15-no-error absent "::error::"
check s15-changed-0 line_in "$CASE/out" changed=0

# ---- propose ----------------------------------------------------------------

# P1: the base's copy equals the file; nothing is written
propose_case p1-base-equals-file "$V_NEW" "$V_NEW"
run_script propose
expect p1-nothing-to-propose 0 "nothing to propose"
check p1-last-line last_line_is "nothing to propose"
check p1-no-write no_writes

# N1: no open proposal: the ref, the commit, the pull request, the label, the compare, auto-merge
propose_case n1-new-proposal "$V_OLD" "$V_NEW"
run_script propose
expect n1-opened 0 "opened #7"
check n1-last-line last_line_is "opened #7"
check n1-call-order seq_is "$(lines "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels" automerge)"
check n1-ref-is-run-branch log_has "ref=refs/heads/$BR"
check n1-compare-asked log_has "$RP/compare/develop...$BR"
commit_body
check n1-commit-base field_is '.variables.input.expectedHeadOid' "$BASE_SHA"
check n1-commit-branch field_is '.variables.input.branch.branchName' "$BR"
check n1-commit-path field_is '.variables.input.fileChanges.additions[0].path' 'src/data/versions.json'
check n1-contents-decode contents_match
check n1-signoff field_is '.variables.input.message.body' 'Signed-off-by: glyndor-net-bot[bot] <373168152+glyndor-net-bot[bot]@users.noreply.github.com>'
check n1-auto-head auto_is '.variables.input.expectedHeadOid' "$OID"
check n1-auto-pr auto_is '.variables.input.pullRequestId' 'PR_kwDOA'
check n1-auto-method auto_is '.variables.input.mergeMethod' 'SQUASH'
check n1-auto-headline auto_is '.variables.input.commitHeadline' 'chore: bump project versions (#7)'

# N2: the ref answers an error (it exists or is refused): one error line, no further write
propose_case n2-create-refused "$V_OLD" "$V_NEW"
marker POST "$RP/git/refs" fail
run_script propose
expect n2-create-refused 1 "::error::creating $BR failed"
check n2-only-create seq_is "POST $RP/git/refs"

# N3: the run's numbers are required before any call
for v in GITHUB_RUN_ID= GITHUB_RUN_ID=x GITHUB_RUN_ATTEMPT=; do
	propose_case "n3-${v//[^A-Za-z0-9]/-}" "$V_OLD" "$V_NEW"
	run_script propose "$v"
	expect "n3-${v//[^A-Za-z0-9]/-}" 1 "::error::GITHUB_RUN_ID and GITHUB_RUN_ATTEMPT must be the run's numbers"
	check "n3-${v//[^A-Za-z0-9]/-}-no-call" no_log
done

# U1: an open proposal of the job, its branch at the old content: the commit on its head, auto-merge
update_case u1-own-updated "$V_OLD"
run_script propose
expect u1-updated 0 "updated #7"
check u1-last-line last_line_is "updated #7"
check u1-writes seq_is "$(lines graphql automerge)"
commit_body
check u1-commit-on-head field_is '.variables.input.expectedHeadOid' "$BR_OLD_SHA"
check u1-auto-on-the-commit auto_is '.variables.input.expectedHeadOid' "$OID"

# U2 to U6: the four-field test of the job's own commit refuses each other shape, with no write
update_case u2-committer-other "$V_OLD"
compare_answer "$BR" 373168152 999 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect u2-committer-other 1 "::error::#7 holds a commit this job did not make"
check u2-no-write no_writes

update_case u3-not-verified "$V_OLD"
compare_answer "$BR" 373168152 19864447 false '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect u3-not-verified 1 "::error::#7 holds a commit this job did not make"
check u3-no-write no_writes

update_case u4-reason-unsigned "$V_OLD"
compare_answer "$BR" 373168152 19864447 true '"unsigned"' 1 '["src/data/versions.json"]'
run_script propose
expect u4-reason-unsigned 1 "::error::#7 holds a commit this job did not make"
check u4-no-write no_writes

update_case u5-reason-bad-email "$V_OLD"
compare_answer "$BR" 373168152 19864447 true '"bad_email"' 1 '["src/data/versions.json"]'
run_script propose
expect u5-reason-bad-email 1 "::error::#7 holds a commit this job did not make"
check u5-no-write no_writes

update_case u6-author-other "$V_OLD"
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect u6-author-other 1 "::error::#7 holds a commit this job did not make"
check u6-no-write no_writes

# U7: more than 20 commits: refused, nothing written
update_case u7-too-many "$V_OLD"
compare_answer "$BR" 373168152 19864447 true '"valid"' 21 '["src/data/versions.json"]'
run_script propose
expect u7-too-many 1 "::error::#7 holds more than 20 commits"
check u7-no-write no_writes

# U8: the pull request also holds a second file: refused before any write, with the reason
update_case u8-second-file "$V_OLD"
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json","src/other.json"]'
run_script propose
expect u8-second-file 1 "::error::#7 holds a file other than the version file"
check u8-no-write no_writes

# U18: the proposal already holds FILE, but its branch also holds a commit the job did not make:
# refused, no auto-merge
update_case u18-already-proposed-foreign "$V_NEW"
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect u18-already-proposed-foreign 1 "::error::#7 holds a commit this job did not make"
check u18-no-auto-merge no_automerge
check u18-no-write no_writes

# U19: the base's copy cannot be read: refused before any write
propose_case u19-base-copy-unreadable "$V_OLD" "$V_NEW"
marker GET "$RP/contents/src/data/versions.json?ref=$BASE_SHA" fail
run_script propose
expect u19-base-copy-unreadable 1 "::error::reading src/data/versions.json failed"
check u19-no-write no_writes

# U20: a compare whose commit count is not a number is refused
update_case u20-compare-count-invalid "$V_OLD"
answer GET "$RP/compare/develop...$BR" '{"total_commits":"many","commits":[],"files":[]}'
run_script propose
expect u20-compare-count-invalid 1 "::error::reading the commits of $BR failed"
check u20-no-write no_writes

# U21: a proposal whose branch holds no commit is refused
update_case u21-no-commits "$V_OLD"
answer GET "$RP/compare/develop...$BR" '{"total_commits":0,"commits":[],"files":[]}'
run_script propose
expect u21-no-commits 1 "::error::#7 holds a commit this job did not make"
check u21-no-write no_writes

# U22: an unknown command is refused with the usage line, it does not exit 0
new_case u22-usage
seed "$V_OLD"
run_script sync-and-propose
expect u22-usage 1 "::error::usage: version-bump.sh sync|propose|watch"
check u22-no-call no_log

# U23: the version file is absent from the tree: the absence is what refuses (the allow-list passes)
propose_case u23-file-absent "$V_OLD" "$V_NEW"
rm -- "$CASE/src/data/versions.json"
run_script propose
expect u23-file-absent 1 "::error::src/data/versions.json is absent"
check u23-no-call no_log

# U24: the commit adds one: the second read of the compare counts 21, refused after the commit
update_case u24-count-after-commit "$V_OLD"
compare_answer "$BR" 373168152 19864447 true '"valid"' 20 '["src/data/versions.json"]'
compare_then "$BR" 373168152 19864447 true '"valid"' 21 '["src/data/versions.json"]'
run_script propose
expect u24-count-after-commit 1 "::error::#7 holds more than 20 commits"
check u24-commit-then-no-auto seq_is graphql

# D0 to D5: the auto-merge was on before the run and the proposal does not qualify: it is turned
# off once, then the run fails; with the disable failing, the error says auto-merge may be on
update_case d0-foreign-after-commit "$V_OLD" true
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_then "$BR" 999 19864447 true '"valid"' 2 '["src/data/versions.json"]'
run_script propose
expect d0-foreign-after-commit 1 "::error::#7 holds a commit this job did not make"
check d0-commit-then-disabled-once seq_is "$(lines graphql disable)"

update_case d1-foreign-before-commit "$V_OLD" true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect d1-foreign-before-commit 1 "::error::#7 holds a commit this job did not make"
check d1-disabled-once seq_is disable

update_case d2-second-file-after-commit "$V_OLD" true
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
compare_then "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json","src/other.json"]'
run_script propose
expect d2-second-file-after-commit 1 "::error::#7 holds a file other than the version file"
check d2-commit-then-disabled-once seq_is "$(lines graphql disable)"

update_case d3-count-after-commit "$V_OLD" true
compare_answer "$BR" 373168152 19864447 true '"valid"' 20 '["src/data/versions.json"]'
compare_then "$BR" 373168152 19864447 true '"valid"' 21 '["src/data/versions.json"]'
run_script propose
expect d3-count-after-commit 1 "::error::#7 holds more than 20 commits"
check d3-commit-then-disabled-once seq_is "$(lines graphql disable)"

update_case d4-already-proposed-foreign "$V_NEW" true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect d4-already-proposed-foreign 1 "::error::#7 holds a commit this job did not make"
check d4-disabled-once seq_is disable

update_case d5-disable-fails "$V_OLD" true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
answer POST graphql-disable '{"errors":[{"message":"not allowed"}]}'
marker GET "$RP/pulls/7" fail
run_script propose
expect d5-disable-fails 1 "::error::#7 does not qualify and turning its auto-merge off failed: auto-merge may still be on"
check d5-one-attempt seq_is disable
check d5-state-read-once log_has "$RP/pulls/7"

# D6: the withdrawal is refused because the auto-merge was already turned off: the reread says
# so, one plain line, and the run still fails with the reason
update_case d6-already-off "$V_OLD" true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
answer POST graphql-disable '{"errors":[{"message":"Auto merge is not enabled on this pull request"}]}'
answer GET "$RP/pulls/7" '{"auto_merge":{"enabled_by":{"id":1}}}'
then_answer GET "$RP/pulls/7" '{"auto_merge":null}'
run_script propose
expect d6-already-off 1 "::error::#7 holds a commit this job did not make"
check d6-plain-line out_has "#7: its auto-merge is already off"
check d6-one-withdrawal seq_is disable

# D7: the withdrawal fails and the reread says the auto-merge is still on: the error says so
update_case d7-still-on "$V_OLD" true
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
answer POST graphql-disable '{"errors":[{"message":"boom"}]}'
answer GET "$RP/pulls/7" '{"auto_merge":{"enabled_by":{"id":1}}}'
run_script propose
expect d7-still-on 1 "::error::#7 does not qualify and turning its auto-merge off failed: auto-merge may still be on"
check d7-one-withdrawal seq_is disable

# U25: nothing to propose, but the open proposal holds a commit the job did not make: refused,
# and its auto-merge is turned off first
propose_case u25-nothing-propose-foreign "$V_NEW" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" true)"
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect u25-nothing-propose-foreign 1 "::error::#7 holds a commit this job did not make"
check u25-disabled-once seq_is disable

# U26: nothing to propose and the open proposal qualifies: nothing is written
propose_case u26-nothing-propose-ok "$V_NEW" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" true)"
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect u26-nothing-propose-ok 0 "nothing to propose"
check u26-no-write no_writes

# U28 to U31: the update path with the auto-merge already on moves it to the new head; when the
# enable is refused, the state is read again and the run says what is true
update_case u28-update-autoon "$V_OLD" true
run_script propose
expect u28-update-autoon 0 "updated #7"
check u28-commit-then-enable seq_is "$(lines graphql automerge)"

update_case u29-enable-refused-still-on "$V_OLD" true
answer POST graphql-automerge '{"errors":[{"message":"Auto merge is already enabled"}]}'
answer GET "$RP/pulls/7" '{"auto_merge":{"enabled_by":{"id":1}}}'
run_script propose
expect u29-enable-refused-still-on 1 "::error::#7 is open, its auto-merge could not be moved to the new head, and the auto-merge that was on is still on"

update_case u30-enable-refused-off "$V_OLD" true
answer POST graphql-automerge '{"errors":[{"message":"nope"}]}'
answer GET "$RP/pulls/7" '{"auto_merge":null}'
run_script propose
expect u30-enable-refused-off 1 "::error::#7 is open but auto-merge could not be enabled"

update_case u31-enable-refused-unread "$V_OLD" true
answer POST graphql-automerge '{"errors":[{"message":"nope"}]}'
marker GET "$RP/pulls/7" fail
run_script propose
expect u31-enable-refused-unread 1 "::error::#7 is open, its auto-merge could not be moved to the new head, and its state could not be read: auto-merge may still be on"

# P12: a new proposal whose compare refuses: the ref, the commit, the pull request and the label
# are written first, then the run fails with the reason
propose_case p12-new-refused "$V_OLD" "$V_NEW"
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect p12-new-refused 1 "::error::#7 holds a commit this job did not make"
check p12-writes-before-the-refusal seq_is "$(lines "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels")"

# C2: the listing says the auto-merge is off, but it is on: an update that refuses reads it again
# and withdraws it
update_case c2-listed-off-really-on "$V_OLD" false
answer GET "$RP/pulls/7" '{"auto_merge":{"enabled_by":{"id":1}}}'
compare_answer "$BR" 999 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect c2-listed-off-really-on 1 "::error::#7 holds a commit this job did not make"
check c2-disabled seq_is disable

# P24: the base is the job's own branch: any other is refused before any call
refuse_case p24-base-main BASE=main
refuse_case p24-base-other BASE=release/2026

# U9: the branch already holds FILE: label, auto-merge for its head, already proposed
update_case u9-already-proposed "$V_NEW"
run_script propose
expect u9-already-proposed 0 "already proposed in #7"
check u9-last-line last_line_is "already proposed in #7"
check u9-auto-merge seq_is "automerge"
check u9-auto-on-its-head auto_is '.variables.input.expectedHeadOid' "$BR_OLD_SHA"

# U10: auto-merge already on for the head: nothing to enable
update_case u10-already-enabled "$V_NEW" true
run_script propose
expect u10-already-enabled 0 "already proposed in #7"
check u10-no-write no_writes

# U11: the auto-merge request is refused: one error line
update_case u11-automerge-refused "$V_OLD"
answer POST graphql-automerge '{"errors":[{"message":"not allowed"}]}'
run_script propose
expect u11-automerge-refused 1 "::error::#7 is open but auto-merge could not be enabled"
check u11-commit-then-refused seq_is "$(lines graphql automerge)"

# U12: two open proposals of the job: refused, nothing written
propose_case u12-two-open "$V_OLD" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" false)" "$(pr_json 8 chore/version-bump-6-1 Glyndor/glyndor.net 373168152 "$BR_SHA" false)"
compare_answer "chore/version-bump-6-1" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
run_script propose
expect u12-two-open 1 "::error::more than one proposal is open (#7, #8); close all but one, or all: the next run opens a fresh one"
check u12-no-write no_writes

# U13 to U15: a pull request from a fork, by another user, or on another branch is not the job's: a new proposal
propose_case u13-fork-ignored "$V_OLD" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Other/fork 373168152 "$BR_OLD_SHA" false)"
run_script propose
expect u13-fork-ignored 0 "opened #7"
check u13-new-path seq_is "$(lines "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels" automerge)"

propose_case u14-other-user-ignored "$V_OLD" "$V_NEW"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 999 "$BR_OLD_SHA" false)"
run_script propose
expect u14-other-user-ignored 0 "opened #7"
check u14-new-path seq_is "$(lines "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels" automerge)"

propose_case u15-other-branch-ignored "$V_OLD" "$V_NEW"
open_prs "$(pr_json 7 release/2026 Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" false)"
run_script propose
expect u15-other-branch-ignored 0 "opened #7"
check u15-new-path seq_is "$(lines "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels" automerge)"

# U16: the compare cannot be read: refused, nothing written
update_case u16-compare-unreadable "$V_OLD"
marker GET "$RP/compare/develop...$BR" fail
run_script propose
expect u16-compare-unreadable 1 "::error::reading the commits of $BR failed"
check u16-no-write no_writes

# U17: a listed head sha of the wrong shape is refused
update_case u17-head-sha-invalid "$V_OLD"
open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "a b" false)"
run_script propose
expect u17-head-sha-invalid 1 "::error::reading the open proposals failed"
check u17-no-write no_writes

# P-cases: the reads and writes of a new proposal that can fail
propose_case p6-commit-refused "$V_OLD" "$V_NEW"
answer POST graphql '{"errors":[{"message":"refused"}]}'
run_script propose
expect p6-commit-refused 1 "::error::the commit on $BR was refused"
check p6-no-pull-request seq_is "$(lines "POST $RP/git/refs" graphql)"

propose_case p7-pull-fails "$V_OLD" "$V_NEW"
marker POST "$RP/pulls" fail
run_script propose
expect p7-pull-fails 1 "::error::opening the pull request failed"

propose_case p8-label-fails "$V_OLD" "$V_NEW"
marker POST "$RP/issues/7/labels" fail
run_script propose
expect p8-label-fails 1 "::error::#7 is open but could not be labelled"

propose_case p9-query "$V_OLD" "$V_NEW"
run_script propose
check p9-open-query log_has "$RP/pulls?state=open&base=develop&per_page=100"

propose_case p11-token-not-printed "$V_OLD" "$V_NEW"
run_script propose
check p11-token-absent absent "$TOKEN"

propose_case p12-bot-id-not-digits "$V_OLD" "$V_NEW"
answer GET 'users/glyndor-net-bot%5Bbot%5D' '{"id":"abc"}'
run_script propose
expect p12-id-refused 1 "::error::reading the bot's identity failed"
check p12-no-write no_writes

propose_case p13-list-fails "$V_OLD" "$V_NEW"
marker GET "$RP/pulls?state=open&base=develop&per_page=100" fail
run_script propose
expect p13-list-fails 1 "::error::reading the open proposals failed"
check p13-no-write no_writes

propose_case p14-list-number-not-a-number "$V_OLD" "$V_NEW"
answer GET "$RP/pulls?state=open&base=develop&per_page=100" '[{"number":"7; DROP","head":{"ref":"x","repo":{"full_name":"Other/x"}},"user":{"id":1}}]'
run_script propose
expect p14-list-number-not-a-number 1 "::error::reading the open proposals failed"

propose_case p14b-pr-number-not-a-number "$V_OLD" "$V_NEW"
answer POST "$RP/pulls" '{"number":"7; DROP","node_id":"PR_kwDOA"}'
run_script propose
expect p14b-pr-number-not-a-number 1 "::error::opening the pull request failed"

propose_case p15-base-sha-invalid "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/develop" '{"object":{"sha":"a b"}}'
run_script propose
expect p15-base-sha-invalid 1 "::error::reading develop failed"

propose_case p15b-commit-oid-invalid "$V_OLD" "$V_NEW"
answer POST graphql '{"data":{"createCommitOnBranch":{"commit":{"oid":"not-a-sha"}}}}'
run_script propose
expect p15b-commit-oid-invalid 1 "::error::the commit on $BR was refused"

# P10: refused before any call
refuse_case p10-repo-x REPO=x
refuse_case p10-file-absent FILE=missing.json
refuse_case p10-base-query 'BASE=develop&per_page=100'

# P20: a base that is not a plain branch name is refused before any call
refuse_case p20-base-dot-dot BASE="a/../b"
refuse_case p20-base-dash BASE="-develop"

# P23: the repository and the file are allow-lists
refuse_case p23-repo-dot-dot REPO=Glyndor/..
propose_case p23-file-foreign "$V_OLD" "$V_NEW"
mkdir -p "$CASE/.github/workflows"
put "$CASE/.github/workflows/version-bump.yml" "name: x"
run_script propose FILE=.github/workflows/version-bump.yml
expect p23-file-foreign 1 "::error::FILE is not the version file"
check p23-file-no-call no_log

# ---- workflow ---------------------------------------------------------------

# W1: the workflow-level permissions are exactly contents: read
check w1-permissions-contents-read [ "$(top_block permissions)" = "  contents: read" ]

# W2: the checkout runs develop without stored credentials
check w2-checkout-ref has "$(step '- uses: actions/checkout@')" 'ref: develop'
check w2-checkout-no-credentials has "$(step '- uses: actions/checkout@')" 'persist-credentials: false'

# W3: the app token is minted on every run; the proposal runs when the sync changed the file,
# the watch of the open proposal otherwise: the two conditions are complementary
check w3-app-not-gated lacks "$(step '- name: Mint a token')" 'if:'
check w3-propose-gated has "$(step '- name: Propose the change')" "if: steps.sync.outputs.changed == '1'"
check w3-watch-gated has "$(step '- name: Watch the open proposal')" "if: steps.sync.outputs.changed != '1'"

# W4: the proposal and the watch run as the app; the sync reads with the workflow token
# shellcheck disable=SC2016 # the expressions are GitHub's, written literally
check w4-propose-app-token has "$(step '- name: Propose the change')" 'GH_TOKEN: ${{ steps.app.outputs.token }}'
# shellcheck disable=SC2016
check w4-watch-app-token has "$(step '- name: Watch the open proposal')" 'GH_TOKEN: ${{ steps.app.outputs.token }}'
# shellcheck disable=SC2016
check w4-sync-workflow-token has "$(step '- name: Read the latest release')" 'GH_TOKEN: ${{ github.token }}'

# W8: the app is identified by the client id from the variable; the numeric app id is not used
# shellcheck disable=SC2016
check w8-client-id-from-variable has "$(step '- name: Mint a token')" 'client-id: ${{ vars.GLYNDOR_NET_BOT_CLIENT_ID }}'
check w8-no-app-id lacks "$(step '- name: Mint a token')" 'app-id'

# W5: no run: line holds a GitHub expression
check w5-no-expression-in-run no_expr_in_run

# W6: the app asks for contents and pull requests, and nothing else
check w6-app-permissions [ "$(app_perms)" = "$(lines "permission-contents: write" "permission-pull-requests: write")" ]

# W7: the job caps every API call at 10 seconds, the bound the header of the script states
check w7-api-timeout has "$(cat "$WF")" 'API_TIMEOUT: "10"'

finish version-bump
