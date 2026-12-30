import { describe, expect, test } from "bun:test";
import { readdirSync, readFileSync } from "node:fs";
import releases from "../../data/releases.json";
import {
	anchorOf,
	compareVersionsDesc,
	formatDay,
	groupByMajor,
	hadNotePage,
	hasOwnPage,
	needsAction,
	versionOf,
	withNotes,
} from ".";

describe("hasOwnPage", () => {
	test("a guide has a page, a release only when it says so", () => {
		expect(hasOwnPage({ kind: "guide", ownPage: false })).toBe(true);
		expect(hasOwnPage({ kind: "release", ownPage: true })).toBe(true);
		expect(hasOwnPage({ kind: "release", ownPage: false })).toBe(false);
	});
});

describe("versionOf and anchorOf", () => {
	test("reads the version and writes the anchor", () => {
		expect(versionOf("podup-1-10-1", "podup")).toBe("1.10.1");
		expect(anchorOf("1.10.1")).toBe("v1-10-1");
	});

	test("refuses a slug that is not a release of the program", () => {
		expect(() => versionOf("epistle-0-19-0", "podup")).toThrow();
		expect(() => versionOf("podup-guide", "podup")).toThrow();
	});
});

describe("compareVersionsDesc", () => {
	test("orders by number, not by text", () => {
		const versions = ["1.9.3", "1.10.0", "7.2.0", "1.10.1", "2.0.0"];
		expect(versions.sort(compareVersionsDesc)).toEqual([
			"7.2.0",
			"2.0.0",
			"1.10.1",
			"1.10.0",
			"1.9.3",
		]);
	});
});

describe("needsAction", () => {
	test("finds the ways the notes mark a change to act on", () => {
		expect(needsAction("- **Breaking:** x")).toBe(true);
		expect(needsAction("- **Incompatible:** x")).toBe(true);
		expect(needsAction("**Cambios incompatibles:**\n")).toBe(true);
		expect(needsAction("intro\n\n## Incompatible\n")).toBe(true);
		expect(needsAction("## Changed in 7.2.0 that can need an edit\n")).toBe(true);
	});

	test("finds the section headings that name a change to act on", () => {
		expect(needsAction("## Antes de actualizar\n")).toBe(true);
		expect(needsAction("## Cambiado en 7.2.0 que puede pedir una edición\n")).toBe(true);
		expect(needsAction("**Incompatible changes:**\n")).toBe(true);
		expect(needsAction("## Before you update\n")).toBe(true);
	});

	test("says nothing for a note with fixes only", () => {
		expect(needsAction("## Fixed\n\n- A bug.\n")).toBe(false);
		expect(needsAction("This is not a breaking change.")).toBe(false);
	});

	test("says nothing for the words inside a plain sentence", () => {
		expect(needsAction("Read Before you update in the guide.")).toBe(false);
		expect(needsAction("This fix is not an Incompatible change.")).toBe(false);
	});
});

describe("formatDay", () => {
	test("keeps the calendar day whatever the time zone of the reader", () => {
		const before = process.env.TZ;
		process.env.TZ = "America/Bogota";
		try {
			expect(formatDay("en", "2027-01-01")).toBe("January 1, 2027");
		} finally {
			if (before === undefined) delete process.env.TZ;
			else process.env.TZ = before;
		}
	});
});

describe("groupByMajor", () => {
	test("keeps the order and makes one group per major version", () => {
		const items = ["7.2.0", "3.5.0", "3.4.0", "0.9.0"].map((version) => ({ version }));
		expect(groupByMajor(items).map((g) => [g.major, g.items.length])).toEqual([
			["7", 1],
			["3", 2],
			["0", 1],
		]);
		expect(groupByMajor([])).toEqual([]);
	});
});

describe("withNotes", () => {
	const listed = [
		{ version: "1.10.0", date: "2026-07-17" },
		{ version: "1.9.0", date: "2026-07-15" },
	];

	test("keeps every listed version and attaches its note", () => {
		const note = { version: "1.9.0", date: "2026-07-15" };
		expect(withNotes(listed, [note])).toEqual([
			{ version: "1.10.0", date: "2026-07-17", breaking: false, note: undefined },
			{ version: "1.9.0", date: "2026-07-15", breaking: false, note },
		]);
	});

	test("carries the breaking mark of the list", () => {
		const marked = [{ version: "1.10.0", date: "2026-07-17", breaking: true }];
		expect(withNotes(marked, [])[0].breaking).toBe(true);
	});

	test("shows a note the list does not hold yet", () => {
		const note = { version: "2.0.0", date: "2026-07-21" };
		expect(withNotes(listed, [note]).map((item) => item.version)).toEqual([
			"2.0.0",
			"1.10.0",
			"1.9.0",
		]);
	});
});

describe("hadNotePage", () => {
	test("covers podup from 1.0.0 to 3.5.0 and nothing else", () => {
		expect(hadNotePage("podup", "1.0.0")).toBe(true);
		expect(hadNotePage("podup", "3.5.0")).toBe(true);
		expect(hadNotePage("podup", "0.24.1")).toBe(false);
		expect(hadNotePage("podup", "4.0.0")).toBe(false);
		expect(hadNotePage("epistle", "1.0.0")).toBe(false);
	});
});

describe("src/data/releases.json", () => {
	test("lists each version once, newest first, with a day", () => {
		for (const list of Object.values(releases)) {
			const versions = list.map((item) => item.version);
			expect(versions).toEqual([...new Set(versions)].sort(compareVersionsDesc));
			for (const item of list) expect(item.date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
		}
	});
});

// The page of changes shows each note as written, so a note must itself put
// what needs action before what is new.
describe("the release notes in src/content", () => {
	const dir = new URL("../../content/blog/", import.meta.url);
	const files = readdirSync(dir).filter((name) => name.endsWith(".md"));

	test("a short note opens with its action section before any other", () => {
		const late: string[] = [];
		for (const name of files) {
			const source = readFileSync(new URL(name, dir), "utf8");
			if (source.includes("\nownPage: true")) continue;
			const headings = source.match(/^## .+$/gm) ?? [];
			const action = headings.findIndex((heading) => needsAction(heading));
			if (action > 0) late.push(name);
		}
		expect(late).toEqual([]);
	});
});
