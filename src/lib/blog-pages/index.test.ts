import { describe, expect, test } from "bun:test";
import { blogListEntries, type PostSource } from "../sitemap-lastmod";
import {
	ARTICLES_PER_PAGE,
	listAlternates,
	listEquivalents,
	listPages,
	listPath,
	neighbours,
	newestFirst,
	pageCount,
	pageWindow,
	TOPIC_THRESHOLD,
	topicsWithPage,
} from ".";

// Article i is one day older than article i - 1.
function articles(count: number, project?: string, prefix = "post") {
	return Array.from({ length: count }, (_, i) => ({
		slug: `${prefix}-${String(i).padStart(3, "0")}`,
		data: { date: new Date(Date.UTC(2026, 0, 1) - i * 86_400_000), project },
	}));
}

test("the adopted sizes", () => {
	expect(ARTICLES_PER_PAGE).toBe(10);
	expect(TOPIC_THRESHOLD).toBe(3);
});

describe("pages of the blog", () => {
	for (const [total, pages, last] of [
		[0, 1, 0],
		[1, 1, 1],
		[10, 1, 10],
		[11, 2, 1],
		[21, 3, 1],
		[120, 12, 10],
	]) {
		test(`${total} articles make ${pages} pages`, () => {
			const lists = listPages(articles(total));
			expect(pageCount(total)).toBe(pages);
			expect(lists.length).toBe(pages);
			expect(lists.at(-1)?.items.length).toBe(last);
		});
	}

	test("every article is on one page, newest first", () => {
		const all = articles(120);
		const listed = listPages([...all].reverse()).flatMap((list) => list.items);
		expect(listed.map((a) => a.slug)).toEqual(all.map((a) => a.slug));
	});

	test("every page is reached by following numbers from page 1", () => {
		for (const total of [1, 7, 8, 12, 40]) {
			const seen = new Set([1]);
			for (const page of seen) {
				for (const n of pageWindow(page, total)) if (n !== "gap") seen.add(n);
			}
			expect(seen.size).toBe(total);
		}
	});

	test("two articles of one day keep one order", () => {
		const date = new Date(0);
		const pair = [
			{ slug: "b", data: { date } },
			{ slug: "a", data: { date } },
		];
		expect(newestFirst(pair).map((a) => a.slug)).toEqual(["a", "b"]);
	});
});

describe("the numbers of the pagination", () => {
	const cases: [number, number, (number | "gap")[]][] = [
		[1, 7, [1, 2, 3, 4, 5, 6, 7]],
		[2, 7, [1, 2, 3, 4, 5, 6, 7]],
		[4, 7, [1, 2, 3, 4, 5, 6, 7]],
		[7, 7, [1, 2, 3, 4, 5, 6, 7]],
		[1, 8, [1, 2, "gap", 8]],
		[2, 8, [1, 2, 3, "gap", 8]],
		[4, 8, [1, "gap", 3, 4, 5, "gap", 8]],
		[8, 8, [1, "gap", 7, 8]],
		[1, 12, [1, 2, "gap", 12]],
		[2, 12, [1, 2, 3, "gap", 12]],
		[6, 12, [1, "gap", 5, 6, 7, "gap", 12]],
		[12, 12, [1, "gap", 11, 12]],
	];
	for (const [current, total, expected] of cases) {
		test(`page ${current} of ${total}`, () => {
			expect(pageWindow(current, total)).toEqual(expected);
		});
	}
});

describe("topics", () => {
	test("a topic of 2 articles has no page; 3 and 11 have", () => {
		const all = [
			...articles(2, "epistle", "e"),
			...articles(3, "podman", "m"),
			...articles(11, "podup", "u"),
			...articles(4, undefined, "n"),
		];
		expect(topicsWithPage(all)).toEqual(["podman", "podup"]);
		const lists = listPages(all);
		const of = (topic: string) => lists.filter((list) => list.topic === topic);
		expect(of("epistle")).toEqual([]);
		expect(of("podman").map((list) => list.items.length)).toEqual([3]);
		expect(of("podup").map((list) => list.items.length)).toEqual([10, 1]);
	});

	test("page 1 never carries a number", () => {
		expect(listPath(1)).toBe("/blog");
		expect(listPath(1, "podup")).toBe("/blog/topic/podup");
		expect(listPath(2)).toBe("/blog/page/2");
		expect(listPath(2, "podup")).toBe("/blog/topic/podup/2");
	});
});

describe("alternates", () => {
	const uneven = {
		en: [...articles(21, "podup", "u"), ...articles(3, "podman", "m")],
		es: [...articles(11, "podup", "u"), ...articles(2, "podman", "m")],
	};

	test("the same page where the other language has it", () => {
		expect(listAlternates(uneven, 2)).toEqual({ en: "/blog/page/2", es: "/es/blog/pagina/2" });
		expect(listAlternates(uneven, 2, "podup")).toEqual({
			en: "/blog/topic/podup/2",
			es: "/es/blog/tema/podup/2",
		});
	});

	test("the blog when the other language has no such page", () => {
		expect(listAlternates(uneven, 3)).toEqual({ en: "/blog/page/3", es: "/es/blog" });
	});

	test("the topic's first page when it has the topic but not the page", () => {
		expect(listAlternates(uneven, 3, "podup")).toEqual({
			en: "/blog/topic/podup/3",
			es: "/es/blog/tema/podup",
		});
	});

	test("the blog when the other language has no page of the topic", () => {
		expect(listAlternates(uneven, 1, "podman")).toEqual({
			en: "/blog/topic/podman",
			es: "/es/blog",
		});
	});
});

describe("hreflang of an uneven blog", () => {
	const many = articles(21, "podup", "u");
	const few = articles(11, "podup", "u");

	for (const [name, sides, own, path, topicPath] of [
		[
			"only English has page 3",
			{ en: many, es: few },
			"en",
			"/blog/page/3",
			"/blog/topic/podup/3",
		],
		[
			"only Spanish has page 3",
			{ en: few, es: many },
			"es",
			"/es/blog/pagina/3",
			"/es/blog/tema/podup/3",
		],
	] as const) {
		test(name, () => {
			expect(listEquivalents(sides, 3)).toEqual({ [own]: path });
			expect(listEquivalents(sides, 3, "podup")).toEqual({ [own]: topicPath });
			expect(listEquivalents(sides, 2)).toEqual({
				en: "/blog/page/2",
				es: "/es/blog/pagina/2",
			});
		});
	}

	test("the switcher still leads to the first page", () => {
		expect(listAlternates({ en: few, es: many }, 3)).toEqual({
			en: "/blog",
			es: "/es/blog/pagina/3",
		});
		expect(listAlternates({ en: few, es: many }, 3, "podup")).toEqual({
			en: "/blog/topic/podup",
			es: "/es/blog/tema/podup/3",
		});
	});
});

describe("neighbours by date", () => {
	test("the middle one has both, the ends have one", () => {
		const all = articles(3);
		expect(neighbours(all, "post-001")).toEqual({ older: all[2], newer: all[0] });
		expect(neighbours(all, "post-000")).toEqual({ older: all[1], newer: undefined });
		expect(neighbours(all, "post-002")).toEqual({ older: undefined, newer: all[1] });
		expect(neighbours(all, "missing")).toEqual({ older: undefined, newer: undefined });
	});
});

describe("the list pages in the sitemap", () => {
	const post = (slug: string, day: number, kind = "guide", extra = ""): PostSource[] =>
		["en", "es"].map((locale) => ({
			name: `${slug}.${locale}.md`,
			text: `---\nurlSlug: ${slug}\nlocale: ${locale}\ndate: 2026-01-${String(day).padStart(2, "0")}\nkind: ${kind}\nproject: podup\n${extra}---\n`,
		}));
	const sources = Array.from({ length: 11 }, (_, i) => post(`p${i}`, i + 1)).flat();

	test("page 1 of the blog has no lastmod; later pages and topics take the newest article", () => {
		const entries = blogListEntries(sources);
		expect(entries.get("/blog")?.lastmod).toBeUndefined();
		expect(entries.get("/blog/page/2")?.lastmod).toEqual(new Date("2026-01-01"));
		expect(entries.get("/es/blog/tema/podup")?.lastmod).toEqual(new Date("2026-01-11"));
		expect(entries.get("/es/blog/pagina/2")?.alternates).toEqual({
			en: "/blog/page/2",
			es: "/es/blog/pagina/2",
		});
	});

	test("a page one language lacks names no alternate for it, in both directions", () => {
		for (const [own, path] of [
			["en", "/blog/page/2"],
			["es", "/es/blog/pagina/2"],
		]) {
			const uneven = sources.filter(
				({ name }) => name !== `p0.${own === "en" ? "es" : "en"}.md`,
			);
			expect(blogListEntries(uneven).get(path)?.alternates).toEqual({ [own]: path });
		}
	});

	test("a release note without a page of its own is not listed", () => {
		const hidden = post("podup-1-0-0", 20, "release");
		const shown = post("podup-2-0-0", 21, "release", "ownPage: true\n");
		const entries = blogListEntries([...sources, ...hidden, ...shown]);
		expect(entries.get("/blog/topic/podup/2")?.lastmod).toEqual(new Date("2026-01-02"));
	});
});
