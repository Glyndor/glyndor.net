import { type InstallMethod, installMethods, type Localized } from "@/data/install";
import type { FeedPost } from "@/lib/feed/blog";
import { getDictionary, localizePath } from "@/lib/i18n";
import { programEntry, programSlugs } from "@/lib/programs";
import { canonicalUrl } from "@/lib/url";

// The plain-text guide for AI assistants (https://llmstxt.org). Every sentence
// is taken from the English dictionary and every command from install.ts; this
// file writes no product text and no command of its own.

// The two programs that get a "choose, need, limits, install" section.
const installGuides = ["podup", "epistle"] as const;

// Newest posts listed in the guide.
const latestPostCount = 5;

const en = (value: Localized): string => (typeof value === "string" ? value : value.en);

// One line of text: whitespace inside a value is folded so no value splits a line.
function line(text: string): string {
	return text.replace(/\s+/g, " ").trim();
}

function installBlock(method: InstallMethod): string[] {
	return [
		line(`- Install (${en(method.label)}, ${en(method.platform)}):`),
		"",
		"```",
		method.command,
		"```",
		"",
	];
}

export interface LlmsInput {
	site: URL | string | undefined;
	posts: readonly FeedPost[];
}

export function buildLlmsTxt({ site, posts }: LlmsInput): string {
	const t = getDictionary("en");
	const url = (path: string) => canonicalUrl(localizePath(path, "en"), site);
	const out: string[] = [];

	out.push("# Glyndor", "", `> ${line(t.site.description)}`, "");

	out.push("## Programs", "");
	for (const slug of programSlugs) {
		const p = programEntry(t, slug);
		out.push(`- [${p.name}](${url(`/projects/${slug}`)}): ${line(p.metaDescription)}`);
	}
	out.push("");

	out.push("## Installation", "");
	out.push(`- [${line(t.install.title)}](${url("/install")}): ${line(t.install.lead)}`, "");

	for (const slug of installGuides) {
		const p = t.projects[slug];
		out.push(`## ${p.name}: when to choose it, what it needs, install`, "");
		out.push(`- Choose it for: ${line(p.tagline)}`);
		if (p.requirements) out.push(`- Requirements: ${line(p.requirements)}`);
		out.push(`- Limits: ${line(p.goodToKnow.text)}`, "");
		for (const method of installMethods[slug] ?? []) {
			out.push(...installBlock(method));
		}
	}

	out.push("## How they fit together", "");
	out.push(`- [How it fits together](${url("/architecture")}): ${line(t.architecture.lead)}`, "");

	out.push("## Documentation", "");
	for (const slug of programSlugs) {
		const { repo } = programEntry(t, slug);
		out.push(`- [${slug} README](${repo}#readme): The README of ${slug} on GitHub.`);
		out.push(`- [${slug} docs](${repo}/tree/main/docs): The docs folder of ${slug} on GitHub.`);
	}
	out.push("");

	out.push("## Latest posts", "");
	for (const post of posts.slice(0, latestPostCount)) {
		out.push(
			`- [${line(post.data.title)}](${canonicalUrl(localizePath(`/blog/${post.slug}`, "en"), site)}): ${line(post.data.description)}`,
		);
	}

	return `${out.join("\n")}\n`;
}
