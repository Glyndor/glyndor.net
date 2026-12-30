import { describe, expect, test } from "bun:test";
import { changePrograms } from "../releases";
import { getDictionary, locales } from ".";

describe("page of changes description for search", () => {
	for (const locale of locales) {
		test(`${locale}: names the program and has 70 to 155 characters for each one`, () => {
			const t = getDictionary(locale);
			expect(t.changes.lead).toContain("{program}");
			for (const program of changePrograms) {
				const lead = t.changes.lead.replaceAll("{program}", program);
				expect(lead).toContain(program);
				expect(lead.length).toBeGreaterThanOrEqual(70);
				expect(lead.length).toBeLessThanOrEqual(155);
			}
		});
	}
});

describe("project descriptions for search", () => {
	for (const locale of locales) {
		test(`${locale}: every project entry has 70 to 155 characters`, () => {
			const t = getDictionary(locale);
			const lengths = Object.entries(t.projects).map(
				([key, project]) => [key, project.metaDescription.length] as const,
			);
			expect(lengths.filter(([, length]) => length < 70 || length > 155)).toEqual([]);
		});
	}
});
