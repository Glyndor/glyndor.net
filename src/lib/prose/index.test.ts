import { describe, expect, test } from "bun:test";
import { decodeEntities, fenceTitles, toSegments } from ".";

const labels = { note: "Note", warning: "Warning", table: "Table" };
const html = (rendered: string, extra: Partial<Parameters<typeof toSegments>[1]> = {}) =>
	toSegments(rendered, { labels, ...extra })
		.map((s) => (s.type === "html" ? s.html : "[code]"))
		.join("");

describe("headings", () => {
	test("become links to themselves", () => {
		expect(html('<h2 id="a">A <code>x</code></h2>')).toBe(
			'<h2 id="a"><a class="heading-link" href="#a">A <code>x</code></a></h2>',
		);
	});

	test("move down and take a prefix when gathered under a version", () => {
		expect(html('<h2 id="added">Added</h2>', { demote: 1, idPrefix: "v3-5-0-" })).toBe(
			'<h3 id="v3-5-0-added"><a class="heading-link" href="#v3-5-0-added">Added</a></h3>',
		);
	});

	test("keep a link they already hold", () => {
		const out = html('<h2 id="a"><a href="/x">A</a></h2>');
		expect(out).toBe('<h2 id="a"><a href="/x">A</a></h2>');
	});
});

describe("notes and warnings", () => {
	test("are boxes with a title", () => {
		expect(html("<blockquote>\n<p>[!WARNING]\ncareful</p>\n</blockquote>")).toBe(
			'<div class="callout callout-warning" role="note"><p class="callout-title">Warning</p><p>careful</p></div>',
		);
	});

	test("a marker alone on its paragraph leaves no empty paragraph", () => {
		const out = html("<blockquote>\n<p>[!NOTE]</p>\n<p>more</p>\n</blockquote>");
		expect(out).not.toContain("<p></p>");
		expect(out).toContain('<p class="callout-title">Note</p><p>more</p>');
	});

	test("an ordinary quote stays a quote", () => {
		expect(html("<blockquote>\n<p>said</p>\n</blockquote>")).toContain("<blockquote>");
	});
});

describe("code blocks", () => {
	const rendered =
		'<p>a</p>\n<pre><code class="language-sh">echo &quot;hi&quot; &amp;&amp; ls\n</code></pre>\n<p>b</p>';

	test("are split out with the text a reader would copy", () => {
		const segments = toSegments(rendered, { labels });
		expect(segments.map((s) => s.type)).toEqual(["html", "code", "html"]);
		expect(segments[1]).toMatchObject({ text: 'echo "hi" && ls', title: null });
	});

	test("take their file name from the fence", () => {
		const source = '```sh title="run.sh"\necho\n```\n';
		expect(toSegments(rendered, { labels, source })[1]).toMatchObject({ title: "run.sh" });
	});

	test("take no name when fences and blocks do not match", () => {
		const source = "```sh title=a\n```\n```sh title=b\n```\n";
		expect(toSegments(rendered, { labels, source })[1]).toMatchObject({ title: null });
	});

	test("a fence inside a longer fence does not count", () => {
		expect(fenceTitles("````md\n```sh title=x\n```\n````\n```y title=z\n```\n")).toEqual([
			null,
			"z",
		]);
	});
});

describe("tables", () => {
	test("sit in a region that scrolls, takes focus and is named after the heading before it", () => {
		expect(html('<h2 id="ports">Ports</h2>\n<table>\n</table>')).toBe(
			'<h2 id="ports"><a class="heading-link" href="#ports">Ports</a></h2>\n<div class="table-scroll" role="region" aria-label="Table: Ports" tabindex="0"><table>\n</table></div>',
		);
	});

	test("are named in Spanish with the Spanish name", () => {
		const out = toSegments('<h2 id="puertos">Puertos</h2>\n<table>\n</table>', {
			labels: { note: "Nota", warning: "Advertencia", table: "Tabla" },
		})
			.map((s) => (s.type === "html" ? s.html : "[code]"))
			.join("");
		expect(out).toContain('aria-label="Tabla: Puertos"');
	});

	test("take the nearest heading before them, escaped once", () => {
		const out = html(
			'<h2 id="a">Ignored</h2>\n<h3 id="b">Use &quot;quotes&quot; &amp; <code>x</code></h3>\n<table>\n</table>',
		);
		expect(out).toContain('aria-label="Table: Use &quot;quotes&quot; &amp; x"');
		expect(out).not.toContain("&amp;amp;");
	});

	test("are named by the bare name when no heading comes before them", () => {
		expect(html("<p>a</p>\n<table>\n</table>")).toContain(
			'<div class="table-scroll" role="region" aria-label="Table" tabindex="0">',
		);
	});
});

describe("decodeEntities", () => {
	test("decodes named and numbered entities once", () => {
		expect(decodeEntities("&amp;lt; &#x27;&#39;")).toBe("&lt; ''");
	});
});
