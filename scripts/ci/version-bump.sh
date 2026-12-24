#!/usr/bin/env bash
# Keeps the version file of the site in step with the latest release of each project.
#
#   version-bump.sh sync     rewrites FILE in place with the latest release tag of every
#                            Glyndor repository it lists. Reads only, with GH_TOKEN. One
#                            "<repo>: <old> -> <new>" line per change; changed=0 or
#                            changed=1 is appended to GITHUB_OUTPUT when that is set.
#   version-bump.sh propose  opens or updates the one pull request of this job against
#                            develop so that it carries FILE as it is in the working tree,
#                            as the site's app (GH_TOKEN). Each run works on its own branch,
#                            chore/version-bump-<run id>-<attempt>; the job never deletes a
#                            ref and never moves one that exists. The commits go through the
#                            API, so GitHub signs them. When the pull request holds only the
#                            job's commits and FILE, auto-merge is enabled for exactly the
#                            head checked.
#   version-bump.sh watch    the run with nothing to propose: judges the job's open proposal
#                            the same way and changes nothing that qualifies. It never
#                            commits, opens or enables.
#
# The token (GH_TOKEN) is never printed: no command here traces or echoes it, and the
# errors name the step that failed, never a response body.
#
# A commit is the job's own only when its four fields say so: the author is the app (the
# bot's user id, read from users/<BOT>), the committer is GitHub's web-flow account
# (WEB_FLOW_ID), GitHub verifies the signature and the reason is "valid". A person who
# commits has themselves as author and committer; a commit with a foreign author is not
# signed by GitHub.
#
# What the job guarantees: the auto-merge is enabled only for the head the job checked
# (expectedHeadOid), and only when every commit on the branch is the job's own and the files
# changed are exactly FILE. Every run judges the job's open proposal (a run with a new
# release proposes or updates it; a run without one watches it), so a later push by a person
# with write access is caught by the next run: that run turns the auto-merge off and fails
# with the reason. The merge can happen before that run if the required checks pass on the
# pushed head; between two runs what stands is develop's ruleset (the required checks, squash
# only, signed commits). Two open proposals of the job are both judged, the auto-merge is
# turned off on each that does not qualify, and the run fails; a third one is refused without
# judging, so the job's withdrawals are bounded.
#
# The branch of a proposal keeps the commit of every run that found something to propose, and
# it is never rebased, so the compare counts them all: a proposal that stays open for 21 such
# runs is refused with the reason and the remedy; the next run opens a fresh proposal once
# that one is closed.
#
# A run ends green only when it proposed or updated the version file, when there was nothing
# to do, or when the open proposal qualifies (watch). A proposal that does not qualify ends in
# one error line that names the reason and what a person does.
#
# Time budget: every call is capped at API_TIMEOUT seconds, and timeout sends KILL 5 s
# after TERM, so one call takes at most API_TIMEOUT + 5 seconds (15 with the workflow's
# API_TIMEOUT=10). The calls run one after the other. sync makes one per repository (N,
# refused above MAX_REPOS). propose makes at most 10 calls: a new proposal makes 10 (the base
# ref, the base copy, the bot id, the open-proposal list, the ref, the commit, the pull
# request, the label, the compare and the auto-merge); an update makes 9; a refusal that
# withdraws the auto-merge makes 7 to 9; a run with nothing to propose makes 5 (the base ref,
# the base copy, the bot id, the list and the compare), 7 when it withdraws; two open
# proposals make at most 10 (4, two compares, two withdrawals). watch makes 2 with no open
# proposal, 3 when the proposal qualifies, 5 when it withdraws, and at most 8 with two. A
# withdrawal that fails costs one re-read more (the re-read of the auto-merge state), which
# is inside the 10 of every path above; the 10 is the maximum over all paths. The job has 10
# minutes; 150 s of them are kept for the checkout, the token and
# the two scripts, so the calls may take 450 s: (N + 10) * 15 <= 450, that is N <= MAX_REPOS
# = 20. The 6 repositories today take 240 s.
set -euo pipefail

# The job's constants: the workflow passes FILE, REPO and the run's numbers; the script
# accepts only these.
JOB_REPO="Glyndor/glyndor.net"
JOB_FILE="src/data/versions.json"
JOB_BASE="develop"
JOB_BOT="glyndor-net-bot[bot]"
# The id of GitHub's web-flow account: the committer of every commit that GitHub creates and
# signs for an authenticated request, the app's own commits included.
WEB_FLOW_ID=19864447
JOB_BRANCH_RE='^chore/version-bump-[0-9]+-[0-9]+$'
MAX_REPOS=20
MAX_COMPARE=20
MAX_OPEN=2

FILE="${FILE:-src/data/versions.json}"
TAG_RE='^[0-9A-Za-z][0-9A-Za-z.+_@-]{0,63}$'
BASE_RE='^[A-Za-z0-9._/-]+$'
SHA_RE='^[0-9a-f]{40}$'
work=""
tmp=""
BOT_ID=""
COMMIT_OID=""
CMP_COUNT=0
CMP_OWN=0
CMP_FILES=""
JUDGE=""
MINE=()

cleanup() {
	if [ -n "$tmp" ]; then
		rm -f -- "$tmp"
	fi
	if [ -n "$work" ]; then
		rm -rf -- "${work:?}"
	fi
}
trap cleanup EXIT

# The only way to reach the network.
api() {
	timeout --kill-after=5 "${API_TIMEOUT:-30}" gh api "$@"
}

# fail MESSAGE: one error line, exit 1
fail() {
	printf '::error::%s\n' "$1"
	exit 1
}

# warn MESSAGE: one warning line
warn() {
	printf '::warning::%s\n' "$1"
}

# check_file: FILE must be a JSON object of Glyndor repositories to strings
check_file() {
	if ! jq -e 'type == "object" and all(.[]; type == "string")
		and all(keys_unsorted[]; test("\\AGlyndor/[A-Za-z0-9._-]+\\z")
			and (split("/") | length == 2) and (split("/")[1] | test("\\A\\.\\.?\\z") | not))' "$FILE" >/dev/null 2>&1; then
		fail "$FILE is not a map of Glyndor repositories to tags"
	fi
}

sync() {
	[ "$FILE" = "$JOB_FILE" ] || fail "FILE is not the version file"
	check_file
	work="$(mktemp -d)"
	cp -- "$FILE" "$work/before"
	local -a repos=()
	local repo="" tag="" cur="" total=0 unread=0
	mapfile -t repos < <(jq -r 'keys_unsorted[]' "$FILE")
	total=${#repos[@]}
	[ "$total" -le "$MAX_REPOS" ] || fail "the version file lists more repositories than this job may read"
	for repo in "${repos[@]}"; do
		tag="$(api "repos/$repo/releases/latest" --jq '.tag_name // empty' 2>/dev/null)" || tag=""
		if [ -z "$tag" ]; then
			unread=$((unread + 1))
			warn "$repo: no latest release could be read"
			printf '::error::%s: no latest release could be read; its version stays as it is\n' "$repo"
			continue
		fi
		if ! [[ "$tag" =~ $TAG_RE ]]; then
			warn "$repo: the latest tag is not a version this page shows"
			continue
		fi
		cur="$(jq -r --arg r "$repo" '.[$r]' "$FILE")"
		if [ "$tag" != "$cur" ]; then
			tmp="$(mktemp "$FILE.XXXXXX")"
			jq --tab --arg r "$repo" --arg t "$tag" '.[$r] = $t' "$FILE" >"$tmp"
			mv -- "$tmp" "$FILE"
			tmp=""
			printf '%s: %s -> %s\n' "$repo" "$cur" "$tag"
		fi
	done
	if [ "$total" -gt 0 ] && [ "$unread" -eq "$total" ]; then
		fail "no release could be read: the token or the network, not the projects"
	fi
	local changed=0
	if ! cmp -s -- "$work/before" "$FILE"; then
		changed=1
	fi
	if [ -n "${GITHUB_OUTPUT:-}" ]; then
		printf 'changed=%s\n' "$changed" >>"$GITHUB_OUTPUT"
	fi
}

# bot_id: the numeric id of the app (BOT), read once through the API into BOT_ID
bot_id() {
	[ -n "$BOT_ID" ] && return 0
	local enc="${BOT//\[/%5B}"
	enc="${enc//\]/%5D}"
	BOT_ID="$(api "users/$enc" --jq .id)" || fail "reading the bot's identity failed"
	[[ "$BOT_ID" =~ ^[0-9]+$ ]] || fail "reading the bot's identity failed"
}

# job_checks: the job's constants, as the workflow passes them, and the version file
job_checks() {
	REPO="${REPO:-}"
	[ "$REPO" = "$JOB_REPO" ] || fail "REPO is not the repository this job serves"
	[ "$FILE" = "$JOB_FILE" ] || fail "FILE is not the version file"
	BOT="$JOB_BOT"
	BASE="${BASE:-$JOB_BASE}"
	[[ "$BASE" =~ $BASE_RE ]] || fail "BASE is not a branch this job may compare against"
	case "$BASE" in
	*..* | -*) fail "BASE is not a branch this job may compare against" ;;
	esac
	[ "$BASE" = "$JOB_BASE" ] || fail "BASE is not the branch this job proposes against"
}

# copy_of REF OUTFILE: the version file as it is at REF, read through the API
copy_of() {
	local b64=""
	b64="$(api "repos/$REPO/contents/$FILE?ref=$1" --jq .content)" || fail "reading $FILE failed"
	printf '%s' "$b64" | base64 -d >"$2" 2>/dev/null || fail "reading $FILE failed"
}

# label NUMBER: the proposal the job opened carries the type:deps label (adding it twice is not an error)
label() {
	api -X POST "repos/$REPO/issues/$1/labels" -f 'labels[]=type:deps' >/dev/null ||
		fail "#$1 is open but could not be labelled"
}

# list_mine: the open proposals of the job into MINE, as "number|branch|head|node id|auto"
list_mine() {
	local list="" num ref full uid hsha nid auto
	MINE=()
	bot_id
	list="$(api "repos/$REPO/pulls?state=open&base=$BASE&per_page=100" --jq '.[] | [.number, .head.ref, (.head.repo.full_name // "-"), (.user.id // "-"), (.head.sha // "-"), (.node_id // "-"), (.auto_merge != null | tostring)] | @tsv')" ||
		fail "reading the open proposals failed"
	while IFS=$'\t' read -r num ref full uid hsha nid auto; do
		[ -n "$num" ] || continue
		[[ "$num" =~ ^[0-9]+$ ]] || fail "reading the open proposals failed"
		if [ "$full" = "$REPO" ] && [[ "$ref" =~ $JOB_BRANCH_RE ]] && [ "$uid" = "$BOT_ID" ]; then
			[[ "$hsha" =~ $SHA_RE ]] || fail "reading the open proposals failed"
			MINE+=("$num|$ref|$hsha|$nid|$auto")
		fi
	done <<<"$list"
}

# compare_branch BRANCH: the commits and files between BASE and BRANCH, in CMP_COUNT,
# CMP_OWN (1 when every commit is the job's own) and CMP_FILES (one file per line)
compare_branch() {
	local out="" kind="" a="" b="" c="" d="" re='^[0-9]+$'
	CMP_COUNT=0
	CMP_OWN=1
	CMP_FILES=""
	out="$(api "repos/$REPO/compare/$BASE...$1" --jq '(["T", (.total_commits | tostring)] | @tsv), (.commits[] | ["C", (.author.id // "-" | tostring), (.committer.id // "-" | tostring), (.commit.verification.verified | tostring), (.commit.verification.reason // "-")] | @tsv), (.files[] | ["F", .filename] | @tsv)')" ||
		fail "reading the commits of $1 failed"
	while IFS=$'\t' read -r kind a b c d; do
		case "$kind" in
		T) CMP_COUNT="$a" ;;
		C)
			if [ "$a" != "$BOT_ID" ] || [ "$b" != "$WEB_FLOW_ID" ] || [ "$c" != true ] || [ "$d" != valid ]; then
				CMP_OWN=0
			fi
			;;
		F)
			if [ -z "$CMP_FILES" ]; then
				CMP_FILES="$a"
			else
				CMP_FILES+=$'\n'"$a"
			fi
			;;
		esac
	done <<<"$out"
	[[ "$CMP_COUNT" =~ $re ]] || fail "reading the commits of $1 failed"
	[ "$CMP_COUNT" -ge 1 ] || CMP_OWN=0
}

# judge: JUDGE is the reason the compared proposal does not qualify, empty when it does
judge() {
	JUDGE=""
	if [ "$CMP_COUNT" -gt "$MAX_COMPARE" ]; then
		JUDGE="holds more than $MAX_COMPARE commits; close the proposal (the next run opens a fresh one)"
	elif [ "$CMP_OWN" != 1 ]; then
		JUDGE="holds a commit this job did not make; remove that commit or close the proposal (the next run opens a fresh one)"
	elif [ "$CMP_FILES" != "$FILE" ]; then
		JUDGE="holds a file other than the version file; remove that file or close the proposal (the next run opens a fresh one)"
	fi
}

# commit EXPECTED_HEAD BRANCH: commits FILE on BRANCH through the API, signed by GitHub;
# the new commit's id is left in COMMIT_OID
commit() {
	local msg="" b64="" payload="" resp="" oid=""
	bot_id
	msg="$(printf 'Signed-off-by: %s <%s+%s@users.noreply.github.com>' "$BOT" "$BOT_ID" "$BOT")"
	b64="$(base64 -w0 <"$FILE")"
	payload="$(jq -n \
		--arg repo "$REPO" --arg branch "$2" --arg head "$1" \
		--arg file "$FILE" --arg contents "$b64" --arg msg "$msg" \
		'{
			query: "mutation($input: CreateCommitOnBranchInput!) { createCommitOnBranch(input: $input) { commit { oid } } }",
			variables: { input: {
				branch: { repositoryNameWithOwner: $repo, branchName: $branch },
				expectedHeadOid: $head,
				message: { headline: "chore: bump project versions", body: $msg },
				fileChanges: { additions: [{ path: $file, contents: $contents }] }
			} }
		}')"
	resp="$(printf '%s\n' "$payload" | api graphql --input -)" || fail "the commit on $2 failed"
	oid="$(printf '%s' "$resp" | jq -r '.data.createCommitOnBranch.commit.oid // empty' 2>/dev/null)" || oid=""
	[[ "$oid" =~ $SHA_RE ]] || fail "the commit on $2 was refused"
	COMMIT_OID="$oid"
}

# auto_state NUMBER: "true" when the pull request has auto-merge on, "false" when it has not,
# "?" when it cannot be read
auto_state() {
	api "repos/$REPO/pulls/$1" --jq '.auto_merge != null | tostring' 2>/dev/null || printf '?'
}

# disable_auto NUMBER NODE_ID: turns the auto-merge off. When the call does not succeed, the
# auto-merge is read once more and the run decides from that state: off is not an error,
# on or unreadable is.
disable_auto() {
	local payload="" resp="" now=""
	payload="$(jq -n --arg id "$2" '{
		query: "mutation($input: DisablePullRequestAutoMergeInput!) { disablePullRequestAutoMerge(input: $input) { pullRequest { id } } }",
		variables: { input: { pullRequestId: $id } }
	}')"
	resp="$(printf '%s\n' "$payload" | api graphql --input -)" || resp=""
	if jq -e '.data.disablePullRequestAutoMerge.pullRequest.id // empty' <<<"$resp" >/dev/null 2>&1; then
		return 0
	fi
	now="$(auto_state "$1")"
	if [ "$now" = false ]; then
		printf '#%s: its auto-merge is already off\n' "$1"
		return 0
	fi
	fail "#$1 does not qualify and turning its auto-merge off failed: auto-merge may still be on; turn it off by hand"
}

# leave NUMBER NODE_ID WAS_ON MESSAGE: the proposal does not qualify. Its auto-merge is turned
# off first when it was on before this run; then the run fails with the reason.
leave() {
	if [ "$3" = true ]; then
		disable_auto "$1" "$2"
	fi
	fail "#$1 $4"
}

# auto_merge NUMBER NODE_ID BRANCH HEAD LISTED_HEAD WAS_ON: enables auto-merge for HEAD when
# the branch holds only the job's commits and FILE; LISTED_HEAD is the head listed before the
# run, so a head already enabled is left alone
auto_merge() {
	local n="$1" nid="$2" branch="$3" head="$4" listed="$5" was_on="$6"
	compare_branch "$branch"
	judge
	if [ -n "$JUDGE" ]; then
		leave "$n" "$nid" "$was_on" "$JUDGE"
	fi
	if [ "$was_on" = true ] && [ "$head" = "$listed" ]; then
		return 0
	fi
	local payload="" resp="" now=""
	payload="$(jq -n --arg id "$nid" --arg head "$head" \
		--arg headline "chore: bump project versions (#$n)" \
		--arg body "Signed-off-by: $BOT <$BOT_ID+$BOT@users.noreply.github.com>" \
		'{
			query: "mutation($input: EnablePullRequestAutoMergeInput!) { enablePullRequestAutoMerge(input: $input) { pullRequest { id } } }",
			variables: { input: {
				pullRequestId: $id, mergeMethod: "SQUASH", expectedHeadOid: $head,
				commitHeadline: $headline, commitBody: $body
			} }
		}')"
	resp="$(printf '%s\n' "$payload" | api graphql --input -)" || resp=""
	if jq -e '.data.enablePullRequestAutoMerge.pullRequest.id // empty' <<<"$resp" >/dev/null 2>&1; then
		return 0
	fi
	if [ "$was_on" = true ]; then
		now="$(auto_state "$n")"
		case "$now" in
		true) fail "#$n is open, its auto-merge could not be moved to the new head, and the auto-merge that was on is still on" ;;
		false) fail "#$n is open but auto-merge could not be enabled" ;;
		*) fail "#$n is open, its auto-merge could not be moved to the new head, and its state could not be read: auto-merge may still be on" ;;
		esac
	fi
	fail "#$n is open but auto-merge could not be enabled"
}

# refuse_many: more than one proposal of the job is open. Each of the first MAX_OPEN is judged;
# each that does not qualify has its auto-merge turned off when it is on. Then the run fails
# and names them all. More than MAX_OPEN is refused without judging, which keeps the calls
# inside the time budget.
refuse_many() {
	local rec num ref hsha nid auto names=""
	for rec in "${MINE[@]}"; do
		IFS='|' read -r num _ <<<"$rec"
		names+="${names:+, }#$num"
	done
	if [ "${#MINE[@]}" -le "$MAX_OPEN" ]; then
		for rec in "${MINE[@]}"; do
			IFS='|' read -r num ref hsha nid auto <<<"$rec"
			compare_branch "$ref"
			judge
			if [ -n "$JUDGE" ] && [ "$auto" = true ]; then
				disable_auto "$num" "$nid"
			fi
		done
	fi
	fail "more than one proposal is open ($names); close all but one, or all: the next run opens a fresh one"
}

# review_open: the job's open proposal, judged. With none, nothing. With one, the proposal is
# judged on a fresh compare: it is withdrawn and refused when it does not qualify. More than
# one is refused by refuse_many.
review_open() {
	if [ "${#MINE[@]}" -gt 1 ]; then
		refuse_many
	fi
	if [ "${#MINE[@]}" -eq 1 ]; then
		local num="" ref="" hsha="" nid="" auto=""
		IFS='|' read -r num ref hsha nid auto <<<"${MINE[0]}"
		compare_branch "$ref"
		judge
		if [ -n "$JUDGE" ]; then
			leave "$num" "$nid" "$auto" "$JUDGE"
		fi
	fi
}

# new_proposal BASE_SHA: the branch of this run at the base, the commit, the pull request
new_proposal() {
	local pr="" n="" nid="" re=$'^([0-9]+)\t(.+)$'
	api -X POST "repos/$REPO/git/refs" -f ref="refs/heads/$BRANCH" -f sha="$1" >/dev/null ||
		fail "creating $BRANCH failed"
	commit "$1" "$BRANCH"
	pr="$(api -X POST "repos/$REPO/pulls" -f head="$BRANCH" -f base="$BASE" \
		-f title="chore: bump project versions" \
		-f body="Sync of src/data/versions.json with the latest release of each project." \
		--jq '[.number, .node_id] | @tsv')" || fail "opening the pull request failed"
	[[ "$pr" =~ $re ]] || fail "opening the pull request failed"
	n="${BASH_REMATCH[1]}"
	nid="${BASH_REMATCH[2]}"
	label "$n"
	auto_merge "$n" "$nid" "$BRANCH" "$COMMIT_OID" "" false
	printf 'opened #%s\n' "$n"
}

# update_proposal NUMBER BRANCH HEAD NODE_ID AUTO: the job's open proposal, as listed
update_proposal() {
	local n="$1" ref="$2" hsha="$3" nid="$4" auto="$5"
	copy_of "$hsha" "$work/branch"
	if cmp -s -- "$work/branch" "$FILE"; then
		auto_merge "$n" "$nid" "$ref" "$hsha" "$hsha" "$auto"
		printf 'already proposed in #%s\n' "$n"
		exit 0
	fi
	compare_branch "$ref"
	judge
	if [ -n "$JUDGE" ]; then
		leave "$n" "$nid" "$auto" "$JUDGE"
	fi
	commit "$hsha" "$ref"
	auto_merge "$n" "$nid" "$ref" "$COMMIT_OID" "$hsha" "$auto"
	printf 'updated #%s\n' "$n"
}

propose() {
	job_checks
	local run_id="${GITHUB_RUN_ID:-}" attempt="${GITHUB_RUN_ATTEMPT:-}"
	[[ "$run_id" =~ ^[0-9]+$ && "$attempt" =~ ^[0-9]+$ ]] ||
		fail "GITHUB_RUN_ID and GITHUB_RUN_ATTEMPT must be the run's numbers"
	BRANCH="chore/version-bump-$run_id-$attempt"
	[[ "$BRANCH" =~ $JOB_BRANCH_RE ]] || fail "BRANCH is not a branch this job may write"
	[ -f "$FILE" ] || fail "$FILE is absent"

	work="$(mktemp -d)"
	local base_sha=""
	base_sha="$(api "repos/$REPO/git/ref/heads/$BASE" --jq .object.sha)" || fail "reading $BASE failed"
	[[ "$base_sha" =~ $SHA_RE ]] || fail "reading $BASE failed"
	copy_of "$base_sha" "$work/base"
	list_mine
	if cmp -s -- "$work/base" "$FILE"; then
		review_open
		printf 'nothing to propose\n'
		exit 0
	fi
	if [ "${#MINE[@]}" -eq 0 ]; then
		new_proposal "$base_sha"
	elif [ "${#MINE[@]}" -eq 1 ]; then
		local num="" ref="" hsha="" nid="" auto=""
		IFS='|' read -r num ref hsha nid auto <<<"${MINE[0]}"
		update_proposal "$num" "$ref" "$hsha" "$nid" "$auto"
	else
		refuse_many
	fi
}

# watch: the run with nothing to propose. It judges the job's open proposal the same way
# propose does, and writes nothing that qualifies; it never commits, opens or enables.
watch() {
	job_checks
	list_mine
	if [ "${#MINE[@]}" -eq 0 ]; then
		exit 0
	fi
	review_open
	local num="" ref="" hsha="" nid="" auto=""
	IFS='|' read -r num ref hsha nid auto <<<"${MINE[0]}"
	printf '#%s is waiting for its checks\n' "$num"
}

case "${1:-}" in
sync) sync ;;
propose) propose ;;
watch) watch ;;
*) fail "usage: version-bump.sh sync|propose|watch" ;;
esac
