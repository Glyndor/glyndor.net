import { describe, expect, test } from "bun:test";
import { canonicalUrl, normalizePath } from ".";

describe("normalizePath", () => {
	const cases: [string, string][] = [
		["/", "/"],
		["/index.html", "/"],
		["/index", "/"],
		["/es", "/es"],
		["/es/", "/es"],
		["/es.html", "/es"],
		["/es/index.html", "/es"],
		["/projects.html", "/projects"],
		["/projects/index.html", "/projects"],
		["/projects/podup.html", "/projects/podup"],
		["/es/proyectos/helmly-agent.html", "/es/proyectos/helmly-agent"],
		["/support.html", "/support"],
		["/es/apoyar.html", "/es/apoyar"],
		["/blog.html", "/blog"],
		["/blog/2.html", "/blog/2"],
		["/blog/podup-1-0-0.html", "/blog/podup-1-0-0"],
		["/es/blog/project/podup.html", "/es/blog/project/podup"],
		["/blog/project/podup/3.html", "/blog/project/podup/3"],
		["/404.html", "/404"],
		["/es/404.html", "/es/404"],
		["/projects/", "/projects"],
		["/projects", "/projects"],
	];

	for (const [input, expected] of cases) {
		test(`${input} becomes ${expected}`, () => {
			expect(normalizePath(input)).toBe(expected);
		});
	}

	test("a segment that only starts with index is kept", () => {
		expect(normalizePath("/blog/indexing.html")).toBe("/blog/indexing");
	});
});

describe("canonicalUrl", () => {
	test("the root keeps its slash", () => {
		expect(canonicalUrl("/index.html", "https://glyndor.net")).toBe("https://glyndor.net/");
	});

	test("a page is written without its file extension", () => {
		expect(canonicalUrl("/es/proyectos.html", new URL("https://glyndor.net"))).toBe(
			"https://glyndor.net/es/proyectos",
		);
	});
});
