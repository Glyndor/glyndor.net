import { describe, expect, test } from "bun:test";
import { readdirSync } from "node:fs";
import { blogSources, parseFrontmatter, postLastmods } from "@/lib/sitemap-lastmod";

const en = `---
urlSlug: podup-3-0-0
locale: en
title: "podup 3.0.0"
date: 2026-07-20
---

Body.
`;

const es = `---
urlSlug: podup-3-0-0
locale: es
title: "podup 3.0.0"
date: 2026-07-21
---
`;

describe("parseFrontmatter", () => {
	test("reads key: value lines and strips the quotes", () => {
		expect(parseFrontmatter(en)).toMatchObject({
			urlSlug: "podup-3-0-0",
			locale: "en",
			title: "podup 3.0.0",
			date: "2026-07-20",
		});
	});

	test("strips single quotes as it strips double quotes", () => {
		expect(
			parseFrontmatter("---\nurlSlug: 'podup-3-0-0'\ndate: '2026-07-20'\n---\n"),
		).toMatchObject({
			urlSlug: "podup-3-0-0",
			date: "2026-07-20",
		});
	});

	test("reads nothing without a frontmatter block", () => {
		expect(parseFrontmatter("# Just a body\n")).toEqual({});
	});
});

describe("postLastmods", () => {
	test("maps each language's post to its own page, with its own date", () => {
		const lastmods = postLastmods([
			{ name: "podup-3-0-0.en.md", text: en },
			{ name: "podup-3-0-0.es.md", text: es },
		]);
		expect(lastmods.get("/blog/podup-3-0-0")?.toISOString()).toBe("2026-07-20T00:00:00.000Z");
		expect(lastmods.get("/es/blog/podup-3-0-0")?.toISOString()).toBe(
			"2026-07-21T00:00:00.000Z",
		);
		expect(lastmods.size).toBe(2);
	});

	test("maps a single-quoted date like a double-quoted one", () => {
		const lastmods = postLastmods([
			{ name: "a.en.md", text: en.replace("date: 2026-07-20", "date: '2026-07-20'") },
		]);
		expect(lastmods.get("/blog/podup-3-0-0")?.toISOString()).toBe("2026-07-20T00:00:00.000Z");
	});

	test("throws on a post without its URL slug, locale or date, and names the file", () => {
		expect(() =>
			postLastmods([{ name: "bare.md", text: "---\nlocale: en\ndate: 2026-07-20\n---\n" }]),
		).toThrow("bare.md: blog post without urlSlug, locale or date");
	});

	test("throws on a date that is not a real ISO date, and names the file", () => {
		for (const date of ["2026-02-30", "2026-13-01", "20 July 2026", "2026-7-2", "nope"]) {
			expect(() =>
				postLastmods([
					{ name: "bad.en.md", text: en.replace("date: 2026-07-20", `date: ${date}`) },
				]),
			).toThrow(`bad.en.md: date "${date}" is not a real ISO date (YYYY-MM-DD)`);
		}
	});

	test("throws when two sources have the same urlSlug and locale, and names both", () => {
		expect(() =>
			postLastmods([
				{ name: "first.en.md", text: en },
				{ name: "second.en.md", text: en.replace("date: 2026-07-20", "date: 2026-07-22") },
			]),
		).toThrow("second.en.md: same urlSlug and locale as first.en.md");
	});
});

describe("blogLastmods on the real posts", () => {
	const dir = new URL("../content/blog/", import.meta.url);
	const files = readdirSync(dir).filter((name) => name.endsWith(".md"));

	test("maps every post file to a page with a valid date", () => {
		const lastmods = postLastmods(blogSources(dir));
		expect(lastmods.size).toBe(files.length);
		for (const date of lastmods.values()) {
			expect(Number.isNaN(date.getTime())).toBe(false);
		}
	});
});
