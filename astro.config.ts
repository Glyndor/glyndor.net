import sitemap from "@astrojs/sitemap";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "astro/config";
import { beaconEndpoint, beaconUrl } from "./src/lib/analytics";
import { defaultLocale, locales, localizePath, stripLocale } from "./src/lib/i18n";
import { blogLastmods } from "./src/lib/sitemap-lastmod";
import { normalizePath } from "./src/lib/url";

const site = "https://glyndor.net";

// https://astro.build/config
// The date of every blog post, read once from its file.
const blogLastmod = blogLastmods(new URL("./src/content/blog/", import.meta.url));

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
				const links: { lang: string; url: string }[] = locales.map((locale) => ({
					lang: locale,
					url: new URL(localizePath(canonicalPath, locale), site).href,
				}));
				links.push({
					lang: "x-default",
					url: new URL(localizePath(canonicalPath, defaultLocale), site).href,
				});
				// A lastmod only for a blog post, from its own date; no other page gets one.
				const lastmod = blogLastmod.get(normalizePath(url.pathname));
				return { ...item, links, ...(lastmod ? { lastmod: lastmod.toISOString() } : {}) };
			},
		}),
	],
	vite: {
		plugins: [tailwindcss()],
	},
});
