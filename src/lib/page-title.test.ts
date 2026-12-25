import { describe, expect, test } from "bun:test";
import { listingHead } from "./page-title";

const base = {
	title: "Blog",
	siteName: "Glyndor",
	subtitle: "Releases and news from across Glyndor",
	pageWord: "Page",
	ofWord: "of",
};

describe("listingHead", () => {
	test("page 1 without a project keeps the plain heading and the subtitle", () => {
		expect(listingHead({ ...base, current: 1, last: 4 })).toEqual({
			title: "Blog — Glyndor",
			description: "Releases and news from across Glyndor",
		});
	});

	test("page 1 with a project puts the project before the heading", () => {
		expect(listingHead({ ...base, current: 1, last: 4, project: "helmly" })).toEqual({
			title: "helmly — Blog — Glyndor",
			description: "Releases and news from across Glyndor",
		});
	});

	test("page 2 of 4 in English names its position", () => {
		expect(listingHead({ ...base, current: 2, last: 4 })).toEqual({
			title: "Blog — Page 2 of 4 — Glyndor",
			description: "Releases and news from across Glyndor. Page 2 of 4.",
		});
	});

	test("page 2 of 4 in Spanish uses the Spanish words", () => {
		expect(
			listingHead({
				title: "Blog",
				siteName: "Glyndor",
				subtitle: "Lanzamientos y noticias de todo Glyndor",
				pageWord: "Página",
				ofWord: "de",
				current: 2,
				last: 4,
			}),
		).toEqual({
			title: "Blog — Página 2 de 4 — Glyndor",
			description: "Lanzamientos y noticias de todo Glyndor. Página 2 de 4.",
		});
	});

	test("page 2 with a project names the project, then the heading, then the position", () => {
		expect(listingHead({ ...base, current: 2, last: 4, project: "helmly" })).toEqual({
			title: "helmly — Blog — Page 2 of 4 — Glyndor",
			description: "Releases and news from across Glyndor. Page 2 of 4.",
		});
	});

	test("a subtitle that already ends in a full stop gets no second one", () => {
		expect(
			listingHead({
				...base,
				subtitle: "Releases and news from across Glyndor.",
				current: 3,
				last: 4,
			}).description,
		).toBe("Releases and news from across Glyndor. Page 3 of 4.");
	});

	test("a subtitle ending in ! or ? is also left alone", () => {
		expect(
			listingHead({ ...base, subtitle: "Read the news!", current: 2, last: 4 }).description,
		).toBe("Read the news! Page 2 of 4.");
		expect(
			listingHead({ ...base, subtitle: "Read the news?", current: 2, last: 4 }).description,
		).toBe("Read the news? Page 2 of 4.");
	});

	test("a subtitle without closing punctuation gets a full stop before the position", () => {
		expect(
			listingHead({ ...base, subtitle: "Releases and news", current: 2, last: 4 })
				.description,
		).toBe("Releases and news. Page 2 of 4.");
	});

	test("the titles of pages 1 to 4 are all different", () => {
		const titles = [1, 2, 3, 4].map(
			(current) => listingHead({ ...base, current, last: 4 }).title,
		);
		expect(new Set(titles).size).toBe(4);
	});
});
