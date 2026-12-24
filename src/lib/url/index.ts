// With `build.format: "file"` the pathname Astro reports at build time is the
// file name ("/projects.html", "/blog/index.html"), while the site is served
// and linked without it. Every URL derived from a pathname goes through here.
export function normalizePath(pathname: string): string {
	const clean = pathname
		.replace(/\/+$/, "")
		.replace(/\.html$/, "")
		.replace(/\/index$/, "")
		.replace(/\/+$/, "");
	return clean || "/";
}

export function canonicalUrl(pathname: string, site: URL | string | undefined): string {
	return new URL(normalizePath(pathname), site).href;
}
