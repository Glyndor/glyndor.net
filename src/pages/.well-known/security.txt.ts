import type { APIRoute } from "astro";
import { buildSecurityTxt } from "@/lib/security-txt";

// Prerendered at build time, so Expires is set from the build's own clock.
export const GET: APIRoute = () =>
	new Response(buildSecurityTxt(new Date()), {
		headers: { "Content-Type": "text/plain; charset=utf-8" },
	});
