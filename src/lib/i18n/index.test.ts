import { describe, expect, test } from "bun:test";
import { guideSlugs, localizePath, stripLocale } from ".";

// Built pathname, canonical path, English URL, Spanish URL.
const pages: [string, string, string, string][] = [
	["/index.html", "/", "/", "/es"],
	["/es.html", "/", "/", "/es"],
	["/support.html", "/support", "/support", "/es/apoyar"],
	["/es/apoyar.html", "/support", "/support", "/es/apoyar"],
	["/projects.html", "/projects", "/projects", "/es/proyectos"],
	["/es/proyectos.html", "/projects", "/projects", "/es/proyectos"],
	["/projects/podup.html", "/projects/podup", "/projects/podup", "/es/proyectos/podup"],
	["/es/proyectos/podup.html", "/projects/podup", "/projects/podup", "/es/proyectos/podup"],
	["/architecture.html", "/architecture", "/architecture", "/es/arquitectura"],
	["/es/arquitectura.html", "/architecture", "/architecture", "/es/arquitectura"],
	["/install.html", "/install", "/install", "/es/instalar"],
	["/es/instalar.html", "/install", "/install", "/es/instalar"],
	["/blog.html", "/blog", "/blog", "/es/blog"],
	["/es/blog.html", "/blog", "/blog", "/es/blog"],
	["/blog/2.html", "/blog/2", "/blog/2", "/es/blog/2"],
	["/es/blog/2.html", "/blog/2", "/blog/2", "/es/blog/2"],
	["/blog/podup-1-0-0.html", "/blog/podup-1-0-0", "/blog/podup-1-0-0", "/es/blog/podup-1-0-0"],
	["/es/blog/podup-1-0-0.html", "/blog/podup-1-0-0", "/blog/podup-1-0-0", "/es/blog/podup-1-0-0"],
	[
		"/blog/project/podup.html",
		"/blog/project/podup",
		"/blog/project/podup",
		"/es/blog/project/podup",
	],
	[
		"/es/blog/project/podup.html",
		"/blog/project/podup",
		"/blog/project/podup",
		"/es/blog/project/podup",
	],
	[
		"/blog/project/podup/2.html",
		"/blog/project/podup/2",
		"/blog/project/podup/2",
		"/es/blog/project/podup/2",
	],
	[
		"/es/blog/project/podup/2.html",
		"/blog/project/podup/2",
		"/blog/project/podup/2",
		"/es/blog/project/podup/2",
	],
	["/blog/page/3.html", "/blog/page/3", "/blog/page/3", "/es/blog/pagina/3"],
	["/es/blog/pagina/3.html", "/blog/page/3", "/blog/page/3", "/es/blog/pagina/3"],
	["/blog/topic/podup.html", "/blog/topic/podup", "/blog/topic/podup", "/es/blog/tema/podup"],
	["/es/blog/tema/podup.html", "/blog/topic/podup", "/blog/topic/podup", "/es/blog/tema/podup"],
	[
		"/blog/topic/podup/2.html",
		"/blog/topic/podup/2",
		"/blog/topic/podup/2",
		"/es/blog/tema/podup/2",
	],
	[
		"/es/blog/tema/podup/2.html",
		"/blog/topic/podup/2",
		"/blog/topic/podup/2",
		"/es/blog/tema/podup/2",
	],
	["/changes/podup.html", "/changes/podup", "/changes/podup", "/es/cambios/podup"],
	["/es/cambios/podup.html", "/changes/podup", "/changes/podup", "/es/cambios/podup"],
	["/404.html", "/404", "/404", "/es/404"],
	["/es/404.html", "/404", "/404", "/es/404"],
	["/privacy.html", "/privacy", "/privacy", "/es/privacidad"],
	["/es/privacidad.html", "/privacy", "/privacy", "/es/privacidad"],
];

describe("stripLocale and localizePath on every page shape", () => {
	for (const [pathname, canonical, english, spanish] of pages) {
		test(pathname, () => {
			expect(stripLocale(pathname)).toBe(canonical);
			expect(localizePath(stripLocale(pathname), "en")).toBe(english);
			expect(localizePath(stripLocale(pathname), "es")).toBe(spanish);
		});
	}
});

describe("already clean paths", () => {
	test("keep working", () => {
		expect(stripLocale("/es/proyectos/podup")).toBe("/projects/podup");
		expect(stripLocale("/es/")).toBe("/");
		expect(localizePath("/", "es")).toBe("/es");
		expect(localizePath("projects", "es")).toBe("/es/proyectos");
	});
});

describe("guide slugs", () => {
	test("each guide has its address in both languages, and back", () => {
		for (const [english, byLocale] of Object.entries(guideSlugs)) {
			const spanish = `/es/blog/${byLocale.es}`;
			expect(localizePath(`/blog/${english}`, "es")).toBe(spanish);
			expect(localizePath(stripLocale(spanish), "en")).toBe(`/blog/${english}`);
		}
	});

	test("a post outside the table keeps its slug", () => {
		expect(localizePath("/blog/podup-7-2-0", "es")).toBe("/es/blog/podup-7-2-0");
		expect(stripLocale("/es/blog/podup-7-2-0")).toBe("/blog/podup-7-2-0");
	});
});
