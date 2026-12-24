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
	-X | --method) i=$((i + 1)); method="${args[$i]}" ;;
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
if [ -e "$ans.fail" ]; then
	printf 'gh: Server Error (HTTP 500)\n' >&2
	exit 1
fi
if [ ! -e "$ans" ]; then
	printf 'stand-in: no answer for %s\ngh: Not Found (HTTP 404)\n' "$key" >&2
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
	awk -F'\t' '$1 == "CALL" { for (i = 2; i <= NF; i++) { if ($i == "-X" || $i == "--method") { print $(i + 1), $(i + 2); break } if ($i == "graphql") { print "graphql"; break } if ($i == "-f" || $i == "-F") { print "POST", $(i + 2); break } } }' "$CASE/log"
}

seq_is() {
	[ "$(writes)" = "$1" ]
}

no_writes() {
	[ -z "$(writes)" ]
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

# commit_answer SHA AUTHOR_ID VERIFIED: the commits API answers for SHA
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

