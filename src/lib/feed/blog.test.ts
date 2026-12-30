import { describe, expect, test } from "bun:test";
import { blogFeed, type FeedPost } from "./blog";

const site = new URL("https://glyndor.net");
const posts: FeedPost[] = [
	{
		slug: "podup-3-0-0",
		data: {
			title: "podup 3.0.0",
			description: "Release & notes",
			date: new Date("2026-06-01T00:00:00Z"),
		},
	},
];

describe("blogFeed", () => {
	test("the English feed links posts under /blog without a locale prefix", () => {
		const xml = blogFeed("en", site, posts);
		expect(xml).toContain("<language>en</language>");
		expect(xml).toContain("<link>https://glyndor.net/blog</link>");
		expect(xml).toContain("<link>https://glyndor.net/blog/podup-3-0-0</link>");
		expect(xml).toContain("<description>Release &amp; notes</description>");
	});

	test("the Spanish feed links posts under /es/blog and names the language es", () => {
		const xml = blogFeed("es", site, posts);
		expect(xml).toContain("<language>es</language>");
		expect(xml).toContain("<link>https://glyndor.net/es/blog/podup-3-0-0</link>");
		expect(xml).toContain("<title>Glyndor — Blog</title>");
	});

	test("an empty blog still gives a valid channel with no items", () => {
		const xml = blogFeed("en", site, []);
		expect(xml).not.toContain("<item>");
	});

	test("a post whose title holds markup is escaped, not written as elements", () => {
		const xml = blogFeed("en", site, [
			{
				slug: "x",
				data: {
					title: "<b>bold</b>",
					description: "d",
					date: new Date("2026-06-01T00:00:00Z"),
				},
			},
		]);
		expect(xml).toContain("<title>&lt;b&gt;bold&lt;/b&gt;</title>");
	});
});
