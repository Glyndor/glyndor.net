// With `build.format: "file"` the pathname Astro reports at build time is the
// file name ("/projects.html", "/blog/index.html"), while the site is served
// and linked without it. Every URL derived from a pathname goes through here.

// The URL parser drops C0 controls and space at both ends of its input.
function trimNoise(text: string): string {
	let start = 0;
	let end = text.length;
	while (start < end && text.charCodeAt(start) <= 0x20) start++;
	while (end > start && text.charCodeAt(end - 1) <= 0x20) end--;
	return text.slice(start, end);
}

// A "." segment, or its percent-encoded spelling, names the directory it sits in.
function isSingleDot(segment: string): boolean {
	const lower = segment.toLowerCase();
	return lower === "." || lower === "%2e";
}

// A ".." segment, or a spelling of it with encoded dots, climbs one level.
function isDoubleDot(segment: string): boolean {
	const lower = segment.toLowerCase();
	return lower === ".." || lower === ".%2e" || lower === "%2e." || lower === "%2e%2e";
}

// The URL parser resolves dot segments in the path it is given, so canonicalUrl
// would build a different path from the one normalizePath returns unless the
// same folding happens here. Takes and returns a path that starts with "/".
// One pass; a ".." at the root is dropped.
function foldDotSegments(path: string): string {
	const kept: string[] = [];
	for (const segment of path.slice(1).split("/")) {
		if (isSingleDot(segment)) {
			continue;
		}
		if (isDoubleDot(segment)) {
			kept.pop();
			continue;
		}
		kept.push(segment);
	}
	return `/${kept.join("/")}`;
}

// Paths come from the build; a longer one is refused because the strip loop is quadratic.
const MAX_PATH_LENGTH = 2048;

export function normalizePath(pathname: string): string {
	if (pathname.length > MAX_PATH_LENGTH) {
		throw new Error(`path is too long: ${pathname.length} characters`);
	}
	// Map what the URL parser would reinterpret before reading the path:
	// it deletes tab, LF and CR anywhere, and treats a backslash as a slash.
	const mapped = trimNoise(
		pathname
			.replace(/[\t\n\r]/g, "")
			.replace(/\\/g, "/")
			.split(/[?#]/, 1)[0],
	)
		.replace(/\/{2,}/g, "/")
		.replace(/^\/+/, "");
	let clean = foldDotSegments(`/${mapped}`);
	let previous = "";
	while (clean !== previous) {
		previous = clean;
		// Stripping can leave a dot segment behind ("/a/...html" leaves "/a/.."),
		// so the fold runs on every pass until neither step changes the path.
		clean = foldDotSegments(
			trimNoise(clean)
				.replace(/\/+$/, "")
				.replace(/\.html$/, "")
				.replace(/\/index$/, ""),
		);
	}
	return clean;
}

export function canonicalUrl(pathname: string, site: URL | string | undefined): string {
	if (site === undefined || (typeof site === "string" && site.trim() === "")) {
		throw new Error("site is not set: astro.config needs a site to build canonical URLs");
	}
	let base: URL;
	try {
		base = new URL(site);
	} catch {
		throw new Error(`site is not a URL: ${site}`);
	}
	const url = new URL(base);
	url.pathname = normalizePath(pathname);
	url.search = "";
	url.hash = "";
	if (url.origin !== base.origin) {
		throw new Error("canonical URL left the site");
	}
	return url.href;
}
