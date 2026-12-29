import { describe, expect, test } from "bun:test";
import { jsonLd } from "./json-ld";

describe("jsonLd", () => {
	test("a value holding a closing script tag gives a string with no < at all", () => {
		const out = jsonLd({ name: "</script><script>alert(1)</script>" });
		expect(out).not.toContain("<");
		expect(out).toContain("\\u003c/script>");
	});

	test("it parses back to the same value, with <, >, &, quotes and non-ASCII text", () => {
		const value = {
			name: `Tom & Jerry <"quoted"> > café ñ`,
			nested: ["a<b", "c>d", "e&f", 'g"h'],
		};
		expect(JSON.parse(jsonLd(value))).toEqual(value);
	});

	test("a value without < gives exactly JSON.stringify of it", () => {
		const value = {
			"@context": "https://schema.org",
			name: "Glyndor",
			sameAs: ["https://github.com/Glyndor"],
		};
		expect(jsonLd(value)).toBe(JSON.stringify(value));
	});
});
