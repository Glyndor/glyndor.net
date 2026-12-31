// The pages of the blog list: which articles each one holds, its address and
// its equivalent in the other language. Pure functions; read by the pages and,
// through sitemap-lastmod.ts, by astro.config.ts: relative imports only.
import { type Locale, locales, localizePath } from "../i18n";

export const ARTICLES_PER_PAGE = 10;
// A topic gets pages of its own from this many articles in a language.
export const TOPIC_THRESHOLD = 3;

// Up to this many pages every number is a link.
const ALL_NUMBERS = 7;

export interface Listable {
	slug: string;
	data: { date: Date; project?: string };
}

export type Articles = Record<Locale, readonly Listable[]>;

// Newest first; two of one day are ordered by address, so a page never shuffles.
export function newestFirst<T extends Listable>(articles: readonly T[]): T[] {
	return [...articles].sort(
		(a, b) => b.data.date.valueOf() - a.data.date.valueOf() || a.slug.localeCompare(b.slug),
	);
}

export function pageCount(total: number): number {
	return Math.max(1, Math.ceil(total / ARTICLES_PER_PAGE));
}

export function pageItems<T>(items: readonly T[], page: number): T[] {
	return items.slice((page - 1) * ARTICLES_PER_PAGE, page * ARTICLES_PER_PAGE);
}

export function ofTopic<T extends Listable>(articles: readonly T[], topic?: string): T[] {
	const sorted = newestFirst(articles);
	return topic ? sorted.filter((article) => article.data.project === topic) : sorted;
}

export function topicsWithPage(articles: readonly Listable[]): string[] {
	const counts = new Map<string, number>();
	for (const { data } of articles) {
		if (data.project) counts.set(data.project, (counts.get(data.project) ?? 0) + 1);
	}
	return [...counts]
		.filter(([, count]) => count >= TOPIC_THRESHOLD)
		.map(([topic]) => topic)
		.sort();
}

// The English address of a list page. Page 1 never carries a number.
export function listPath(page: number, topic?: string): string {
	if (topic) return page === 1 ? `/blog/topic/${topic}` : `/blog/topic/${topic}/${page}`;
	return page === 1 ? "/blog" : `/blog/page/${page}`;
}

function hasPage(articles: readonly Listable[], page: number, topic?: string): boolean {
	if (topic && !topicsWithPage(articles).includes(topic)) return false;
	return page <= pageCount(ofTopic(articles, topic).length);
}

// The same list page in each language that has it: what hreflang may name.
export function listEquivalents(
	articles: Articles,
	page: number,
	topic?: string,
): Partial<Record<Locale, string>> {
	return Object.fromEntries(
		locales
			.filter((locale) => hasPage(articles[locale], page, topic))
			.map((locale) => [locale, localizePath(listPath(page, topic), locale)]),
	);
}

// Where the language switcher leads from a list page: the same page where it
// exists, else the first page of the topic, else the blog.
export function listAlternates(
	articles: Articles,
	page: number,
	topic?: string,
): Record<Locale, string> {
	const same = listEquivalents(articles, page, topic);
	const firstIn = (locale: Locale): string =>
		localizePath(
			topic && hasPage(articles[locale], 1, topic) ? listPath(1, topic) : "/blog",
			locale,
		);
	return Object.fromEntries(
		locales.map((locale) => [locale, same[locale] ?? firstIn(locale)]),
	) as Record<Locale, string>;
}

export interface ListPage<T extends Listable> {
	page: number;
	pages: number;
	topic?: string;
	items: T[];
}

// Every list page of one language, the first one included.
export function listPages<T extends Listable>(articles: readonly T[]): ListPage<T>[] {
	return [undefined, ...topicsWithPage(articles)].flatMap((topic) => {
		const items = ofTopic(articles, topic);
		const pages = pageCount(items.length);
		return Array.from({ length: pages }, (_, index) => ({
			page: index + 1,
			pages,
			topic,
			items: pageItems(items, index + 1),
		}));
	});
}

// The numbers of the pagination; "gap" stands for the pages left out.
export function pageWindow(current: number, total: number): (number | "gap")[] {
	const all = Array.from({ length: total }, (_, index) => index + 1);
	if (total <= ALL_NUMBERS) return all;
	const shown = all.filter((n) => n === 1 || n === total || Math.abs(n - current) <= 1);
	return shown.flatMap((n, index) =>
		index > 0 && n - shown[index - 1] > 1 ? ["gap" as const, n] : [n],
	);
}

// The articles published just before and just after one of them.
export function neighbours<T extends Listable>(
	articles: readonly T[],
	slug: string,
): { older: T | undefined; newer: T | undefined } {
	const sorted = newestFirst(articles);
	const index = sorted.findIndex((article) => article.slug === slug);
	if (index < 0) return { older: undefined, newer: undefined };
	return { older: sorted[index + 1], newer: sorted[index - 1] };
}
