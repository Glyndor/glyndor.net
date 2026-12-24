#!/usr/bin/env bash
# Keeps the version file of the site in step with the latest release of each project.
#
#   version-bump.sh sync     rewrites FILE in place with the latest release tag of every
#                            Glyndor repository it lists. Reads only, with GH_TOKEN. One
#                            "<repo>: <old> -> <new>" line per change; changed=0 or
#                            changed=1 is appended to GITHUB_OUTPUT when that is set.
#   version-bump.sh propose  opens or updates ONE pull request against BASE that carries
#                            FILE as it is in the working tree. The commit goes through
#                            the API, so GitHub signs it and no git credential is stored.
#
# The token (GH_TOKEN) is never printed: no command here traces or echoes it, and the
# errors name the step that failed, never a response body.
#
# Time budget: every call is capped at API_TIMEOUT seconds and runs one after the
# other. sync makes one call per repository (N); propose makes at most 11 calls (the base
# ref, the base copy, the open-proposal query, the branch probe, the commit read of a
# stale branch or of an open head, the bot id, the delete, the ref, the GraphQL commit,
# the pull request, the label). The job's timeout (10 minutes) therefore holds while
# (N + 11) * API_TIMEOUT < 600: with API_TIMEOUT=10 the workflow sets, that is N < 49;
# the 6 repositories today take 170 s.
set -euo pipefail

FILE="${FILE:-src/data/versions.json}"
TAG_RE='^[0-9A-Za-z][0-9A-Za-z.+_@-]{0,63}$'
REPO_RE='^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$'
# Branch names: segments of [A-Za-z0-9._-] joined by "/"; branch_ok refuses "." and ".."
# segments and a leading "-".
BRANCH_RE='^[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*$'
BASE_RE='^[A-Za-z0-9._/-]+$'
SHA_RE='^[0-9a-f]{40}$'
work=""
tmp=""
BOT_ID=""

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
	timeout "${API_TIMEOUT:-30}" gh api "$@"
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

# branch_ok NAME: NAME is segments of the branch alphabet joined by "/"; no segment is
# "." or "..", and none starts with "-"
branch_ok() {
	local -a segs=()
	[[ "$1" =~ $BRANCH_RE ]] || return 1
	IFS=/ read -ra segs <<<"$1"
	local seg=""
	for seg in "${segs[@]}"; do
		case "$seg" in
		. | .. | -*) return 1 ;;
		esac
	done
	return 0
}

sync() {
	check_file
	work="$(mktemp -d)"
	cp -- "$FILE" "$work/before"
	local -a repos=()
	local repo="" tag="" cur="" total=0 unread=0
	mapfile -t repos < <(jq -r 'keys_unsorted[]' "$FILE")
	total=${#repos[@]}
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

# copy_of REF OUTFILE: the version file as it is at REF, read through the API
copy_of() {
	local b64=""
	b64="$(api "repos/$REPO/contents/$FILE?ref=$1" --jq .content)" || fail "reading $FILE failed"
	printf '%s' "$b64" | base64 -d >"$2" 2>/dev/null || fail "reading $FILE failed"
}

# label NUMBER: the proposal carries the type:deps label (adding it twice is not an error)
label() {
	api -X POST "repos/$REPO/issues/$1/labels" -f 'labels[]=type:deps' >/dev/null ||
		fail "#$1 is open but could not be labelled"
}

# bot_id: the numeric id of BOT, read once through the API into BOT_ID
bot_id() {
	[ -n "$BOT_ID" ] && return 0
	local enc="${BOT//\[/%5B}"
	enc="${enc//\]/%5D}"
	BOT_ID="$(api "users/$enc" --jq .id)" || fail "reading the bot's identity failed"
	[[ "$BOT_ID" =~ ^[0-9]+$ ]] || fail "reading the bot's identity failed"
}

# own_commit SHA: succeeds only when GitHub says the commit was made as the app (its
# author id is the bot's) and that the commit is verified, which the API does for the
# commits this job makes; a commit pushed by a person with a forged author is not verified
own_commit() {
	local out="" aid="" ver=""
	bot_id
	out="$(api "repos/$REPO/commits/$1" --jq '[.author.id, .commit.verification.verified] | @tsv')" ||
		fail "reading the commit on $BRANCH failed"
	aid="${out%%$'\t'*}"
	ver="${out#*$'\t'}"
	if [ -n "$aid" ] && ! [[ "$aid" =~ ^[0-9]+$ ]]; then
		fail "reading the commit on $BRANCH failed"
	fi
	[ "$aid" = "$BOT_ID" ] && [ "$ver" = "true" ]
}

# commit EXPECTED_HEAD: commits FILE on BRANCH through the API, as BOT
commit() {
	local msg="" b64="" payload="" resp="" oid=""
	bot_id
	msg="$(printf 'Signed-off-by: %s <%s+%s@users.noreply.github.com>' "$BOT" "$BOT_ID" "$BOT")"
	b64="$(base64 -w0 <"$FILE")"
	payload="$(jq -n \
		--arg repo "$REPO" --arg branch "$BRANCH" --arg head "$1" \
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
	resp="$(printf '%s\n' "$payload" | api graphql --input -)" || fail "the commit on $BRANCH failed"
	oid="$(printf '%s' "$resp" | jq -r '.data.createCommitOnBranch.commit.oid // empty' 2>/dev/null)" || oid=""
	[[ "$oid" =~ $SHA_RE ]] || fail "the commit on $BRANCH was refused"
}

propose() {
	REPO="${REPO:-}"
	BASE="${BASE:-develop}"
	BRANCH="${BRANCH:-chore/version-bump}"
	BOT="${BOT:-glyndor-net-bot[bot]}"
	[[ "$REPO" =~ $REPO_RE ]] || fail "REPO is not owner/name"
	if ! [[ "$BASE" =~ $BASE_RE ]]; then
		fail "BASE is not a branch this job may compare against"
	fi
	case "$BASE" in
	*..* | -*) fail "BASE is not a branch this job may compare against" ;;
	esac
	if ! branch_ok "$BRANCH"; then
		fail "BRANCH is not a branch this job may write"
	fi
	case "$BRANCH" in
	-* | main | develop | "$BASE") fail "BRANCH is not a branch this job may write" ;;
	esac
	[ -f "$FILE" ] || fail "$FILE is absent"

	work="$(mktemp -d)"
	local base_sha="" open="" head_sha="" n=""
	base_sha="$(api "repos/$REPO/git/ref/heads/$BASE" --jq .object.sha)" || fail "reading $BASE failed"
	[[ "$base_sha" =~ $SHA_RE ]] || fail "reading $BASE failed"
	copy_of "$base_sha" "$work/base"
	if cmp -s -- "$work/base" "$FILE"; then
		printf 'nothing to propose\n'
		exit 0
	fi

	open="$(api "repos/$REPO/pulls?state=open&base=$BASE&head=${REPO%%/*}:$BRANCH" --jq '.[0].number // empty')" ||
		fail "reading the open proposals failed"
	if [ -n "$open" ]; then
		[[ "$open" =~ ^[0-9]+$ ]] || fail "reading the open proposals failed"
		head_sha="$(api "repos/$REPO/git/ref/heads/$BRANCH" --jq .object.sha)" || fail "reading $BRANCH failed"
		[[ "$head_sha" =~ $SHA_RE ]] || fail "reading $BRANCH failed"
		copy_of "$head_sha" "$work/branch"
		if cmp -s -- "$work/branch" "$FILE"; then
			label "$open"
			printf 'already proposed in #%s\n' "$open"
			exit 0
		fi
		if ! own_commit "$head_sha"; then
			fail "#$open holds a commit this job did not make; it is left alone"
		fi
		commit "$head_sha"
		printf 'updated #%s\n' "$open"
		exit 0
	fi

	# A branch that exists is deleted only when its head is base_sha or a commit this job
	# made; "not found" (HTTP 404) means there is no branch; any other failure stops the run.
	local probe="" perr="$work/probe.err"
	if ! probe="$(api "repos/$REPO/git/ref/heads/$BRANCH" --jq .object.sha 2>"$perr")"; then
		if grep -qF 'HTTP 404' "$perr"; then
			probe=""
		else
			fail "reading $BRANCH failed"
		fi
	fi
	if [ -n "$probe" ]; then
		[[ "$probe" =~ $SHA_RE ]] || fail "reading $BRANCH failed"
		if [ "$probe" != "$base_sha" ] && ! own_commit "$probe"; then
			fail "the branch $BRANCH holds a commit this job did not make; it is left alone"
		fi
		api -X DELETE "repos/$REPO/git/refs/heads/$BRANCH" >/dev/null || fail "deleting $BRANCH failed"
	fi
	api -X POST "repos/$REPO/git/refs" -f ref="refs/heads/$BRANCH" -f sha="$base_sha" >/dev/null ||
		fail "creating $BRANCH failed"
	commit "$base_sha"
	n="$(api -X POST "repos/$REPO/pulls" -f head="$BRANCH" -f base="$BASE" \
		-f title="chore: bump project versions" \
		-f body="Sync of src/data/versions.json with the latest release of each project." \
		--jq .number)" || fail "opening the pull request failed"
	[[ "$n" =~ ^[0-9]+$ ]] || fail "opening the pull request failed"
	label "$n"
	printf 'opened #%s\n' "$n"
}

case "${1:-}" in
sync) sync ;;
propose) propose ;;
*) fail "usage: version-bump.sh sync|propose" ;;
esac
