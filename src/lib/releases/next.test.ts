import { describe, expect, test } from "bun:test";
import { nextLinks } from "./next";

const labels = { allChanges: "All {program} changes", blog: "Blog" };
const post = (slug: string, kind: "guide" | "release", project?: string) => ({
	slug,
	data: { kind, project, title: slug.toUpperCase() },
});

describe("nextLinks", () => {
	const posts = [
		post("g1", "guide", "podup"),
		post("g2", "guide", "podup"),
		post("g3", "guide", "podup"),
		post("e1", "guide", "epistle"),
		post("r1", "release", "podup"),
	];

	test("offers up to two other guides of the program, then its changes", () => {
		expect(nextLinks(posts[0], posts, labels)).toEqual([
			{ label: "G2", path: "/blog/g2" },
			{ label: "G3", path: "/blog/g3" },
			{ label: "All podup changes", path: "/changes/podup" },
		]);
	});

	test("never offers the post itself or a release", () => {
		const links = nextLinks(posts[4], posts, labels);
		expect(links.map((link) => link.path)).not.toContain("/blog/r1");
		expect(links).toHaveLength(3);
	});

	test("a guide alone in its program offers the guides of the others", () => {
		expect(nextLinks(posts[3], posts, labels)).toEqual([
			{ label: "G1", path: "/blog/g1" },
			{ label: "G2", path: "/blog/g2" },
			{ label: "All epistle changes", path: "/changes/epistle" },
		]);
	});

	test("falls back to the blog", () => {
		const alone = post("g", "guide");
		expect(nextLinks(alone, [alone], labels)).toEqual([{ label: "Blog", path: "/blog" }]);
	});
});
