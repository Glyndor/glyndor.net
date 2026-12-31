import { normalizePath } from "../url";
import { en } from "./en";
import { es } from "./es";

export const locales = ["en", "es"] as const;
export type Locale = (typeof locales)[number];

export const defaultLocale: Locale = "en";

// Day the privacy page was last updated, as the machine-readable datetime of
// both pages. Each dictionary writes the same day as visible text.
export const privacyUpdated = "2026-12-25";

// Names shown in the language switcher. Spanish content targets Colombia but
// is labelled simply "Español".
export const localeNames: Record<Locale, string> = {
	en: "English",
	es: "Español",
};

export type Dictionary = typeof en;

const dictionaries: Record<Locale, Dictionary> = { en, es };

export function getDictionary(locale: Locale): Dictionary {
	return dictionaries[locale];
}

export function isLocale(value: string): value is Locale {
	return (locales as readonly string[]).includes(value);
}

export function getLocaleFromUrl(url: URL): Locale {
	const [, first] = url.pathname.split("/");
	return first && isLocale(first) ? first : defaultLocale;
}

// Top-level route segments that carry a locale-specific slug, keyed by the
// canonical (English) segment. Product slugs (podup, helmly, ...) are brand
// names and are never translated — only these generic section names are.
const routeSlugs: Record<string, Partial<Record<Locale, string>>> = {
	projects: { es: "proyectos" },
	support: { es: "apoyar" },
	blog: { es: "blog" },
	changes: { es: "cambios" },
	privacy: { es: "privacidad" },
	architecture: { es: "arquitectura" },
	install: { es: "instalar" },
};

// A guide has a natural slug in each language, keyed by the English one. A post
// that is not listed here has one slug in both.
export const guideSlugs: Record<string, Partial<Record<Locale, string>>> = {
	"run-docker-compose-on-rootless-podman": { es: "docker-compose-en-podman-sin-root" },
	"install-podman-6": { es: "instalar-podman-6" },
	"protect-next-app-with-podup": { es: "proteger-app-next-con-podup" },
};

// The list pages of the blog: /blog/page/{n} and /blog/topic/{program}.
const blogSections: Record<string, Partial<Record<Locale, string>>> = {
	page: { es: "pagina" },
	topic: { es: "tema" },
};

function translateSegment(segment: string, locale: Locale, table = routeSlugs): string {
	return table[segment]?.[locale] ?? segment;
}

function canonicalSegment(segment: string, locale: Locale, table = routeSlugs): string {
	for (const [canonical, byLocale] of Object.entries(table)) {
		if (byLocale[locale] === segment) return canonical;
	}
	return segment;
}

// Strip the locale prefix from a pathname, returning the canonical
// (English-slugged) path regardless of which locale's slugs it used.
export function stripLocale(pathname: string): string {
	const clean = normalizePath(pathname);
	const [, first, second, ...rest] = clean.split("/");
	if (first && isLocale(first)) {
		const segments = second ? [canonicalSegment(second, first), ...rest] : [];
		if (segments[0] === "blog" && segments[1]) {
			const table = segments[2] ? blogSections : guideSlugs;
			segments[1] = canonicalSegment(segments[1], first, table);
		}
		return `/${segments.join("/")}`;
	}
	return clean;
}

// Build the URL for a canonical (English-slugged) path under a target locale.
export function localizePath(path: string, locale: Locale): string {
	const clean = path.startsWith("/") ? path : `/${path}`;
	const [, first, ...rest] = clean.split("/");
	const segments = first ? [translateSegment(first, locale), ...rest] : [];
	if (first === "blog" && segments[1]) {
		const table = segments[2] ? blogSections : guideSlugs;
		segments[1] = translateSegment(segments[1], locale, table);
	}
	const translated = `/${segments.join("/")}`.replace(/\/$/, "") || "/";
	if (locale === defaultLocale) {
		return translated;
	}
	return translated === "/" ? `/${locale}` : `/${locale}${translated}`;
}
