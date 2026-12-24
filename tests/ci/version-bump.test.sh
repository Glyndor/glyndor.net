#!/usr/bin/env bash
# Version sync and proposal: the sync rewrites the version file from the latest
# releases, the proposal goes through the API, and the workflow keeps its gates.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SCRIPT="$ROOT/scripts/ci/version-bump.sh"
WF="$ROOT/.github/workflows/version-bump.yml"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/version-bump.XXXXXX")"
trap 'rm -rf "${WORK:?}"' EXIT

passed=0
failed=0
TOKEN="tok-9f3e"
RP="repos/Glyndor/glyndor.net"
BASE_SHA="1111111111111111111111111111111111111111"
BR_OLD_SHA="4444444444444444444444444444444444444444"
BR_SHA="5555555555555555555555555555555555555555"
OID="3333333333333333333333333333333333333333"
V_OLD=$'{\n\t"Glyndor/podup": "v3.4.1"\n}'
V_NEW=$'{\n\t"Glyndor/podup": "v3.4.2"\n}'
V_TWO=$'{\n\t"Glyndor/podup": "v3.4.1",\n\t"Glyndor/epistle": "v0.3.4"\n}'
V_BRANCH=$'{\n\t"Glyndor/podup": "v3.4.0"\n}'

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

# The stand-in gh: first on PATH, logs every call (arguments, and stdin as one
# base64 line when --input is used), answers from the case's answer files, and
# exits 1 for a route with no answer or with a .fail marker. A .sleep marker
# replaces the stand-in by sleep, so the timeout of the script ends it.
mkdir -p "$WORK/bin"
cat >"$WORK/bin/gh" <<'STUB'
#!/usr/bin/env bash
set -u
dir="$GH_STUB_DIR"
method=GET
route=""
jqf=""
input=0
args=("$@")
i=0
while [ "$i" -lt "${#args[@]}" ]; do
	a="${args[$i]}"
	case "$a" in
	-X) i=$((i + 1)); method="${args[$i]}" ;;
	--jq) i=$((i + 1)); jqf="${args[$i]}" ;;
	--input) i=$((i + 1)); input=1 ;;
	-f | -F) i=$((i + 1)) ;;
	-*) ;;
	*) if [ -z "$route" ] && [ "$i" -gt 0 ]; then route="$a"; fi ;;
	esac
	i=$((i + 1))
done
if [ "$input" -eq 1 ]; then
	method=POST
fi
{
	printf 'CALL'
	printf '\t%s' "$@"
	printf '\n'
} >>"$dir/log"
if [ "$input" -eq 1 ]; then
	printf 'IN\t%s\n' "$(cat | base64 -w0)" >>"$dir/log"
fi
key="$(printf '%s %s' "$method" "$route" | tr -c 'A-Za-z0-9' '_')"
ans="$dir/answers/$key"
if [ -e "$ans.sleep" ]; then
	exec sleep 5
fi
if [ -e "$ans.fail" ] || [ ! -e "$ans" ]; then
	printf 'stand-in: no answer for %s\n' "$key" >&2
	exit 1
fi
if [ -n "$jqf" ]; then
	jq -r "$jqf" "$ans"
else
	cat "$ans"
fi
STUB
chmod +x "$WORK/bin/gh"

# route_key METHOD ROUTE: the answer file name of a call, as the stand-in computes it
route_key() {
	printf '%s %s' "$1" "$2" | tr -c 'A-Za-z0-9' '_'
}

# new_case NAME: a fresh directory for one case, with the version file's folder
new_case() {
	CASE="$WORK/$1"
	mkdir -p "$CASE/answers" "$CASE/src/data"
}

# put PATH TEXT: writes TEXT and a final newline to PATH
put() {
	printf '%s\n' "$2" >"$1"
}

# seed TEXT: the version file of the case, and a copy of it as it was
seed() {
	put "$CASE/src/data/versions.json" "$1"
	cp -- "$CASE/src/data/versions.json" "$CASE/before"
}

# answer METHOD ROUTE TEXT: the stand-in answers that call with TEXT
answer() {
	printf '%s' "$3" >"$CASE/answers/$(route_key "$1" "$2")"
}

# marker METHOD ROUTE KIND: the call fails (fail) or sleeps (sleep)
marker() {
	: >"$CASE/answers/$(route_key "$1" "$2").$3"
}

# content_json FILE: a contents API answer holding FILE
content_json() {
	jq -cn --arg c "$(base64 -w0 <"$1")" '{content: $c}'
}

# run_script CMD [VAR=VALUE...]: runs the script in the case, clean environment
run_script() {
	local cmd="$1"
	shift
	RC=0
	OUT="$(cd "$CASE" && env -i PATH="$WORK/bin:$PATH" GH_STUB_DIR="$CASE" GH_TOKEN="$TOKEN" \
		FILE=src/data/versions.json REPO=Glyndor/glyndor.net "$@" bash "$SCRIPT" "$cmd" 2>&1)" || RC=$?
}

# expect NAME WANT_RC NEEDLE: the run exited WANT_RC and printed NEEDLE, never the token
expect() {
	if [ "$RC" -ne "$2" ]; then
		fail "$1" "exit $RC, expected $2; output: $OUT"
	elif [[ "$OUT" != *"$3"* ]]; then
		fail "$1" "output lacks '$3'; output: $OUT"
	elif [[ "$OUT" == *"$TOKEN"* ]]; then
		fail "$1" "output holds the token"
	else
		pass "$1"
	fi
}

# check NAME COMMAND...: passes when COMMAND returns 0
check() {
	local name="$1"
	shift
	if "$@"; then
		pass "$name"
	else
		fail "$name" "not true: $*"
	fi
}

same_bytes() {
	cmp -s -- "$1" "$2"
}

line_in() {
	grep -qxF -- "$2" "$1"
}

out_has() {
	[[ "$OUT" == *"$1"* ]]
}

absent() {
	! out_has "$1"
}

last_line_is() {
	[ "${OUT##*$'\n'}" = "$1" ]
}

no_log() {
	[ ! -s "$CASE/log" ]
}

# lines ARGS...: the arguments, one per line
lines() {
	printf '%s\n' "$@"
}

# writes: the write calls (method and route) and the GraphQL calls of the case, in order
writes() {
	[ -e "$CASE/log" ] || return 0
	awk -F'\t' '$1 == "CALL" { for (i = 2; i <= NF; i++) { if ($i == "-X") { print $(i + 1), $(i + 2); break } if ($i == "graphql") { print "graphql"; break } } }' "$CASE/log"
}

seq_is() {
	[ "$(writes)" = "$1" ]
}

no_writes() {
	[ -z "$(writes)" ]
}

no_graphql() {
	! grep -qF -- "$(printf 'CALL\tgraphql')" "$CASE/log" 2>/dev/null
}

log_has() {
	[ -e "$CASE/log" ] && grep -qF -- "$1" "$CASE/log"
}

# commit_body: the decoded GraphQL request of the case, in body.json
commit_body() {
	[ -e "$CASE/log" ] || return 0
	awk -F'\t' '$1 == "IN" { print $2 }' "$CASE/log" | base64 -d >"$CASE/body.json" 2>/dev/null || true
}

# field_is PATH VALUE: the request body holds VALUE at the jq PATH
field_is() {
	[ "$(jq -r "$1" "$CASE/body.json")" = "$2" ]
}

# contents_match: the base64 contents of the commit decode to the version file
contents_match() {
	jq -r '.variables.input.fileChanges.additions[0].contents' "$CASE/body.json" >"$CASE/contents.b64"
	base64 -d <"$CASE/contents.b64" >"$CASE/decoded"
	cmp -s -- "$CASE/decoded" "$CASE/src/data/versions.json"
}

# propose_case NAME BASE_TEXT FILE_TEXT: base copy BASE_TEXT, the tree holds FILE_TEXT,
# no open proposal and no branch
propose_case() {
	new_case "$1"
	put "$CASE/src/data/versions.json" "$3"
	put "$CASE/base" "$2"
	answer GET "$RP/git/ref/heads/develop" "{\"object\":{\"sha\":\"$BASE_SHA\"}}"
	answer GET "$RP/contents/src/data/versions.json?ref=$BASE_SHA" "$(content_json "$CASE/base")"
	answer GET "$RP/pulls?state=open&base=develop&head=Glyndor:chore/version-bump" '[]'
	answer GET 'users/glyndor-net-bot%5Bbot%5D' '{"id":373168152}'
	answer POST graphql "{\"data\":{\"createCommitOnBranch\":{\"commit\":{\"oid\":\"$OID\"}}}}"
	answer POST "$RP/git/refs" '{}'
	answer DELETE "$RP/git/refs/heads/chore/version-bump" ''
	answer POST "$RP/pulls" '{"number":7}'
	answer POST "$RP/issues/7/labels" '[]'
}

# open_proposal TEXT: an open proposal #7 whose branch holds TEXT
open_proposal() {
	answer GET "$RP/pulls?state=open&base=develop&head=Glyndor:chore/version-bump" '[{"number":7}]'
	answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BR_SHA\"}}"
	put "$CASE/branch" "$1"
	answer GET "$RP/contents/src/data/versions.json?ref=$BR_SHA" "$(content_json "$CASE/branch")"
}

# refuse_case NAME VAR=VALUE...: a propose run that must stop before any call
refuse_case() {
	local name="$1"
	shift
	propose_case "$name" "$V_OLD" "$V_NEW"
	run_script propose "$@"
	expect "$name" 1 "::error::"
	check "$name-no-call" no_log
}

# step KEY: the lines of the workflow step whose first line holds KEY
step() {
	awk -v k="$1" '/^      - / { f = (index($0, k) > 0) } f' "$WF"
}

# has BLOCK NEEDLE: BLOCK holds NEEDLE
has() {
	[[ "$1" == *"$2"* ]]
}

# top_block KEY: the lines under the top-level KEY of the workflow
top_block() {
	awk -v k="$1" '$0 ~ ("^" k ":") { f = 1; next } /^[^ #]/ { f = 0 } f && NF' "$WF"
}

# no_expr_in_run: no run: line of the workflow holds a ${{ expression, and the
# propose command is among them (so the check is not empty)
no_expr_in_run() {
	local runs=""
	runs="$(grep -F 'run:' "$WF" || true)"
	# shellcheck disable=SC2016 # the expression is GitHub's, matched as text
	has "$runs" 'version-bump.sh propose' && ! has "$runs" '${{'
}

# app_perms: the permission- lines of the app step
app_perms() {
	local block=""
	block="$(step '- name: Mint a token')"
	grep -oE 'permission-[a-z-]+: [a-z]+' <<<"$block" || true
}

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
s7_names=(array number other-owner dot-dot)
s7_files=('[]' '{"Glyndor/podup": 3}' '{"Other/repo": "v1"}' '{"Glyndor/../x": "v1"}')
for i in 0 1 2 3; do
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

# P3: no proposal but the branch exists: it is deleted before it is created
propose_case p3-branch-exists "$V_OLD" "$V_NEW"
answer GET "$RP/git/ref/heads/chore/version-bump" "{\"object\":{\"sha\":\"$BR_OLD_SHA\"}}"
run_script propose
expect p3-recreated 0 "opened #7"
check p3-delete-before-create seq_is "$(lines "DELETE $RP/git/refs/heads/chore/version-bump" "POST $RP/git/refs" graphql "POST $RP/pulls" "POST $RP/issues/7/labels")"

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
run_script propose
expect p5-updated 0 "updated #7"
check p5-last-line last_line_is "updated #7"
check p5-only-graphql seq_is "graphql"
commit_body
check p5-expected-head field_is '.variables.input.expectedHeadOid' "$BR_SHA"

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

finish version-bump
