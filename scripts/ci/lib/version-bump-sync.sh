# shellcheck shell=bash
# shellcheck disable=SC2154 # the constants are set by version-bump.sh, which sources this file
# The "sync" half of version-bump.sh: rewrites the version file and the release list in the
# working tree. Reads only. Sourced, not executed.

# check_file: FILE must be a JSON object of Glyndor repositories to strings
check_file() {
	if ! jq -e 'type == "object" and all(.[]; type == "string")
		and all(keys_unsorted[]; test("\\AGlyndor/[A-Za-z0-9._-]+\\z")
			and (split("/") | length == 2) and (split("/")[1] | test("\\A\\.\\.?\\z") | not))' "$FILE" >/dev/null 2>&1; then
		fail "$FILE is not a map of Glyndor repositories to tags"
	fi
}

# check_list: LIST must map the programs of the site to their releases, nothing else
check_list() {
	if ! jq -e 'type == "object" and (keys - ["epistle", "podup"] == [])
		and all(.[]; type == "array" and all(.[]; type == "object" and (keys - ["breaking", "date", "version"] == [])
			and ((has("breaking") | not) or (.breaking | type == "boolean"))
			and (.date | type == "string" and test("\\A[0-9]{4}-[0-9]{2}-[0-9]{2}\\z"))
			and (.version | type == "string" and test("\\A[0-9]+\\.[0-9]+\\.[0-9]+\\z"))))' "$LIST" >/dev/null 2>&1; then
		fail "$LIST is not a list of releases per program"
	fi
}

# sync_list: adds to LIST the published releases of each program it names. Only the newest
# page is read (one call each); what the list already holds stays. A release is a tag
# vX.Y.Z with a publication day, neither a draft nor a prerelease; anything else is left out.
# A release whose notes have a heading for breaking or incompatible changes is marked
# "breaking"; a mark the list already holds stays.
sync_list() {
	local program="" page=""
	local -a programs=()
	mapfile -t programs < <(jq -r 'keys_unsorted[]' "$LIST")
	for program in "${programs[@]}"; do
		if ! page="$(api "repos/Glyndor/$program/releases?per_page=100" 2>/dev/null)" ||
			! page="$(jq -c '[.[] | select((.draft or .prerelease) | not)
				| select((.tag_name | type == "string") and (.tag_name | test("\\Av[0-9]+\\.[0-9]+\\.[0-9]+\\z")))
				| select((.published_at | type == "string") and (.published_at | test("\\A[0-9]{4}-[0-9]{2}-[0-9]{2}T")))
				| {date: .published_at[0:10], version: .tag_name[1:]}
					+ (if (.body // "" | type == "string" and test("(^|\n)#{1,4}[ \t]+(⚠️[ \t]*)?(Breaking|Incompatible)"))
						then {breaking: true} else {} end)]' <<<"$page" 2>/dev/null)"; then
			warn "$program: its releases could not be read; the list stays as it is"
			continue
		fi
		tmp="$(mktemp "$LIST.XXXXXX")"
		jq --tab --arg p "$program" --argjson new "$page" \
			'.[$p] = (reduce (.[$p] + $new)[] as $r ({}; .[$r.version] = (.[$r.version] + $r))
				| [.[]] | sort_by(.version | split(".") | map(tonumber)) | reverse)' "$LIST" >"$tmp"
		if cmp -s -- "$tmp" "$LIST"; then
			rm -f -- "$tmp"
		else
			mv -- "$tmp" "$LIST"
			printf '%s: the release list changed\n' "$program"
		fi
		tmp=""
	done
}

sync() {
	[ "$FILE" = "$JOB_FILE" ] || fail "FILE is not the version file"
	check_file
	check_list
	work="$(mktemp -d)"
	cp -- "$FILE" "$work/before"
	cp -- "$LIST" "$work/list-before"
	local -a repos=()
	local repo="" tag="" cur="" total=0 unread=0
	mapfile -t repos < <(jq -r 'keys_unsorted[]' "$FILE")
	total=${#repos[@]}
	[ "$total" -le "$MAX_REPOS" ] || fail "the version file lists more repositories than this job may read"
	for repo in "${repos[@]}"; do
		tag=""
		if ! tag="$(api "repos/$repo/releases/latest" --jq '.tag_name // empty' 2>"$work/rel.err")"; then
			tag=""
			# A project with no published release answers 404: that is normal, not a failed read.
			if grep -qF 'HTTP 404' "$work/rel.err"; then
				printf '%s: has no published release; its version stays as it is\n' "$repo"
				continue
			fi
		fi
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
	sync_list
	local changed=0
	if ! cmp -s -- "$work/before" "$FILE" || ! cmp -s -- "$work/list-before" "$LIST"; then
		changed=1
	fi
	if [ -n "${GITHUB_OUTPUT:-}" ]; then
		printf 'changed=%s\n' "$changed" >>"$GITHUB_OUTPUT"
	fi
}
