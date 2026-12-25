import { describe, expect, test } from "bun:test";
import { buildSecurityTxt, formatExpires, SECURITY_TXT_LIFETIME_DAYS } from ".";

const DAY_MS = 24 * 60 * 60 * 1000;
const build = new Date("2026-12-24T10:30:45.123Z");

function fields(text: string): Map<string, string[]> {
	const found = new Map<string, string[]>();
	for (const line of text.split("\n")) {
		if (line === "") continue;
		const separator = line.indexOf(": ");
		const name = line.slice(0, separator);
		found.set(name, [...(found.get(name) ?? []), line.slice(separator + 2)]);
	}
	return found;
}

describe("buildSecurityTxt", () => {
	const text = buildSecurityTxt(build);
	const found = fields(text);

	test("carries the contact, policy, languages and canonical location", () => {
		expect(found.get("Contact")).toEqual([
			"https://github.com/Glyndor/glyndor.net/security/advisories/new",
		]);
		expect(found.get("Policy")).toEqual([
			"https://github.com/Glyndor/.github/blob/main/SECURITY.md",
		]);
		expect(found.get("Preferred-Languages")).toEqual(["en, es"]);
		expect(found.get("Canonical")).toEqual(["https://glyndor.net/.well-known/security.txt"]);
	});

	test("has exactly one Expires field", () => {
		expect(found.get("Expires")).toHaveLength(1);
	});

	test("ends with a newline and has no blank field lines", () => {
		expect(text.endsWith("\n")).toBe(true);
		expect(
			text
				.split("\n")
				.slice(0, -1)
				.every((line) => line.includes(": ")),
		).toBe(true);
	});

	test("sets Expires in the future and under a year from the build", () => {
		const expires = Date.parse(found.get("Expires")?.[0] ?? "");
		expect(Number.isNaN(expires)).toBe(false);
		expect(expires).toBeGreaterThan(build.getTime());
		expect(expires).toBeLessThan(build.getTime() + 365 * DAY_MS);
	});
});

describe("formatExpires", () => {
	test("adds the lifetime in whole seconds, in UTC, with a Z suffix", () => {
		expect(formatExpires(build)).toBe(
			new Date(build.getTime() + SECURITY_TXT_LIFETIME_DAYS * DAY_MS)
				.toISOString()
				.replace(".123Z", "Z"),
		);
		expect(formatExpires(new Date("2026-01-01T00:00:00.000Z"))).toBe("2026-12-31T00:00:00Z");
	});

	test("keeps the lifetime under a year", () => {
		expect(SECURITY_TXT_LIFETIME_DAYS).toBeLessThan(365);
	});
});
