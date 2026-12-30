// The only place that writes text into XML. Every feed value goes through it.
const XML_ENTITIES: Record<string, string> = {
	"&": "&amp;",
	"<": "&lt;",
	">": "&gt;",
	'"': "&quot;",
	"'": "&apos;",
};

// Code units that XML 1.0 forbids: C0 controls other than tab, line feed and
// carriage return, and the two non-characters U+FFFE and U+FFFF.
function isForbiddenUnit(code: number): boolean {
	return (
		(code < 0x20 && code !== 0x09 && code !== 0x0a && code !== 0x0d) ||
		code === 0xfffe ||
		code === 0xffff
	);
}

// Removes the forbidden characters and every lone surrogate; a valid pair is kept.
export function stripForbidden(value: string): string {
	let out = "";
	for (let i = 0; i < value.length; i++) {
		const code = value.charCodeAt(i);
		if (isForbiddenUnit(code)) continue;
		if (code >= 0xd800 && code <= 0xdbff) {
			const next = value.charCodeAt(i + 1);
			if (next >= 0xdc00 && next <= 0xdfff) {
				out += value.slice(i, i + 2);
				i++;
			}
			continue;
		}
		if (code >= 0xdc00 && code <= 0xdfff) continue;
		out += value[i];
	}
	return out;
}

export function escapeXml(value: string): string {
	return stripForbidden(value).replace(/[&<>"']/g, (char) => XML_ENTITIES[char]);
}
