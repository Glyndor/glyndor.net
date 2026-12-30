import type { APIRoute } from "astro";
import { getPostsByLocale } from "@/lib/blog";
import { blogFeed } from "@/lib/feed/blog";

// Prerendered at build time: the Spanish blog feed.
export const GET: APIRoute = async ({ site }) =>
	new Response(blogFeed("es", site, await getPostsByLocale("es")), {
		headers: { "Content-Type": "application/rss+xml; charset=utf-8" },
	});
