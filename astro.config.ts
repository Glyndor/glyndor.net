import sitemap from "@astrojs/sitemap";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "astro/config";
import { beaconEndpoint, beaconUrl } from "./src/lib/analytics";
import { defaultLocale, locales, localizePath, stripLocale } from "./src/lib/i18n";
import { blogListEntries, blogSources, postLastmods } from "./src/lib/sitemap-lastmod";
import { normalizePath } from "./src/lib/url";

const site = "https://glyndor.net";

// https://astro.build/config
// The date of every blog post and the pages of the blog list, read once from the files.
const posts = blogSources(new URL("./src/content/blog/", import.meta.url));
const blogLastmod = postLastmods(posts);
const blogLists = blogListEntries(posts);

export default defineConfig({
	site,
	trailingSlash: "never",
	build: {
		// <path>.html instead of <path>/index.html, matching trailingSlash:
		// "never" -- localizePath() already builds clean, no-trailing-slash
		// paths, so the build output now matches what the app itself links to.
		format: "file",
	},
	security: {
		// Astro writes a <meta> policy into every page with a hash for each
		// script and stylesheet it builds.
		csp: {
			algorithm: "SHA-256",
			// The analytics script is the one foreign script; its report address is the
			// one foreign connection. Nothing else is allowed.
			scriptDirective: {
				resources: ["'self'", beaconUrl],
			},
			directives: [
				"default-src 'self'",
				// The grain texture and the smallest font subset are data: URLs.
				"img-src 'self' data:",
				"font-src 'self' data:",
				"object-src 'none'",
				`connect-src 'self' ${beaconEndpoint}`,
			],
		},
	},
	markdown: {
		// The highlighter colours code with style attributes, which the
		// policy forbids.
		syntaxHighlight: false,
	},
	server: {
		port: 15694,
	},
	i18n: {
		defaultLocale: "en",
		locales: ["en", "es"],
		routing: {
			prefixDefaultLocale: false,
		},
	},
	integrations: [
		sitemap({
			// The 404 pages are noindex and must not be advertised. The
			// integration only filters /404 and /500 by itself, so the Spanish
			// one (/es/404) needs this.
			filter: (page) => !/(^|\/)404\/?$/.test(new URL(page).pathname),
			// The en/es routes use locale-specific slugs (proyectos, apoyar — see
			// src/lib/i18n), so the sitemap integration's own prefix-based i18n
			// pairing can't match alternates; pair them by hand with the same
			// canonical-path logic the pages themselves use.
			serialize(item) {
				const url = new URL(item.url);
				const canonicalPath = stripLocale(url.pathname);
				const path = normalizePath(url.pathname);
				// A list page of the blog may have no page of the same number in the other language.
				const list = blogLists.get(path);
				const pathIn = (locale: (typeof locales)[number]) =>
					list ? list.alternates[locale] : localizePath(canonicalPath, locale);
				const links: { lang: string; url: string }[] = locales.flatMap((locale) => {
					const alternate = pathIn(locale);
					return alternate ? [{ lang: locale, url: new URL(alternate, site).href }] : [];
				});
				// A page the default language does not have is its own x-default.
				links.push({
					lang: "x-default",
					url: new URL(pathIn(defaultLocale) ?? path, site).href,
				});
				// A lastmod only for a blog post or a later list page, from the articles; no other page gets one.
				const lastmod = blogLastmod.get(path) ?? list?.lastmod;
				return { ...item, links, ...(lastmod ? { lastmod: lastmod.toISOString() } : {}) };
			},
		}),
	],
	vite: {
		plugins: [tailwindcss()],
	},
});
