// Turns the HTML Astro renders for a post into the pieces the page draws:
// headings that can be linked, notes and warnings, tables that scroll in their
// own box, and code blocks split out so that a component can draw them with a
// copy button. Build time only.

export interface ProseLabels {
	note: string;
	warning: string;
	// The name of a table; the heading before it is appended after ": ".
	table: string;
}

export type Segment =
	| { type: "html"; html: string }
	| { type: "code"; pre: string; text: string; title: string | null };

export interface ProseOptions {
	labels: ProseLabels;
	// The Markdown source, which holds the file name of a fenced block.
	source?: string;
	// Prefixed to heading ids, so that two notes on one page do not collide.
	idPrefix?: string;
	// How many levels headings move down: a note under an h2 is one.
	demote?: number;
}

const entities: Record<string, string> = {
	lt: "<",
	gt: ">",
	quot: '"',
	apos: "'",
	amp: "&",
};

export function decodeEntities(text: string): string {
	return text.replace(/&(#x?[0-9a-f]+|lt|gt|quot|apos|amp);/gi, (whole, name: string) => {
		if (name[0] !== "#") return entities[name.toLowerCase()] ?? whole;
		const hex = name[1].toLowerCase() === "x";
		const code = Number.parseInt(name.slice(hex ? 2 : 1), hex ? 16 : 10);
		return code <= 0x10ffff ? String.fromCodePoint(code) : whole;
	});
}

// The file name of each fenced block, in order: ```yaml title=compose.yaml
export function fenceTitles(source: string): (string | null)[] {
	const titles: (string | null)[] = [];
	let fence: string | null = null;
	for (const line of source.split("\n")) {
		const match = /^\s*(`{3,}|~{3,})\s*(.*)$/.exec(line);
		if (!match) continue;
		if (fence === null) {
			fence = match[1];
			const title = /\btitle=(?:"([^"]+)"|(\S+))/.exec(match[2]);
			titles.push(title ? (title[1] ?? title[2]) : null);
		} else if (match[1][0] === fence[0] && match[1].length >= fence.length && match[2] === "") {
			fence = null;
		}
	}
	return titles;
}

function headings(html: string, idPrefix: string, demote: number): string {
	return html.replace(
		/<h([2-4]) id="([^"]*)">([\s\S]*?)<\/h\1>/g,
		(_, level: string, id: string, inner: string) => {
			const tag = `h${Math.min(Number(level) + demote, 6)}`;
			const anchor = `${idPrefix}${id}`;
			const body = /<a[\s>]/.test(inner)
				? inner
				: `<a class="heading-link" href="#${anchor}">${inner}</a>`;
			return `<${tag} id="${anchor}">${body}</${tag}>`;
		},
	);
}

// "> [!NOTE]" and "> [!WARNING]" become a titled box.
function callouts(html: string, labels: ProseLabels): string {
	return html.replace(
		/<blockquote>\s*<p>\[!(NOTE|WARNING)\]\s*([\s\S]*?)<\/blockquote>/g,
		(_, kind: string, rest: string) => {
			const name = kind === "NOTE" ? "note" : "warning";
			const first = rest.startsWith("</p>") ? rest.slice(4) : `<p>${rest}`;
			return `<div class="callout callout-${name}" role="note"><p class="callout-title">${labels[name]}</p>${first.trim()}</div>`;
		},
	);
}

const attributeEntities: Record<string, string> = {
	"&": "&amp;",
	"<": "&lt;",
	">": "&gt;",
	'"': "&quot;",
	"'": "&#39;",
};

function escapeAttribute(text: string): string {
	return text.replace(/[&<>"']/g, (char) => attributeEntities[char]);
}

// "Table: {nearest previous heading}", or the bare name when no heading comes before.
// The heading text is decoded first so that "&amp;" is escaped once, not twice.
function tableName(before: string, name: string): string {
	const last = [...before.matchAll(/<h[1-6] id="[^"]*">([\s\S]*?)<\/h[1-6]>/g)].at(-1);
	const title = last ? decodeEntities(last[1].replace(/<[^>]+>/g, "")).trim() : "";
	return escapeAttribute(title ? `${name}: ${title}` : name);
}

function tables(html: string, labels: ProseLabels): string {
	return html.replace(
		/<table>[\s\S]*?<\/table>/g,
		(table, offset: number) =>
			`<div class="table-scroll" role="region" aria-label="${tableName(html.slice(0, offset), labels.table)}" tabindex="0">${table}</div>`,
	);
}

export function toSegments(rendered: string, options: ProseOptions): Segment[] {
	const { labels, source = "", idPrefix = "", demote = 0 } = options;
	const html = tables(callouts(headings(rendered, idPrefix, demote), labels), labels);
	const titles = fenceTitles(source);
	const block = /<pre><code(?: class="[^"]*")?>([\s\S]*?)<\/code><\/pre>/g;
	const blocks = [...html.matchAll(block)];
	// An indented block has no fence: better no names than a name on the wrong block.
	const named = blocks.length === titles.length;
	const segments: Segment[] = [];
	let end = 0;
	blocks.forEach((match, index) => {
		if (match.index > end) segments.push({ type: "html", html: html.slice(end, match.index) });
		segments.push({
			type: "code",
			pre: match[0],
			text: decodeEntities(match[1]).replace(/\n$/, ""),
			title: named ? titles[index] : null,
		});
		end = match.index + match[0].length;
	});
	if (end < html.length) segments.push({ type: "html", html: html.slice(end) });
	return segments;
}
