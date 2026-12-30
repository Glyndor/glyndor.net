import { describe, expect, test } from "bun:test";
import { installMethods } from "@/data/install";
import { getDictionary, type Locale } from "@/lib/i18n";
import { programEntry, programSlugs } from "@/lib/programs";
import {
	operatingSystemOf,
	postBreadcrumbLd,
	projectBreadcrumbLd,
	softwareApplicationLd,
} from "@/lib/structured-data";
import { getVersion } from "@/lib/versions";

const site = "https://glyndor.net";
const locales: readonly Locale[] = ["en", "es"];

describe("operatingSystemOf", () => {
	test("names each OS once, in the order of the install methods", () => {
		expect(
			operatingSystemOf(
				[
					{ label: "a", os: "linux", platform: "a", command: "a" },
					{ label: "b", os: "macos", platform: "b", command: "b" },
					{ label: "c", os: "linux", platform: "c", command: "c" },
				],
				"en",
			),
		).toBe("Linux, macOS");
	});

	test("uses the localized platform text for a Go install", () => {
		const go = [
			{
				label: "go",
				os: "go" as const,
				platform: { en: "Any OS with Go", es: "Cualquier SO con Go" },
				command: "go",
			},
		];
		expect(operatingSystemOf(go, "en")).toBe("Any OS with Go");
		expect(operatingSystemOf(go, "es")).toBe("Cualquier SO con Go");
	});

	test("returns null when there are no install methods", () => {
		expect(operatingSystemOf([], "en")).toBeNull();
	});
});

describe("softwareApplicationLd", () => {
	for (const locale of locales) {
		for (const slug of programSlugs) {
			test(`${locale}/${slug} describes the program the page shows`, () => {
				const t = getDictionary(locale);
				const entry = programEntry(t, slug);
				const ld = softwareApplicationLd(locale, slug, site);

				expect(ld["@type"]).toBe("SoftwareApplication");
				expect(ld.name).toBe(entry.name);
				expect(ld.description).toBe(entry.metaDescription);
				expect(ld.url).toMatch(/^https:\/\/glyndor\.net\/(es\/)?/);
				expect(ld.applicationCategory).toBe("DeveloperApplication");
				expect(ld.license).toBe("https://spdx.org/licenses/MIT.html");
				expect(ld.codeRepository).toBe(entry.repo);
				expect(ld.offers).toEqual({ "@type": "Offer", price: "0", priceCurrency: "USD" });

				const repoPath = entry.repo.replace("https://github.com/", "");
				const version = getVersion(repoPath);
				if (version) expect(ld.softwareVersion).toBe(version);
				else expect("softwareVersion" in ld).toBe(false);

				const methods = installMethods[slug] ?? [];
				if (methods.length > 0) expect(typeof ld.operatingSystem).toBe("string");
				else expect("operatingSystem" in ld).toBe(false);
			});
		}
	}

	test("podup lists the operating systems of its install commands", () => {
		expect(softwareApplicationLd("en", "podup", site).operatingSystem).toBe(
			"Linux, macOS, Windows",
		);
	});

	test("authcore names the Go platform, not a made-up operating system", () => {
		expect(softwareApplicationLd("es", "authcore", site).operatingSystem).toBe(
			"Cualquier SO con Go",
		);
	});
});

describe("breadcrumbs", () => {
	test("a project page is Glyndor, Projects, then the program", () => {
		const ld = projectBreadcrumbLd("en", "podup", site);
		expect(ld["@type"]).toBe("BreadcrumbList");
		expect(ld.itemListElement).toEqual([
			{ "@type": "ListItem", position: 1, name: "Glyndor", item: "https://glyndor.net/" },
			{
				"@type": "ListItem",
				position: 2,
				name: "Projects",
				item: "https://glyndor.net/projects",
			},
			{
				"@type": "ListItem",
				position: 3,
				name: "podup",
				item: "https://glyndor.net/projects/podup",
			},
		]);
	});

	test("a Spanish project page uses the Spanish path", () => {
		const last = projectBreadcrumbLd("es", "podup", site).itemListElement.at(-1);
		expect(last?.item).toBe("https://glyndor.net/es/proyectos/podup");
	});

	test("a post is Glyndor, Blog, then the post title", () => {
		const ld = postBreadcrumbLd(
			"en",
			"podup 3.0.0",
			"https://glyndor.net/blog/podup-3-0-0",
			site,
		);
		expect(ld.itemListElement.map((item) => item.name)).toEqual([
			"Glyndor",
			"Blog",
			"podup 3.0.0",
		]);
		expect(ld.itemListElement.map((item) => item.position)).toEqual([1, 2, 3]);
		expect(ld.itemListElement.at(-1)?.item).toBe("https://glyndor.net/blog/podup-3-0-0");
	});
});
