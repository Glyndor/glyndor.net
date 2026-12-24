import { describe, expect, test } from "bun:test";
import { canonicalUrl, normalizePath } from ".";

const notSetMessage = "site is not set: astro.config needs a site to build canonical URLs";

// Returns the error thrown by `run`, so a test can check its type and message.
function thrownError(run: () => unknown): unknown {
	try {
		run();
	} catch (error) {
		return error;
	}
	throw new Error("expected the call to throw");
}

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
		["", "/"],
		["/index/index.html", "/"],
		["/blog//post.html", "/blog/post"],
		["index.html", "/"],
		["blog/post.html", "/blog/post"],
		["//es.html", "/es"],
		["/blog.html?page=2", "/blog"],
		["/blog.html#x", "/blog"],
		["/a/../b", "/b"],
		["/a/./b", "/a/b"],
		["/a/b/..", "/a"],
		["/..", "/"],
		["/../..//x", "/x"],
		["/a/..", "/"],
		["/a/.../b", "/a/.../b"],
		["/a/..b/c", "/a/..b/c"],
		["/a/%2e%2e/b", "/b"],
		["/a/%2E/b", "/a/b"],
		["/a/...html", "/"],
		["/a/..html", "/a"],
		["/a/b/./index.html", "/a/b"],
		["/a/%2e%2e.html", "/"],
		["/a/..%2ehtml", "/a/..%2ehtml"],
	];

	for (const [input, expected] of cases) {
		test(`${input} becomes ${expected}`, () => {
			expect(normalizePath(input)).toBe(expected);
		});
	}

	test("normalizing twice gives the same result as once, for every case", () => {
		for (const [input] of cases) {
			const once = normalizePath(input);
			expect(normalizePath(once)).toBe(once);
		}
	});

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

	test("a path that starts with two slashes is never read as a host", () => {
		expect(canonicalUrl("//es.html", "https://glyndor.net")).toBe("https://glyndor.net/es");
	});

	test("a query is dropped from the canonical URL", () => {
		expect(canonicalUrl("/blog.html?page=2", "https://glyndor.net")).toBe(
			"https://glyndor.net/blog",
		);
	});

	test("a fragment is dropped from the canonical URL", () => {
		expect(canonicalUrl("/blog.html#x", "https://glyndor.net")).toBe(
			"https://glyndor.net/blog",
		);
	});

	test("without a site it throws instead of building a relative URL", () => {
		expect(() => canonicalUrl("/es/proyectos.html", undefined)).toThrow(
			"site is not set: astro.config needs a site to build canonical URLs",
		);
	});

	test("an empty site string throws the same error as a missing site", () => {
		const error = thrownError(() => canonicalUrl("/about.html", ""));
		expect(error).toBeInstanceOf(Error);
		expect((error as Error).name).toBe("Error");
		expect((error as Error).message).toBe(notSetMessage);
	});

	test("a site made only of spaces throws the same error as a missing site", () => {
		const error = thrownError(() => canonicalUrl("/about.html", "   "));
		expect(error).toBeInstanceOf(Error);
		expect((error as Error).name).toBe("Error");
		expect((error as Error).message).toBe(notSetMessage);
	});

	for (const site of ["glyndor.net", "//glyndor.net", "http//x"]) {
		test(`the site ${JSON.stringify(site)} is not a URL and throws a clear error`, () => {
			const error = thrownError(() => canonicalUrl("/a.html", site));
			expect(error).toBeInstanceOf(Error);
			expect((error as Error).name).toBe("Error");
			expect((error as Error).message).toBe(`site is not a URL: ${site}`);
		});
	}

	test("a URL object and a valid string are still accepted as the site", () => {
		expect(canonicalUrl("/a.html", new URL("https://glyndor.net"))).toBe(
			"https://glyndor.net/a",
		);
		expect(canonicalUrl("/a.html", "https://glyndor.net")).toBe("https://glyndor.net/a");
	});
});

describe("a path that is too long is refused", () => {
	const longest = `/${"a".repeat(2047)}`;
	const tooLong = `/${"a".repeat(2048)}`;

	test("a path of 2,048 characters is accepted", () => {
		expect(longest.length).toBe(2048);
		expect(normalizePath(longest)).toBe(longest);
	});

	test("a path of 2,049 characters throws an error that gives its length", () => {
		const error = thrownError(() => normalizePath(tooLong));
		expect(error).toBeInstanceOf(Error);
		expect((error as Error).name).toBe("Error");
		expect((error as Error).message).toBe("path is too long: 2049 characters");
	});

	test("canonicalUrl lets the same error through", () => {
		const error = thrownError(() => canonicalUrl(tooLong, "https://glyndor.net"));
		expect((error as Error).message).toBe("path is too long: 2049 characters");
	});
});

describe("canonicalUrl never lets the path choose the host", () => {
	const site = "https://glyndor.net";

	test("a backslash followed by text stays on the site", () => {
		expect(canonicalUrl("\\evil.com", site)).toBe("https://glyndor.net/evil.com");
	});

	test("a leading tab is removed before the path is read", () => {
		expect(canonicalUrl("\t/evil.com", site)).toBe("https://glyndor.net/evil.com");
	});

	test("a line feed inside the path is removed before the path is read", () => {
		expect(canonicalUrl("/\n/evil.com", site)).toBe("https://glyndor.net/evil.com");
	});

	test("a carriage return inside the path is removed before the path is read", () => {
		expect(canonicalUrl("/\r/evil.com", site)).toBe("https://glyndor.net/evil.com");
	});

	test("dot segments that climb above the root are resolved on the site", () => {
		expect(canonicalUrl("/..", site)).toBe("https://glyndor.net/");
	});

	test("a path that climbs out of a directory is resolved on the site", () => {
		expect(canonicalUrl("/a/../../x", site)).toBe("https://glyndor.net/x");
	});

	test("a leading absolute URL becomes a path on the site", () => {
		expect(canonicalUrl("https://evil.com/x", site)).toBe(
			"https://glyndor.net/https:/evil.com/x",
		);
	});

	const hostile = [
		"/evil.com",
		"\\evil.com",
		"\\\\evil.com",
		"//evil.com",
		"/\\evil.com",
		"/\\/evil.com",
		"\\/evil.com",
		"/\\\\evil.com",
		"\t/evil.com",
		"\n/evil.com",
		"\r/evil.com",
		"/\t/evil.com",
		"/\n/evil.com",
		"/\r/evil.com",
		"\t\\evil.com",
		" /evil.com",
		"/ /evil.com",
		"\x01//evil.com",
		"/\x00/evil.com",
		"/@evil.com",
		"/user@evil.com",
		"/:evil.com",
		"//:evil.com",
		"/evil.com:443",
		"/evil.com?x",
		"/evil.com#x",
		"/?//evil.com",
		"/#//evil.com",
		"/%2fevil.com",
		"/%2f%2fevil.com",
		"/%5cevil.com",
		"/%5c%5cevil.com",
		"%2f%2fevil.com",
		"/../evil.com",
		"/./../evil.com",
		"https://evil.com/x",
		"https:evil.com",
		"http://evil.com/x",
		"//evil.com/x.html",
		"/\\evil.com\\x",
	];

	for (const input of hostile) {
		test(`${JSON.stringify(input)} stays on the site`, () => {
			const result = canonicalUrl(input, site);
			expect(new URL(result).origin).toBe("https://glyndor.net");
			expect(normalizePath(normalizePath(input))).toBe(normalizePath(input));
		});
	}

	test("the result is a URL without query or fragment", () => {
		for (const input of hostile) {
			const url = new URL(canonicalUrl(input, site));
			expect(url.search).toBe("");
			expect(url.hash).toBe("");
		}
	});
});

function hasCharacterThePathEncodes(text: string): boolean {
	return [...text].some((character) => character.charCodeAt(0) <= 0x20 || character === "\x7f");
}

describe("canonicalUrl and normalizePath agree on the path", () => {
	const paths = [
		"/",
		"/index.html",
		"/index",
		"/es",
		"/es/",
		"/es.html",
		"/es/index.html",
		"/projects.html",
		"/projects/index.html",
		"/projects/podup.html",
		"/es/proyectos/helmly-agent.html",
		"/support.html",
		"/es/apoyar.html",
		"/blog.html",
		"/blog/2.html",
		"/blog/podup-1-0-0.html",
		"/es/blog/project/podup.html",
		"/blog/project/podup/3.html",
		"/404.html",
		"/es/404.html",
		"/projects/",
		"/projects",
		"",
		"/index/index.html",
		"/blog//post.html",
		"index.html",
		"blog/post.html",
		"//es.html",
		"/blog.html?page=2",
		"/blog.html#x",
		"/blog/indexing.html",
		"/es/proyectos.html",
		"/a/../b",
		"/a/./b",
		"/a/b/..",
		"/..",
		"/../..//x",
		"/a/..",
		"/a/.../b",
		"/a/..b/c",
		"/a/%2e%2e/b",
		"/a/%2E/b",
		"/a/...html",
		"/a/..html",
		"/a/b/./index.html",
		"/a/%2e%2e.html",
		"/a/..%2ehtml",
		"/a/../../x",
		"/a/./../b.html",
		"/a/b/./../../c/index.html",
		"/a/../index.html",
		"/x.html/..",
		"/%2e/x",
		"/a%2fb/../c",
		"/a/./",
		"/a/b/../",
		"/./",
		"/a//./b",
		"/a\\..\\b",
		"\\a\\b\\..\\c.html",
		"/evil.com",
		"\\evil.com",
		"\t/evil.com",
		"/\n/evil.com",
		"/ /evil.com",
		"/\x00/evil.com",
		"/\r/evil.com",
		"https://evil.com/x",
		"\\\\evil.com",
		"//evil.com",
		"/\\evil.com",
		"/\\/evil.com",
		"\\/evil.com",
		"/\\\\evil.com",
		"\n/evil.com",
		"\r/evil.com",
		"/\t/evil.com",
		"\t\\evil.com",
		" /evil.com",
		"\x01//evil.com",
		"/@evil.com",
		"/user@evil.com",
		"/:evil.com",
		"//:evil.com",
		"/evil.com:443",
		"/evil.com?x",
		"/evil.com#x",
		"/?//evil.com",
		"/#//evil.com",
		"/%2fevil.com",
		"/%2f%2fevil.com",
		"/%5cevil.com",
		"/%5c%5cevil.com",
		"%2f%2fevil.com",
		"/../evil.com",
		"/./../evil.com",
		"https:evil.com",
		"http://evil.com/x",
		"//evil.com/x.html",
		"/\\evil.com\\x",
	];

	test("the pathname the URL parser builds equals normalizePath for every path", () => {
		const base = "https://glyndor.net";
		for (const input of paths) {
			const path = normalizePath(input);
			// The parser percent-encodes spaces and control characters in a path and
			// normalizePath does not; for such a path the expected value is the
			// parser's own spelling of it.
			const expected = hasCharacterThePathEncodes(path) ? new URL(path, base).pathname : path;
			expect(new URL(canonicalUrl(input, base)).pathname).toBe(expected);
		}
	});
});
