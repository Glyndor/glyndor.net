// What a reader of one post is offered next: the other guides about the same
// program (a guide is also offered the other guides), then every change of that program, or the blog when there is neither.
import { type ChangeProgram, changePrograms } from ".";

export interface NextLink {
	label: string;
	path: string;
}

interface Candidate {
	slug: string;
	data: { kind: "guide" | "release"; project?: string; title: string };
}

export interface NextLabels {
	allChanges: string;
	blog: string;
}

export function nextLinks(
	post: Candidate,
	posts: readonly Candidate[],
	labels: NextLabels,
): NextLink[] {
	const sameProgram = (other: Candidate) => other.data.project === post.data.project;
	const links: NextLink[] = posts
		.filter(
			(other) =>
				other.slug !== post.slug &&
				other.data.kind === "guide" &&
				(post.data.kind === "guide" || sameProgram(other)),
		)
		.sort((a, b) => Number(sameProgram(b)) - Number(sameProgram(a)))
		.slice(0, 2)
		.map((other) => ({ label: other.data.title, path: `/blog/${other.slug}` }));
	const project = post.data.project;
	if (project && (changePrograms as readonly string[]).includes(project)) {
		links.push({
			label: labels.allChanges.replace("{program}", project as ChangeProgram),
			path: `/changes/${project}`,
		});
	}
	return links.length > 0 ? links : [{ label: labels.blog, path: "/blog" }];
}
