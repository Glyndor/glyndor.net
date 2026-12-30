// The redirects of public/_redirects that keep the old blog addresses alive:
// each short release note now lives on its program's page of changes, and the
// numbered and filtered lists of the blog are gone.
import { type Locale, locales, localizePath } from "../i18n";
import { anchorOf, type ChangeProgram, changePrograms, compareVersionsDesc } from "../releases";

// The pages the blog had when its lists were paginated: 10 posts each.
const listPages: Record<ChangeProgram | "all", number> = { all: 4, podup: 4, epistle: 1 };

export function noteRedirect(locale: Locale, program: ChangeProgram, version: string): string {
	const from = localizePath(`/blog/${program}-${version.replaceAll(".", "-")}`, locale);
	const to = localizePath(`/changes/${program}`, locale);
	return `${from} ${to}#${anchorOf(version)} 301`;
}

function listRedirects(locale: Locale): string[] {
	const rules: string[] = [];
	const lists = [
		{ base: "/blog", to: "/blog", pages: listPages.all, first: 2 },
		...changePrograms.map((program) => ({
			base: `/blog/project/${program}`,
			to: `/changes/${program}`,
			pages: listPages[program],
			first: 1,
		})),
	];
	for (const list of lists) {
		for (let page = list.first; page <= list.pages; page++) {
			const path = page === 1 ? list.base : `${list.base}/${page}`;
			rules.push(`${localizePath(path, locale)} ${localizePath(list.to, locale)} 301`);
		}
	}
	return rules;
}

// `notes` are the versions of the short notes, per program.
export function blogRedirects(notes: Record<ChangeProgram, readonly string[]>): string[] {
	return locales.flatMap((locale) => [
		...changePrograms.flatMap((program) =>
			[...notes[program]]
				.sort(compareVersionsDesc)
				.map((version) => noteRedirect(locale, program, version)),
		),
		...listRedirects(locale),
	]);
}
