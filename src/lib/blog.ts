import { getCollection } from "astro:content";
import releases from "@/data/releases.json";
import type { Locale } from "@/lib/i18n";
import {
	anchorOf,
	type ChangeProgram,
	hasOwnPage,
	needsAction,
	versionOf,
	withNotes,
} from "@/lib/releases";

async function entriesOf(locale: Locale) {
	const entries = await getCollection("blog", (entry) => entry.data.locale === locale);
	return entries.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf());
}

// The posts that have their own page, newest first.
export async function getPagePosts(locale: Locale) {
	const entries = await entriesOf(locale);
	return entries
		.filter((entry) => hasOwnPage(entry.data))
		.map((entry) => ({ slug: entry.data.urlSlug, data: entry.data, entry }));
}

// Every published version of a program, newest first, with its note when the
// site has one.
export async function getReleases(locale: Locale, program: ChangeProgram) {
	const entries = await entriesOf(locale);
	const notes = entries
		.filter((entry) => entry.data.kind === "release" && entry.data.project === program)
		.map((entry) => ({
			version: versionOf(entry.data.urlSlug, program),
			date: entry.data.date.toISOString().slice(0, 10),
			needsAction: needsAction(entry.body ?? ""),
			entry,
		}));
	return withNotes(releases[program], notes).map((release) => ({
		...release,
		anchor: anchorOf(release.version),
	}));
}

export type Release = Awaited<ReturnType<typeof getReleases>>[number];
