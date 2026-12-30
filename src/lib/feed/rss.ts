import { escapeXml } from "./xml";

// RSS 2.0. Every text value is escaped by escapeXml; dates are written in the
// RFC 822 form that RSS requires.

export interface FeedItem {
	title: string;
	link: string;
	description: string;
	date: Date;
}

export interface FeedChannel {
	title: string;
	link: string;
	description: string;
	language: string;
	items: readonly FeedItem[];
}

function renderItem(item: FeedItem): string {
	if (Number.isNaN(item.date.valueOf())) {
		throw new Error(`feed item has no valid date: ${item.link}`);
	}
	return [
		"    <item>",
		`      <title>${escapeXml(item.title)}</title>`,
		`      <link>${escapeXml(item.link)}</link>`,
		`      <guid>${escapeXml(item.link)}</guid>`,
		`      <description>${escapeXml(item.description)}</description>`,
		`      <pubDate>${item.date.toUTCString()}</pubDate>`,
		"    </item>",
	].join("\n");
}

export function buildRss(channel: FeedChannel): string {
	return [
		'<?xml version="1.0" encoding="UTF-8"?>',
		'<rss version="2.0">',
		"  <channel>",
		`    <title>${escapeXml(channel.title)}</title>`,
		`    <link>${escapeXml(channel.link)}</link>`,
		`    <description>${escapeXml(channel.description)}</description>`,
		`    <language>${escapeXml(channel.language)}</language>`,
		...channel.items.map(renderItem),
		"  </channel>",
		"</rss>",
		"",
	].join("\n");
}
