import { describe, expect, test } from "bun:test";
import { listingHead } from "../page-title";
import { getDictionary, locales } from ".";

describe("project listing subtitle", () => {
	for (const locale of locales) {
		test(`${locale}: names the project, differs from the unfiltered subtitle and reaches the description`, () => {
			const t = getDictionary(locale);
			expect(t.blog.projectSubtitle).toContain("{project}");
			const subtitle = t.blog.projectSubtitle.replace("{project}", "podup");
			expect(subtitle).toContain("podup");
			expect(subtitle).not.toBe(t.blog.subtitle);
			const head = listingHead({
				title: t.blog.title,
				siteName: t.site.name,
				subtitle,
				pageWord: t.blog.page,
				ofWord: t.blog.pageOfSeparator,
				current: 2,
				last: 3,
				project: "podup",
			});
			expect(head.description).toBe(
				`${subtitle} ${t.blog.page} 2 ${t.blog.pageOfSeparator} 3.`,
			);
		});
	}
});

describe("project listing description for search", () => {
	for (const locale of locales) {
		test(`${locale}: the filtered subtitle has 70 to 155 characters`, () => {
			const t = getDictionary(locale);
			const length = t.blog.projectSubtitle.replace("{project}", "podup").length;
			expect(length).toBeGreaterThanOrEqual(70);
			expect(length).toBeLessThanOrEqual(155);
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
