import type { Locale } from "@/lib/i18n";
import { getDictionary, localizePath } from "@/lib/i18n";
import { canonicalUrl } from "@/lib/url";
import { buildRss } from "./rss";

export interface FeedPost {
	slug: string;
	data: { title: string; description: string; date: Date };
}

// The RSS 2.0 feed of one language's blog. Posts are given newest first.
export function blogFeed(
	locale: Locale,
	site: URL | string | undefined,
	posts: readonly FeedPost[],
): string {
	const t = getDictionary(locale);
	return buildRss({
		title: `${t.site.name} | ${t.blog.title}`,
		link: canonicalUrl(localizePath("/blog", locale), site),
		description: t.blog.subtitle,
		language: locale,
		items: posts.map((post) => ({
			title: post.data.title,
			link: canonicalUrl(localizePath(`/blog/${post.slug}`, locale), site),
			description: post.data.description,
			date: post.data.date,
		})),
	});
}
