import type { getDictionary } from "@/lib/i18n";

// The seven programs of the site, in the order the guide lists them.
export const programSlugs = [
	"podman",
	"podup",
	"epistle",
	"epistle-panel",
	"helmly",
	"helmly-agent",
	"authcore",
] as const;

export type ProgramSlug = (typeof programSlugs)[number];

type Dictionary = ReturnType<typeof getDictionary>;

// The dictionary entry of a program. helmly-agent and epistle-panel are kept
// at the top of the dictionary, not under `projects`.
export function programEntry(t: Dictionary, slug: ProgramSlug) {
	if (slug === "epistle-panel") return t.epistlePanel;
	if (slug === "helmly-agent") return t.helmlyAgent;
	return t.projects[slug];
}
