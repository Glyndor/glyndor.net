// The release notes of one program, as its page of changes lists them. Pure
// functions: no access to the content collection, so they are unit tested.

// The programs that have a page of changes.
export const changePrograms = ["podup", "epistle"] as const;
export type ChangeProgram = (typeof changePrograms)[number];

// The short notes that had a page of their own, and so have an address that
// redirects: podup from 1.0.0 to 3.5.0.
export function hadNotePage(program: string, version: string): boolean {
	return (
		program === "podup" &&
		compareVersionsDesc(version, "1.0.0") <= 0 &&
		compareVersionsDesc(version, "3.5.0") >= 0
	);
}

// A published version, as src/data/releases.json lists it.
export interface Published {
	version: string;
	date: string;
	// Set by the version sync when the release notes list breaking changes.
	breaking?: boolean;
}

// Every version of a program, newest first: the listed ones, each with its
// note when there is one. A note of a version that the list does not hold yet
// is shown too.
export function withNotes<T extends { version: string; date: string }>(
	listed: readonly Published[],
	notes: readonly T[],
): { version: string; date: string; breaking: boolean; note: T | undefined }[] {
	const byVersion = new Map(notes.map((note) => [note.version, note]));
	const all = new Map(listed.map((item) => [item.version, item.date]));
	const breaking = new Set(listed.filter((item) => item.breaking).map((item) => item.version));
	for (const note of notes) all.set(note.version, note.date);
	return [...all]
		.map(([version, date]) => ({
			version,
			date,
			breaking: breaking.has(version),
			note: byVersion.get(version),
		}))
		.sort((a, b) => compareVersionsDesc(a.version, b.version));
}

export interface PostKind {
	kind: "guide" | "release";
	ownPage: boolean;
}

// Guides and the releases that keep a page of their own: the posts with an
// address, listed by the feeds, llms.txt and the blog index.
export function hasOwnPage(post: PostKind): boolean {
	return post.kind === "guide" || post.ownPage;
}

// "podup-1-10-1" of program "podup" is version "1.10.1".
export function versionOf(slug: string, program: string): string {
	const match = new RegExp(`^${program}-(\\d+)-(\\d+)-(\\d+)$`).exec(slug);
	if (!match) throw new Error(`not a release slug of ${program}: ${slug}`);
	return `${match[1]}.${match[2]}.${match[3]}`;
}

export function anchorOf(version: string): string {
	return `v${version.replaceAll(".", "-")}`;
}

// A calendar day written for the reader; the day is not moved by a time zone.
export function formatDay(locale: string, day: string): string {
	return new Intl.DateTimeFormat(locale, {
		year: "numeric",
		month: "long",
		day: "numeric",
		timeZone: "UTC",
	}).format(new Date(`${day}T00:00:00Z`));
}

export function releaseUrl(program: string, version: string): string {
	return `https://github.com/Glyndor/${program}/releases/tag/v${version}`;
}

// Newest first, by version number rather than by date: several versions were
// published on one day.
export function compareVersionsDesc(a: string, b: string): number {
	const left = a.split(".").map(Number);
	const right = b.split(".").map(Number);
	for (let i = 0; i < Math.max(left.length, right.length); i++) {
		const difference = (right[i] ?? 0) - (left[i] ?? 0);
		if (difference !== 0) return difference;
	}
	return 0;
}

const actionMarkers = [
	/\*\*(?:Breaking|Incompatible|Incompatible changes|Cambios incompatibles):\*\*/,
	/^## (?:Incompatible|Before you update|Antes de actualizar)\s*$/m,
	/^## (?:Changed in [\d.]+ that can need an edit|Cambiado en [\d.]+ que puede pedir una edición)\s*$/m,
];

// Whether a note says something that the reader may have to do.
export function needsAction(body: string): boolean {
	return actionMarkers.some((marker) => marker.test(body));
}

export interface VersionGroup<T> {
	major: string;
	items: T[];
}

// The versions, already newest first, one group per major version.
export function groupByMajor<T extends { version: string }>(
	items: readonly T[],
): VersionGroup<T>[] {
	const groups: VersionGroup<T>[] = [];
	for (const item of items) {
		const major = item.version.split(".")[0];
		const last = groups.at(-1);
		if (last && last.major === major) last.items.push(item);
		else groups.push({ major, items: [item] });
	}
	return groups;
}
