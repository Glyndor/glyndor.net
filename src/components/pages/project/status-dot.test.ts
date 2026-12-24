import { describe, expect, test } from "bun:test";
import { dotClass } from "./status-dot";

describe("dotClass", () => {
	test("a released project shows a pulsing green dot", () => {
		expect(dotClass("released")).toBe("text-signal-green dot-pulse");
	});

	test("a project coming soon uses the accent color", () => {
		expect(dotClass("comingSoon")).toBe("text-accent");
	});

	test("a project in development uses the amber signal", () => {
		expect(dotClass("inDevelopment")).toBe("text-signal-amber");
	});
});
