import { readdirSync, readFileSync } from "node:fs";
import { type Locale, localizePath } from "./i18n";
import { normalizePath } from "./url";

// Read by astro.config.ts, which cannot use the "@/" alias: relative imports only.

// One post file: its name, for error messages, and its text.
export interface PostSource {
	name: string;
	text: string;
}

// The `key: value` lines between the two "---" fences of a post file. A value
// wrapped in double or single quotes is read without the quotes.
export function parseFrontmatter(source: string): Record<string, string> {
	const block = /^---\r?\n([\s\S]*?)\r?\n---/.exec(source);
	if (!block) return {};
	const fields: Record<string, string> = {};
	for (const line of block[1].split(/\r?\n/)) {
		const field = /^([A-Za-z]+):\s*(.*)$/.exec(line);
		if (field) fields[field[1]] = field[2].replace(/^(["'])(.*)\1$/, "$2");
	}
	return fields;
}

// The `date` of a post must be a real calendar day written YYYY-MM-DD.
function dateOf(name: string, value: string): Date {
	const date = new Date(value);
	const real =
		/^\d{4}-\d{2}-\d{2}$/.test(value) &&
		!Number.isNaN(date.getTime()) &&
		date.toISOString().slice(0, 10) === value;
	if (!real) {
		throw new Error(`${name}: date "${value}" is not a real ISO date (YYYY-MM-DD)`);
	}
	return date;
}

// The date of each blog post, keyed by the normalized path of its page.
// The date is the post's own `date` field; nothing else is given a lastmod.
export function postLastmods(sources: readonly PostSource[]): Map<string, Date> {
	const lastmods = new Map<string, Date>();
	const owners = new Map<string, string>();
	for (const { name, text } of sources) {
		const { urlSlug, locale, date } = parseFrontmatter(text);
		if (!urlSlug || !locale || !date) {
			throw new Error(`${name}: blog post without urlSlug, locale or date`);
		}
		const owner = owners.get(`${locale}/${urlSlug}`);
		if (owner) {
			throw new Error(`${name}: same urlSlug and locale as ${owner}`);
		}
		owners.set(`${locale}/${urlSlug}`, name);
		const path = normalizePath(localizePath(`/blog/${urlSlug}`, locale as Locale));
		lastmods.set(path, dateOf(name, date));
	}
	return lastmods;
}

export function blogLastmods(dir: URL): Map<string, Date> {
	const sources = readdirSync(dir)
		.filter((name) => name.endsWith(".md"))
		.map((name) => ({ name, text: readFileSync(new URL(name, dir), "utf8") }));
	return postLastmods(sources);
}
