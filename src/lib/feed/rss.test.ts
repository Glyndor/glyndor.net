import { describe, expect, test } from "bun:test";
import { buildRss } from "./rss";
import { escapeXml } from "./xml";

const date = new Date("2026-07-20T00:00:00Z");

describe("escapeXml", () => {
	test("escapes ampersand, less-than, greater-than and both quote marks", () => {
		expect(escapeXml(`a & b < c > d " e ' f`)).toBe(
			"a &amp; b &lt; c &gt; d &quot; e &apos; f",
		);
	});

	test("escapes an ampersand before it can double-escape another entity", () => {
		expect(escapeXml("&lt;")).toBe("&amp;lt;");
	});

	test("leaves plain text unchanged", () => {
		expect(escapeXml("podup 3.0.0 — Glyndor")).toBe("podup 3.0.0 — Glyndor");
	});

	test("removes the control characters that XML 1.0 forbids", () => {
		const forbidden = "\u0000\u0001\u0008\u000b\u000c\u000e\u001f\ufffe\uffff";
		expect(escapeXml(`a${forbidden}b`)).toBe("ab");
	});

	test("keeps tab, line feed and carriage return", () => {
		expect(escapeXml("a\tb\nc\rd")).toBe("a\tb\nc\rd");
	});

	test("removes lone surrogates and keeps a valid surrogate pair", () => {
		expect(escapeXml("x\ud800y\udc00z\ud83d\ude00")).toBe("xyz\ud83d\ude00");
	});
});

describe("buildRss", () => {
	test("writes the channel and one item per entry, in the order given", () => {
		const xml = buildRss({
			title: "Glyndor — Blog",
			link: "https://glyndor.net/blog",
			description: "Releases and news.",
			language: "en",
			items: [
				{ title: "newer", link: "https://glyndor.net/blog/newer", description: "n", date },
				{
					title: "older",
					link: "https://glyndor.net/blog/older",
					description: "o",
					date: new Date("2026-01-02T00:00:00Z"),
				},
			],
		});
		expect(
			xml.startsWith('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0">\n'),
		).toBe(true);
		expect(xml).toContain("<language>en</language>");
		expect(xml.indexOf("<title>newer</title>")).toBeLessThan(
			xml.indexOf("<title>older</title>"),
		);
		expect(xml.match(/<item>/g)).toHaveLength(2);
		expect(xml.endsWith("</channel>\n</rss>\n")).toBe(true);
	});

	test("writes pubDate in RFC 822 form and the guid equal to the link", () => {
		const xml = buildRss({
			title: "t",
			link: "https://glyndor.net/blog",
			description: "d",
			language: "en",
			items: [{ title: "x", link: "https://glyndor.net/blog/x", description: "d", date }],
		});
		expect(xml).toContain("<pubDate>Mon, 20 Jul 2026 00:00:00 GMT</pubDate>");
		expect(xml).toContain("<guid>https://glyndor.net/blog/x</guid>");
	});

	test("escapes &, <, and quotes in the channel and in every item", () => {
		const xml = buildRss({
			title: 'Tom & "Jerry" <beta>',
			link: "https://glyndor.net/blog",
			description: "it's <ok>",
			language: "es",
			items: [
				{
					title: "a & b",
					link: "https://glyndor.net/blog/a?x=1&y=2",
					description: `say "<hi>"`,
					date,
				},
			],
		});
		expect(xml).toContain("<title>Tom &amp; &quot;Jerry&quot; &lt;beta&gt;</title>");
		expect(xml).toContain("<description>it&apos;s &lt;ok&gt;</description>");
		expect(xml).toContain("<title>a &amp; b</title>");
		expect(xml).toContain("<link>https://glyndor.net/blog/a?x=1&amp;y=2</link>");
		expect(xml).toContain("<description>say &quot;&lt;hi&gt;&quot;</description>");
	});

	test("refuses an item whose date is not a date", () => {
		expect(() =>
			buildRss({
				title: "t",
				link: "https://glyndor.net/blog",
				description: "d",
				language: "en",
				items: [
					{
						title: "x",
						link: "https://glyndor.net/blog/x",
						description: "d",
						date: new Date("nope"),
					},
				],
			}),
		).toThrow("feed item has no valid date");
	});

	test("an empty channel is still a complete RSS document", () => {
		const xml = buildRss({
			title: "t",
			link: "https://glyndor.net/blog",
			description: "d",
			language: "en",
			items: [],
		});
		expect(xml).not.toContain("<item>");
		expect(xml).toContain("</channel>");
	});
});
