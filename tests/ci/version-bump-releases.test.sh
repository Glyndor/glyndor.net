#!/usr/bin/env bash
# The release list of the version sync: what sync reads into src/data/releases.json, and
# that the proposal carries it with the version file and nothing else.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SCRIPT="${SCRIPT:-$ROOT/scripts/ci/version-bump.sh}"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/version-bump-releases.XXXXXX")"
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

RELEASES="repos/Glyndor/podup/releases?per_page=100"

# rel TAG PUBLISHED DRAFT PRERELEASE: one release as the API lists it
rel() {
	jq -cn --arg t "$1" --arg p "$2" --argjson d "$3" --argjson r "$4" \
		'{tag_name: $t, published_at: $p, draft: $d, prerelease: $r}'
}

# listed: the versions of the list of the case, in order, on one line
listed() {
	jq -r '[.podup[].version] | join(" ")' "$CASE/src/data/releases.json"
}

# sync_case NAME: the version file is current, so only the list can change
sync_case() {
	new_case "$1"
	seed "$V_OLD"
	answer GET repos/Glyndor/podup/releases/latest '{"tag_name":"v3.4.1"}'
}

# R1: new releases are added, newest version first by number; what was there stays
sync_case r1-added
answer GET "$RELEASES" "[$(rel v3.10.0 2026-09-02T10:00:00Z false false),$(rel v3.9.0 2026-09-01T10:00:00Z false false)]"
run_script sync GITHUB_OUTPUT="$CASE/out"
expect r1-added 0 "podup: the release list changed"
check r1-order [ "$(listed)" = "3.10.0 3.9.0 3.4.1" ]
check r1-changed-1 line_in "$CASE/out" changed=1
check r1-day [ "$(jq -r '.podup[0].date' "$CASE/src/data/releases.json")" = 2026-09-02 ]

# R2: a release already listed changes nothing
sync_case r2-same
cp -- "$CASE/src/data/releases.json" "$CASE/list-before"
answer GET "$RELEASES" "[$(rel v3.4.1 2026-08-01T10:00:00Z false false)]"
run_script sync GITHUB_OUTPUT="$CASE/out"
expect r2-same 0 ""
check r2-bytes same_bytes "$CASE/src/data/releases.json" "$CASE/list-before"
check r2-changed-0 line_in "$CASE/out" changed=0

# R3: drafts, prereleases, tags of another shape and a missing day are left out
sync_case r3-refused
answer GET "$RELEASES" "[$(rel v4.0.0 2026-09-01T10:00:00Z true false),$(rel v4.0.1 2026-09-01T10:00:00Z false true),$(rel 'v4.0.2"; rm -rf /' 2026-09-01T10:00:00Z false false),$(rel v4.0.3-rc1 2026-09-01T10:00:00Z false false),$(rel v4.0.4 soon false false)]"
run_script sync GITHUB_OUTPUT="$CASE/out"
expect r3-refused 0 ""
check r3-nothing-added [ "$(listed)" = "3.4.1" ]

# R4: an unreadable or unexpected answer is a warning; the list stays
sync_case r4-fails
marker GET "$RELEASES" fail
run_script sync GITHUB_OUTPUT="$CASE/out"
expect r4-fails 0 "::warning::podup: its releases could not be read"
check r4-kept [ "$(listed)" = "3.4.1" ]

sync_case r4-not-json
answer GET "$RELEASES" 'not json'
run_script sync GITHUB_OUTPUT="$CASE/out"
expect r4-not-json 0 "::warning::podup: its releases could not be read"
check r4-not-json-kept [ "$(listed)" = "3.4.1" ]

# R5: a list of another shape, or naming another repository, stops before any call
bad_lists=('[]' '{"other": []}' '{"podup": [{"version": "1.0.0"}]}' '{"podup": [{"version": "v1", "date": "2026-01-01"}]}')
for i in 0 1 2 3; do
	new_case "r5-$i"
	seed "$V_OLD"
	put "$CASE/src/data/releases.json" "${bad_lists[$i]}"
	run_script sync GITHUB_OUTPUT="$CASE/out"
	expect "r5-$i" 1 "::error::src/data/releases.json is not a list of releases per program"
	check "r5-$i-no-call" no_log
done

# R9: the notes decide the mark: a heading marks the release, a word in a sentence,
# empty or absent notes do not; a mark already in the list stays
noted() {
	rel "$1" 2026-09-01T10:00:00Z false false | jq -c --arg b "$2" '.body = $b'
}
marked() {
	jq -r '[.podup[] | select(.breaking) | .version] | join(" ")' "$CASE/src/data/releases.json"
}
sync_case r9-notes
answer GET "$RELEASES" "[$(noted v4.0.0 $'Intro\r\n\r\n## ⚠️ Breaking changes\r\n- x'),$(noted v4.1.0 $'## Incompatible — read this\n- x'),$(noted v4.2.0 'This is not a Breaking change.'),$(noted v4.3.0 ''),$(rel v4.4.0 2026-09-01T10:00:00Z false false),$(noted v4.5.0 $'## Fixed\n- x')]"
run_script sync GITHUB_OUTPUT="$CASE/out"
expect r9-notes 0 "podup: the release list changed"
check r9-marked [ "$(marked)" = "4.1.0 4.0.0" ]

sync_case r9-sticky
put "$CASE/src/data/releases.json" '{"podup": [{"version": "3.4.1", "date": "2026-08-01", "breaking": true}]}'
answer GET "$RELEASES" "[$(rel v3.4.1 2026-08-01T10:00:00Z false false)]"
run_script sync GITHUB_OUTPUT="$CASE/out"
expect r9-sticky 0 ""
check r9-kept [ "$(marked)" = "3.4.1" ]

# R6: only the list changed: it is proposed, and the commit carries both files
propose_case r6-list-only "$V_OLD" "$V_OLD"
answer GET "$RP/contents/src/data/releases.json?ref=$BASE_SHA" '{"content":"e30K"}'
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/releases.json"]'
run_script propose
expect r6-list-only 0 "opened #7"
commit_body
check r6-second-path field_is '.variables.input.fileChanges.additions[1].path' 'src/data/releases.json'
check r6-two-files field_is '.variables.input.fileChanges.additions | length' 2
jq -r '.variables.input.fileChanges.additions[1].contents' "$CASE/body.json" | base64 -d >"$CASE/decoded-list"
check r6-contents same_bytes "$CASE/decoded-list" "$CASE/src/data/releases.json"

# R7: both files qualify; a third one, or no file at all, does not
propose_case r7-both "$V_OLD" "$V_NEW"
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/releases.json","src/data/versions.json"]'
run_script propose
expect r7-both 0 "opened #7"

update_case r7-third "$V_OLD"
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '["src/data/releases.json","src/data/versions.json","src/x.ts"]'
run_script propose
expect r7-third 1 "::error::#7 holds a file other than the version file and the release list"
check r7-third-no-write no_writes

update_case r7-none "$V_OLD"
compare_answer "$BR" 373168152 19864447 true '"valid"' 1 '[]'
run_script propose
expect r7-none 1 "::error::#7 holds a file other than the version file and the release list"

# R8: the list is absent from the tree, or its copy on the base cannot be read
propose_case r8-absent "$V_OLD" "$V_NEW"
rm -- "$CASE/src/data/releases.json"
run_script propose
expect r8-absent 1 "::error::src/data/releases.json is absent"
check r8-absent-no-call no_log

propose_case r8-unreadable "$V_OLD" "$V_NEW"
marker GET "$RP/contents/src/data/releases.json?ref=$BASE_SHA" fail
run_script propose
expect r8-unreadable 1 "::error::reading src/data/releases.json failed"
check r8-unreadable-no-write no_writes

finish version-bump-releases
