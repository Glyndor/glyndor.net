// The security policy file at /.well-known/security.txt, in the format of RFC 9116. The
// Expires field is set when the site is built, so it always names a date a
// little under a year ahead; the site is rebuilt before that date passes.

const DAY_MS = 24 * 60 * 60 * 1000;

// The file's lifetime from its build. Kept under a year so that the file
// never claims more than RFC 9116 allows for a single renewal.
export const SECURITY_TXT_LIFETIME_DAYS = 364;

// RFC 3339 without fractional seconds: the time in UTC with a "Z" suffix.
export function formatExpires(now: Date): string {
	return new Date(now.getTime() + SECURITY_TXT_LIFETIME_DAYS * DAY_MS)
		.toISOString()
		.replace(/\.\d{3}Z$/, "Z");
}

// The whole file for a build that happens at `now`. Each field is one line.
export function buildSecurityTxt(now: Date): string {
	return [
		"Contact: https://github.com/Glyndor/glyndor.net/security/advisories/new",
		"Policy: https://github.com/Glyndor/.github/blob/main/SECURITY.md",
		"Preferred-Languages: en, es",
		"Canonical: https://glyndor.net/.well-known/security.txt",
		`Expires: ${formatExpires(now)}`,
		"",
	].join("\n");
}
