// JSON for an application/ld+json block. The block sits in the head before
// the page's policy, so its text must not be able to end the script element;
// \u003c is the same character to every JSON parser.
export function jsonLd(value: unknown): string {
	return JSON.stringify(value).replaceAll("<", "\\u003c");
}
