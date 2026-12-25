// Title and description for a blog listing page. Page 1 keeps the plain
// heading; every later page names its position so each one is distinct.

export interface ListingHeadInput {
	title: string;
	siteName: string;
	subtitle: string;
	pageWord: string;
	ofWord: string;
	current: number;
	last: number;
	project?: string;
}

export interface ListingHead {
	title: string;
	description: string;
}

export function listingHead({
	title,
	siteName,
	subtitle,
	pageWord,
	ofWord,
	current,
	last,
	project,
}: ListingHeadInput): ListingHead {
	const heading = project ? `${project} — ${title}` : title;
	if (current === 1) {
		return { title: `${heading} — ${siteName}`, description: subtitle };
	}
	const position = `${pageWord} ${current} ${ofWord} ${last}`;
	// A subtitle that already ends a sentence gets no second full stop.
	const sentence = /[.!?]$/.test(subtitle) ? subtitle : `${subtitle}.`;
	return {
		title: `${heading} — ${position} — ${siteName}`,
		description: `${sentence} ${position}.`,
	};
}
