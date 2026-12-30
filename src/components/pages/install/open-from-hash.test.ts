import { describe, expect, test } from "bun:test";
import { watchHash } from "./open-from-hash";

function page(hash: string) {
	const details = { open: false };
	const root = {
		getElementById: (id: string) =>
			id === "apt" ? ({ querySelector: () => details } as unknown as HTMLElement) : null,
	};
	let listener = () => {};
	const view = {
		location: { hash },
		addEventListener: (_type: "hashchange", added: () => void) => {
			listener = added;
		},
	};
	watchHash(view, root);
	return { details, view, change: () => listener() };
}

describe("open from hash", () => {
	test("#apt opens on load", () => {
		expect(page("#apt").details.open).toBe(true);
	});

	test("#apt opens when the hash changes", () => {
		const { details, view, change } = page("");
		expect(details.open).toBe(false);
		view.location.hash = "#apt";
		change();
		expect(details.open).toBe(true);
	});

	test("a malformed or unknown hash neither throws nor opens anything", () => {
		for (const hash of ["#%E0%A4%A", "#%", "#nothing", "#"]) {
			expect(page(hash).details.open).toBe(false);
		}
	});
});
