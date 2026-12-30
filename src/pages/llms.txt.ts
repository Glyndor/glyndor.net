import type { APIRoute } from "astro";
import { getPostsByLocale } from "@/lib/blog";
import { buildLlmsTxt } from "@/lib/llms/build";

// Prerendered at build time from the English posts and dictionary.
export const GET: APIRoute = async ({ site }) =>
	new Response(buildLlmsTxt({ site, posts: await getPostsByLocale("en") }), {
		headers: { "Content-Type": "text/plain; charset=utf-8" },
	});
