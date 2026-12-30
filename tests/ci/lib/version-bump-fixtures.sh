# shellcheck shell=bash
# shellcheck disable=SC2034 # the variables here are read by the suite that sources this file
# Fixtures of the version-bump suite: the constants, the stand-in gh and the helpers.
# Sourced, not executed: the stand-in is written into the suite's work directory.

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
L_ONE=$'{\n\t"podup": [\n\t\t{\n\t\t\t"date": "2026-08-01",\n\t\t\t"version": "3.4.1"\n\t\t}\n\t]\n}'

# The stand-in gh: first on PATH, logs every call (arguments; a body= field when the
# GraphQL body is a commit or an auto-merge request; stdin as one base64 line when --input is used),
# and answers from the case's answer files. A -f or -F field makes the call a POST, as gh
# does. A route with no answer is logged as UNPREPARED and fails the case loudly; a
# .notfound marker answers HTTP 404 for a route with no answer; a .fail marker answers
# HTTP 500. A .sleep marker replaces the stand-in by sleep, so the timeout ends it.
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
	-X | --method) i=$((i + 1)); method="${args[$i]}" ;;
	--jq) i=$((i + 1)); jqf="${args[$i]}" ;;
	--input) i=$((i + 1)); input=1 ;;
	-f | -F) i=$((i + 1)); method=POST ;;
	-*) ;;
	*) if [ -z "$route" ] && [ "$i" -gt 0 ]; then route="$a"; fi ;;
	esac
	i=$((i + 1))
done
body=""
kind=""
if [ "$input" -eq 1 ]; then
	method=POST
	body="$(cat)"
	kind=other
	case "$body" in
	*CreateCommitOnBranchInput*) kind=commit ;;
	*EnablePullRequestAutoMergeInput*) kind=automerge; route=graphql-automerge ;;
	*DisablePullRequestAutoMergeInput*) kind=disable; route=graphql-disable ;;
	esac
fi
{
	printf 'CALL'
	printf '\t%s' "$@"
	[ -z "$kind" ] || printf '\tbody=%s' "$kind"
	printf '\n'
} >>"$dir/log"
if [ "$input" -eq 1 ]; then
	printf 'IN\t%s\n' "$(printf '%s' "$body" | base64 -w0)" >>"$dir/log"
fi
key="$(printf '%s %s' "$method" "$route" | tr -c 'A-Za-z0-9' '_')"
ans="$dir/answers/$key"
if [ -e "$ans.sleep" ]; then
	exec sleep 5
fi
if [ -e "$ans.fail" ]; then
	printf 'gh: Server Error (HTTP 500)\n' >&2
	exit 1
fi
# A route with an .then answer serves its first answer on the first read and the .then answer
# on every later read, so one route can answer differently on a second read.
if [ -e "$ans.then" ]; then
	reads=0
	if [ -e "$ans.reads" ]; then
		reads="$(cat "$ans.reads")"
	fi
	printf '%s' $((reads + 1)) >"$ans.reads"
	if [ "$reads" -ge 1 ]; then
		ans="$ans.then"
	fi
fi
if [ ! -e "$ans" ] && [ -e "$ans.notfound" ]; then
	printf 'stand-in: %s does not exist\ngh: Not Found (HTTP 404)\n' "$key" >&2
	exit 1
fi
if [ ! -e "$ans" ]; then
	printf 'UNPREPARED\t%s\n' "$key" >>"$dir/log"
	printf 'stand-in: no answer prepared for %s\n' "$key" >&2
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
	put "$CASE/src/data/releases.json" "$L_ONE"
	answer GET "repos/Glyndor/podup/releases?per_page=100" '[]'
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

# then_answer METHOD ROUTE TEXT: the second and later calls of the route answer TEXT
then_answer() {
	printf '%s' "$3" >"$CASE/answers/$(route_key "$1" "$2").then"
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
		FILE=src/data/versions.json REPO=Glyndor/glyndor.net GITHUB_RUN_ID=7 GITHUB_RUN_ATTEMPT=1 \
		"$@" bash "$SCRIPT" "$cmd" 2>&1)" || RC=$?
}

# expect NAME WANT_RC NEEDLE: the run exited WANT_RC and printed NEEDLE, never the token
expect() {
	if [ -e "$CASE/log" ] && grep -qF 'UNPREPARED' "$CASE/log"; then
		fail "$1" "a route was called with no prepared answer (see UNPREPARED in the stand-in log)"
	elif [ -e "$CASE/log" ] && grep -qF -e DELETE -e updateRef "$CASE/log"; then
		fail "$1" "a DELETE or an updateRef was issued"
	elif [ "$RC" -ne "$2" ]; then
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
	awk -F'\t' '$1 == "CALL" {
		route = ""; method = ""; isgql = 0; hasf = 0
		for (i = 3; i <= NF; i++) {
			if ($i == "-X" || $i == "--method") { method = $(i + 1); i++; continue }
			if ($i == "--jq") { i++; continue }
			if ($i == "--input") { isgql = 1; i++; continue }
			if ($i == "-f" || $i == "-F") { hasf = 1; i++; continue }
			if ($i ~ /^-/) continue
			if (route == "") route = $i
		}
		if (isgql) print ($NF == "body=automerge" ? "automerge" : ($NF == "body=disable" ? "disable" : "graphql"))
		else if (method != "") print method, route
		else if (hasf) print "POST", route
	}' "$CASE/log"
}

seq_is() {
	[ "$(writes)" = "$1" ]
}

no_writes() {
	[ -z "$(writes)" ]
}

# no_automerge: no auto-merge request was made
no_automerge() {
	! grep -qF "body=automerge" "$CASE/log" 2>/dev/null
}

no_route() {
	! grep -qF -- "$1" "$CASE/log" 2>/dev/null
}

no_graphql() {
	! grep -qF -- "$(printf 'CALL\tgraphql')" "$CASE/log" 2>/dev/null
}

log_has() {
	[ -e "$CASE/log" ] && grep -qF -- "$1" "$CASE/log"
}

# body_of KIND OUTFILE: the decoded GraphQL request of the case's last call of KIND
# (commit or automerge), written to OUTFILE
body_of() {
	[ -e "$CASE/log" ] || return 0
	awk -F'\t' -v k="body=$1" '$1 == "CALL" { on = ($NF == k) } $1 == "IN" && on { last = $2 } END { print last }' "$CASE/log" |
		base64 -d >"$2" 2>/dev/null || true
}

# commit_body: the commit request of the case, in body.json
commit_body() {
	body_of commit "$CASE/body.json"
}

# auto_is PATH VALUE: the auto-merge request of the case holds VALUE at the jq PATH
auto_is() {
	body_of automerge "$CASE/auto.json"
	[ "$(jq -r "$1" "$CASE/auto.json" 2>/dev/null)" = "$2" ]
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

# BR: the branch of the run the cases simulate (GITHUB_RUN_ID=7, GITHUB_RUN_ATTEMPT=1)
BR="chore/version-bump-7-1"

# propose_case NAME BASE_TEXT FILE_TEXT: base copy BASE_TEXT, the tree holds FILE_TEXT,
# no open proposal; every write of a new proposal is answered
propose_case() {
	new_case "$1"
	put "$CASE/src/data/versions.json" "$3"
	put "$CASE/base" "$2"
	answer GET "$RP/git/ref/heads/develop" "{\"object\":{\"sha\":\"$BASE_SHA\"}}"
	answer GET "$RP/contents/src/data/versions.json?ref=$BASE_SHA" "$(content_json "$CASE/base")"
	answer GET "$RP/contents/src/data/releases.json?ref=$BASE_SHA" "$(content_json "$CASE/src/data/releases.json")"
	answer GET 'users/glyndor-net-bot%5Bbot%5D' '{"id":373168152}'
	answer GET "$RP/pulls?state=open&base=develop&per_page=100" '[]'
	answer POST "$RP/git/refs" '{}'
	answer POST graphql "{\"data\":{\"createCommitOnBranch\":{\"commit\":{\"oid\":\"$OID\"}}}}"
	answer POST "$RP/pulls" '{"number":7,"node_id":"PR_kwDOA"}'
	answer GET "$RP/pulls/7" '{"auto_merge":null}'
	answer POST "$RP/issues/7/labels" '[]'
	compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/versions.json"]'
	# GraphQL inputs the job relies on: EnablePullRequestAutoMergeInput {pullRequestId, mergeMethod,
	# expectedHeadOid, commitHeadline, commitBody} (introspected 2026-12-24); the enable payload's
	# pullRequest.id is read back. DisablePullRequestAutoMergeInput: pullRequestId: ID! (required),
	# the payload's pullRequest.id is read back (introspected 2026-12-24).
	answer POST graphql-automerge '{"data":{"enablePullRequestAutoMerge":{"pullRequest":{"id":"PR_kwDOA"}}}}'
	answer POST graphql-disable '{"data":{"disablePullRequestAutoMerge":{"pullRequest":{"id":"PR_kwDOA"}}}}'
}

# pr_json NUMBER BRANCH FULL_NAME USER_ID HEAD_SHA AUTO_ON: one open pull request, as listed
pr_json() {
	jq -cn --argjson n "$1" --arg ref "$2" --arg full "$3" --argjson uid "$4" --arg h "$5" --argjson auto "$6" \
		'{number: $n, node_id: "PR_kwDOA", user: {id: $uid}, head: {ref: $ref, sha: $h, repo: {full_name: $full}}, auto_merge: (if $auto then {enabled_at: "2026-12-24T00:00:00Z"} else null end)}'
}

# open_prs ENTRY...: the open-proposal list answers with the given pr_json entries
open_prs() {
	local e="" number=""
	answer GET "$RP/pulls?state=open&base=develop&per_page=100" "[$(IFS=,; printf '%s' "$*")]"
	# each listed pull request also answers its own state (the fresh read before a withdrawal):
	# the same auto_merge as its listing entry
	for e in "$@"; do
		number="$(jq -r .number <<<"$e")"
		answer GET "$RP/pulls/$number" "$(jq -c '{auto_merge: .auto_merge}' <<<"$e")"
	done
}

# update_case NAME BRANCH_TEXT AUTO: a case whose open proposal #7 is the job's own, its branch
# at BR_OLD_SHA holding BRANCH_TEXT (AUTO: true when auto-merge is already on)
update_case() {
	propose_case "$1" "$V_OLD" "$V_NEW"
	open_prs "$(pr_json 7 "$BR" Glyndor/glyndor.net 373168152 "$BR_OLD_SHA" "${3:-false}")"
	put "$CASE/branch" "$2"
	answer GET "$RP/contents/src/data/versions.json?ref=$BR_OLD_SHA" "$(content_json "$CASE/branch")"
	answer GET "$RP/contents/src/data/releases.json?ref=$BR_OLD_SHA" "$(content_json "$CASE/src/data/releases.json")"
}

# compare_answer BRANCH AUTHOR_JSON COMMITTER_JSON VERIFIED_JSON REASON_JSON TOTAL FILES_JSON:
# the compare API answers for BRANCH with one commit of these fields and the given files
compare_json() {
	jq -cn --argjson a "$1" --argjson c "$2" --argjson v "$3" \
		--argjson r "$4" --argjson t "$5" --argjson f "$6" \
		'{total_commits: $t, commits: [{author: {id: $a}, committer: {id: $c}, commit: {verification: {verified: $v, reason: $r}}}], files: ($f | map({filename: .}))}'
}

compare_answer() {
	answer GET "$RP/compare/develop...$1" "$(compare_json "$2" "$3" "$4" "$5" "$6" "$7")"
}

# compare_then: the same compare answer for the second and later reads of the route
compare_then() {
	printf '%s' "$(compare_json "$2" "$3" "$4" "$5" "$6" "$7")" >"$CASE/answers/$(route_key GET "$RP/compare/develop...$1").then"
}

# commit_answer SHA AUTHOR_ID VERIFIED: the commits API answers for SHA (stale-branch helper)
commit_answer() {
	answer GET "$RP/commits/$1" "{\"author\":{\"id\":$2},\"commit\":{\"verification\":{\"verified\":$3}}}"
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

# lacks BLOCK NEEDLE: BLOCK does not hold NEEDLE
lacks() {
	[[ "$1" != *"$2"* ]]
}

# top_block KEY: the lines under the top-level KEY of the workflow
top_block() {
	awk -v k="$1" '$0 ~ ("^" k ":") { f = 1; next } /^[^ #]/ { f = 0 } f && NF' "$WF"
}

# no_expr_in_run: no run: body of the workflow (the run: line and every deeper-indented
# line after it, single-line or block) holds a ${{ expression; the propose command is
# among them, so the check is not empty
no_expr_in_run() {
	local runs=""
	runs="$(awk '
		/^[ \t]*run:/ { match($0, /^[ \t]*/); ind = RLENGTH; f = 1; print; next }
		f && /^[ \t]*$/ { print; next }
		f { match($0, /^[ \t]*/); if (RLENGTH > ind) { print; next } f = 0 }
	' "$WF")"
	# shellcheck disable=SC2016 # the expression is GitHub's, matched as text
	has "$runs" 'version-bump.sh propose' && ! has "$runs" '${{'
}

# app_perms: the permission- lines of the app step
app_perms() {
	local block=""
	block="$(step '- name: Mint a token')"
	grep -oE 'permission-[a-z-]+: [a-z]+' <<<"$block" || true
}

