import { describe, expect, test } from "bun:test";
import { barPercent, scaleDomain } from ".";

const finite = (n: number) => Number.isFinite(n) && !Number.isNaN(n);

describe("scaleDomain", () => {
	test("linear keeps the chart's own ticks", () => {
		// 900 / 4 = 225 -> tick 100 -> ceil(2.25) * 100 * 4 = 1200
		expect(scaleDomain([10, 120, 900], "linear")).toEqual({ min: 0, max: 1200 });
	});
	test("log ignores zeros and negatives when it sets the axis", () => {
		expect(scaleDomain([0, 3, 40], "log")).toEqual({ min: 1, max: 100 });
		expect(scaleDomain([-5, 2, 300], "log")).toEqual({ min: 1, max: 1000 });
	});
	test("log with all values equal to a power of ten keeps a non-empty axis", () => {
		const d = scaleDomain([10, 10, 10], "log");
		expect(d.max).toBeGreaterThan(d.min);
	});
	test("linear and log with no positive value give a unit axis", () => {
		expect(scaleDomain([0, 0, 0], "linear")).toEqual({ min: 0, max: 1 });
		expect(scaleDomain([0, 0, 0], "log")).toEqual({ min: 1, max: 10 });
	});
});

describe("barPercent", () => {
	test("normal case: a value sits at its place on the scale", () => {
		const linear = scaleDomain([10, 120, 900], "linear");
		expect(barPercent(900, linear, "linear")).toBe(75);
		expect(barPercent(300, linear, "linear")).toBe(25);
		const log = scaleDomain([3, 40, 300], "log"); // 1..1000
		expect(barPercent(10, log, "log")).toBeCloseTo(33.33, 1);
		expect(barPercent(1000, log, "log")).toBe(100);
	});

	test("log with 0 gives an empty bar, never NaN or -Infinity", () => {
		const d = scaleDomain([0, 3, 40], "log");
		expect(barPercent(0, d, "log")).toBe(0);
		expect(finite(barPercent(0, d, "log"))).toBe(true);
	});

	test("log with a negative value gives an empty bar", () => {
		const d = scaleDomain([-5, 2, 300], "log");
		expect(barPercent(-5, d, "log")).toBe(0);
	});

	test("log with all values equal gives finite widths", () => {
		const d = scaleDomain([10, 10, 10], "log");
		for (const v of [10, 0, -1]) {
			const w = barPercent(v, d, "log");
			expect(finite(w)).toBe(true);
			expect(w).toBeGreaterThanOrEqual(0);
			expect(w).toBeLessThanOrEqual(100);
		}
	});

	test("linear with all zeros gives 0% and no division by zero", () => {
		const d = scaleDomain([0, 0, 0], "linear");
		expect(barPercent(0, d, "linear")).toBe(0);
		expect(finite(barPercent(0, d, "linear"))).toBe(true);
	});

	test("never leaves 0..100 and never returns NaN for odd inputs", () => {
		const d = { min: 0, max: 100 };
		expect(barPercent(Number.NaN, d, "linear")).toBe(0);
		expect(barPercent(Number.POSITIVE_INFINITY, d, "linear")).toBe(0);
		expect(barPercent(-20, d, "linear")).toBe(0);
		expect(barPercent(250, d, "linear")).toBe(100);
	});
});
