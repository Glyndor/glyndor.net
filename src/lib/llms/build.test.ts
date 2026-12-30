import { describe, expect, test } from "bun:test";
import { type InstallMethod, installMethods } from "@/data/install";
import type { FeedPost } from "@/lib/feed/blog";
import { getDictionary } from "@/lib/i18n";
import { buildLlmsTxt } from "@/lib/llms/build";
import { programEntry, programSlugs } from "@/lib/programs";

const site = "https://glyndor.net";

function post(slug: string, title: string): FeedPost {
	return { slug, data: { title, description: `About ${title}.`, date: new Date("2026-07-20") } };
}

const posts = [
	post("p-1", "Post one"),
	post("p-2", "Post two"),
	post("p-3", "Post three"),
	post("p-4", "Post four"),
	post("p-5", "Post five"),
	post("p-6", "Post six"),
];

const text = buildLlmsTxt({ site, posts });

// Lines inside fenced code blocks, which must be install commands.
function fencedLines(source: string): string[] {
	const lines: string[] = [];
	let inside = false;
	for (const line of source.split("\n")) {
		if (line === "```") {
			inside = !inside;
			continue;
		}
		if (inside) lines.push(line);
	}
	return lines;
}

function allCommands(): string[] {
	return Object.values(installMethods)
		.flat()
		.flatMap((method: InstallMethod) => method.command.split("\n"));
}

describe("buildLlmsTxt structure", () => {
	test("starts with the H1 Glyndor and a one-line blockquote", () => {
		const lines = text.split("\n");
		expect(lines[0]).toBe("# Glyndor");
		expect(lines[2]).toStartWith("> ");
		expect(lines[3]).toBe("");
	});

	test("lists every program once, in the guide order", () => {
		const hrefs = [
			...text.matchAll(/^- \[[^\]]+\]\((https:\/\/glyndor\.net\/projects\/[^)]+)\)/gm),
		].map((m) => m[1]);
		expect(hrefs).toEqual(programSlugs.map((slug) => `${site}/projects/${slug}`));
	});

	test("links the architecture page and the docs of every public repository", () => {
		expect(text).toContain("](https://glyndor.net/architecture)");
		for (const slug of programSlugs) {
			const { repo } = programEntry(getDictionary("en"), slug);
			expect(text).toContain(`](${repo}#readme)`);
			expect(text).toContain(`](${repo}/tree/main/docs)`);
		}
	});

	test("links the installation page", () => {
		const { title, lead } = getDictionary("en").install;
		expect(text).toContain(`- [${title}](${site}/install): ${lead}\n`);
	});

	test("lists the five latest posts and no more", () => {
		const postLinks = text.match(/^- \[Post [a-z]+\]\(https:\/\/glyndor\.net\/blog\//gm) ?? [];
		expect(postLinks.length).toBe(5);
		expect(text).not.toContain("Post six");
		expect(text).toContain("](https://glyndor.net/blog/p-1)");
	});

	test("gives podup and epistle choose, need, limits and install sections", () => {
		for (const name of ["podup", "epistle"]) {
			expect(text).toContain(`## ${name}: when to choose it, what it needs, install`);
		}
		expect(text).toContain("- Choose it for: Your docker-compose files on rootless Podman.");
		expect(text).toContain("- Requirements: Needs Podman 6.2.0 or newer.");
	});

	test("throws without a site, since its links cannot be made absolute", () => {
		expect(() => buildLlmsTxt({ site: undefined, posts })).toThrow("site is not set");
	});

	test("gives podup and epistle their limits before the install block", () => {
		const t = getDictionary("en");
		for (const slug of ["podup", "epistle"] as const) {
			const limits = `- Limits: ${t.projects[slug].goodToKnow.text}`;
			const install = text.indexOf(`## ${t.projects[slug].name}: when to choose it`);
			const limitsAt = text.indexOf(limits, install);
			expect(limitsAt).toBeGreaterThan(install);
			expect(limitsAt).toBeLessThan(text.indexOf("- Install (", limitsAt));
		}
	});

	test("folds a description with a line break into one line", () => {
		const folded = buildLlmsTxt({
			site,
			posts: [
				{
					slug: "multi",
					data: {
						title: "Two lines",
						description: "First line\n\nsecond line",
						date: new Date("2026-07-20"),
					},
				},
			],
		});
		expect(folded).toContain(
			"- [Two lines](https://glyndor.net/blog/multi): First line second line\n",
		);
		expect(folded).not.toContain("First line\n");
	});

	test("ends with one newline", () => {
		expect(text.endsWith("\n")).toBe(true);
		expect(text.endsWith("\n\n")).toBe(false);
	});
});

describe("buildLlmsTxt install blocks", () => {
	test("precedes each install block with its English label and platform", () => {
		const en = (value: { en: string } | string) =>
			typeof value === "string" ? value : value.en;
		for (const slug of ["podup", "epistle"] as const) {
			for (const method of installMethods[slug] ?? []) {
				const heading = `- Install (${en(method.label)}, ${en(method.platform)}):\n\n\`\`\`\n${method.command}\n\`\`\``;
				expect(text).toContain(heading);
			}
		}
	});
});

describe("buildLlmsTxt commands", () => {
	test("every fenced command is an install command from install.ts", () => {
		const known = new Set(allCommands());
		const written = fencedLines(text);
		expect(written.length).toBeGreaterThan(0);
		for (const command of written) {
			expect(known.has(command)).toBe(true);
		}
	});

	test("contains every install command of podup and epistle", () => {
		const written = new Set(fencedLines(text));
		for (const slug of ["podup", "epistle"] as const) {
			for (const method of installMethods[slug] ?? []) {
				for (const command of method.command.split("\n")) {
					expect(written.has(command)).toBe(true);
				}
			}
		}
	});

	test("writes no command for programs without an install entry", () => {
		const written = fencedLines(text);
		expect(written.some((line) => line.includes("helmly-agent"))).toBe(false);
		expect(written.some((line) => line.includes("epistle-panel"))).toBe(false);
	});
});
