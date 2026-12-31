import { type InstallMethod, installMethods, type Localized } from "@/data/install";
import { getDictionary, type Locale, localizePath } from "@/lib/i18n";
import { type ProgramSlug, programEntry } from "@/lib/programs";
import { canonicalUrl } from "@/lib/url";
import { getVersion } from "@/lib/versions";

// schema.org objects for the project and post pages. Every value is one the
// page shows: the dictionary texts, install.ts, versions.json and the URLs.

type Site = URL | string | undefined;

const schema = "https://schema.org";
// The footer of every page says "Released under the MIT license".
const license = "https://spdx.org/licenses/MIT.html";

const osNames: Record<Exclude<InstallMethod["os"], "go">, string> = {
	linux: "Linux",
	macos: "macOS",
	windows: "Windows",
};

function pick(value: Localized, locale: Locale): string {
	return typeof value === "string" ? value : value[locale];
}

// The operating systems named by a program's install methods, or null when it
// has none (the page then shows no install command either).
export function operatingSystemOf(
	methods: readonly InstallMethod[],
	locale: Locale,
): string | null {
	const names = new Set<string>();
	for (const method of methods) {
		names.add(method.os === "go" ? pick(method.platform, locale) : osNames[method.os]);
	}
	return names.size > 0 ? [...names].join(", ") : null;
}

// A project page: the program as a SoftwareApplication, free of charge.
export function softwareApplicationLd(locale: Locale, slug: ProgramSlug, site: Site) {
	const t = getDictionary(locale);
	const entry = programEntry(t, slug);
	const repoPath = entry.repo.replace("https://github.com/", "");
	const version = getVersion(repoPath);
	const operatingSystem = operatingSystemOf(installMethods[slug] ?? [], locale);
	return {
		"@context": schema,
		"@type": "SoftwareApplication",
		name: entry.name,
		description: entry.metaDescription,
		url: canonicalUrl(localizePath(`/projects/${slug}`, locale), site),
		applicationCategory: "DeveloperApplication",
		...(operatingSystem ? { operatingSystem } : {}),
		license,
		codeRepository: entry.repo,
		...(version ? { softwareVersion: version } : {}),
		offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
	};
}

export interface Crumb {
	name: string;
	url: string;
}

// The trail "Glyndor > section > page", each step with its own URL.
export function breadcrumbLd(trail: readonly Crumb[]) {
	return {
		"@context": schema,
		"@type": "BreadcrumbList",
		itemListElement: trail.map((crumb, index) => ({
			"@type": "ListItem",
			position: index + 1,
			name: crumb.name,
			item: crumb.url,
		})),
	};
}

function homeCrumb(locale: Locale, site: Site): Crumb {
	return {
		name: getDictionary(locale).site.name,
		url: canonicalUrl(localizePath("/", locale), site),
	};
}

export function projectBreadcrumbLd(locale: Locale, slug: ProgramSlug, site: Site) {
	const t = getDictionary(locale);
	return breadcrumbLd([
		homeCrumb(locale, site),
		{ name: t.nav.projects, url: canonicalUrl(localizePath("/projects", locale), site) },
		{
			name: programEntry(t, slug).name,
			url: canonicalUrl(localizePath(`/projects/${slug}`, locale), site),
		},
	]);
}

export function postBreadcrumbLd(locale: Locale, title: string, postUrl: string, site: Site) {
	const t = getDictionary(locale);
	return breadcrumbLd([
		homeCrumb(locale, site),
		{ name: t.nav.blog, url: canonicalUrl(localizePath("/blog", locale), site) },
		{ name: title, url: postUrl },
	]);
}

// One page of the blog list, with the articles it shows.
export function collectionPageLd(
	locale: Locale,
	name: string,
	url: string,
	articles: readonly Crumb[],
) {
	return {
		"@context": schema,
		"@type": "CollectionPage",
		name,
		url,
		inLanguage: locale,
		mainEntity: {
			"@type": "ItemList",
			itemListElement: articles.map((article, index) => ({
				"@type": "ListItem",
				position: index + 1,
				name: article.name,
				url: article.url,
			})),
		},
	};
}

// "Glyndor > Blog", then the topic and the page number where the page has them.
export function listBreadcrumbLd(locale: Locale, steps: readonly Crumb[], site: Site) {
	const t = getDictionary(locale);
	return breadcrumbLd([
		homeCrumb(locale, site),
		{ name: t.nav.blog, url: canonicalUrl(localizePath("/blog", locale), site) },
		...steps,
	]);
}
