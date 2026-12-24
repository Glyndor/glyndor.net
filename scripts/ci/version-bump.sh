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
set -euo pipefail

FILE="${FILE:-src/data/versions.json}"
TAG_RE='^[0-9A-Za-z][0-9A-Za-z.+_@-]{0,63}$'
REPO_RE='^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$'
BRANCH_RE='^[A-Za-z0-9._/-]+$'
work=""
tmp=""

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
		and all(keys_unsorted[]; test("\\AGlyndor/[A-Za-z0-9._-]+\\z"))' "$FILE" >/dev/null 2>&1; then
		fail "$FILE is not a map of Glyndor repositories to tags"
	fi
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

# commit EXPECTED_HEAD: commits FILE on BRANCH through the API, as BOT
commit() {
	local enc="" id="" msg="" b64="" payload="" resp="" oid=""
	enc="${BOT//\[/%5B}"
	enc="${enc//\]/%5D}"
	id="$(api "users/$enc" --jq .id)" || fail "reading the bot's identity failed"
	[[ "$id" =~ ^[0-9]+$ ]] || fail "reading the bot's identity failed"
	msg="$(printf 'Signed-off-by: %s <%s+%s@users.noreply.github.com>' "$BOT" "$id" "$BOT")"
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
	[ -n "$oid" ] || fail "the commit on $BRANCH was refused"
}

propose() {
	REPO="${REPO:-}"
	BASE="${BASE:-develop}"
	BRANCH="${BRANCH:-chore/version-bump}"
	BOT="${BOT:-glyndor-net-bot[bot]}"
	[[ "$REPO" =~ $REPO_RE ]] || fail "REPO is not owner/name"
	if ! [[ "$BRANCH" =~ $BRANCH_RE ]]; then
		fail "BRANCH is not a branch this job may write"
	fi
	case "$BRANCH" in
	-* | main | develop | "$BASE") fail "BRANCH is not a branch this job may write" ;;
	esac
	[ -f "$FILE" ] || fail "$FILE is absent"

	work="$(mktemp -d)"
	local base_sha="" open="" head_sha="" n=""
	base_sha="$(api "repos/$REPO/git/ref/heads/$BASE" --jq .object.sha)" || fail "reading $BASE failed"
	[ -n "$base_sha" ] || fail "reading $BASE failed"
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
		[ -n "$head_sha" ] || fail "reading $BRANCH failed"
		copy_of "$head_sha" "$work/branch"
		if cmp -s -- "$work/branch" "$FILE"; then
			label "$open"
			printf 'already proposed in #%s\n' "$open"
			exit 0
		fi
		commit "$head_sha"
		printf 'updated #%s\n' "$open"
		exit 0
	fi

	if api "repos/$REPO/git/ref/heads/$BRANCH" >/dev/null 2>&1; then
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
