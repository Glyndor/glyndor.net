import { describe, expect, test } from "bun:test";
import { readdirSync, readFileSync } from "node:fs";
import { hadNotePage, versionOf } from "../releases";
import { parseFrontmatter } from "../sitemap-lastmod";
import { blogRedirects, noteRedirect } from "./build";

const dir = new URL("../../content/blog/", import.meta.url);
const posts = readdirSync(dir)
	.filter((name) => name.endsWith(".md"))
	.map((name) => parseFrontmatter(readFileSync(new URL(name, dir), "utf8")));

// The short notes that had a page of their own.
const notes = (program: string) => [
	...new Set(
		posts
			.filter((post) => post.project === program && post.kind === "release")
			.map((post) => versionOf(post.urlSlug, program))
			.filter((version) => hadNotePage(program, version)),
	),
];

const written = readFileSync(new URL("../../../public/_redirects", import.meta.url), "utf8")
	.split("\n")
	.filter((line) => line.startsWith("/blog") || line.startsWith("/es/blog"));

describe("noteRedirect", () => {
	test("points each language at the version on its page of changes", () => {
		expect(noteRedirect("en", "podup", "1.10.1")).toBe(
			"/blog/podup-1-10-1 /changes/podup#v1-10-1 301",
		);
		expect(noteRedirect("es", "podup", "1.10.1")).toBe(
			"/es/blog/podup-1-10-1 /es/cambios/podup#v1-10-1 301",
		);
	});
});

describe("public/_redirects", () => {
	test("holds exactly the redirects of the short notes and the old lists", () => {
		const expected = blogRedirects({ podup: notes("podup"), epistle: notes("epistle") });
		expect(written).toEqual(expected);
	});

	test("covers both languages of every short note", () => {
		expect(notes("podup").length).toBe(35);
		expect(written.filter((line) => line.includes("#v")).length).toBe(70);
	});

	test("never redirects a post that keeps its page", () => {
		for (const post of posts.filter((p) => p.ownPage === "true" || p.kind === "guide")) {
			expect(written.some((line) => line.startsWith(`/blog/${post.urlSlug} `))).toBe(false);
		}
	});
});
