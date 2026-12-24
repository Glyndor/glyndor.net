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

// Total functions: whatever the input, the result is a finite number in 0..100.
describe("barPercent is total", () => {
	test("a log domain with min 0 has no position for any value: empty bar", () => {
		expect(barPercent(10, { min: 0, max: 100 }, "log")).toBe(0);
	});

	test("a degenerate domain gives an empty bar", () => {
		for (const scale of ["linear", "log"] as const) {
			expect(barPercent(10, { min: 5, max: 5 }, scale)).toBe(0);
			expect(barPercent(10, { min: Number.NaN, max: 10 }, scale)).toBe(0);
			expect(barPercent(10, { min: 1, max: Number.POSITIVE_INFINITY }, scale)).toBe(0);
		}
	});

	test("a domain at the top of the float range never overflows to NaN", () => {
		const d = { min: -Number.MAX_VALUE, max: Number.MAX_VALUE };
		const w = barPercent(Number.MAX_VALUE, d, "linear");
		expect(Number.isFinite(w)).toBe(true);
		expect(w).toBeGreaterThanOrEqual(0);
		expect(w).toBeLessThanOrEqual(100);
	});
});

describe("scaleDomain is total", () => {
	test("a huge linear maximum caps the axis at Number.MAX_VALUE", () => {
		const d = scaleDomain([Number.MAX_VALUE], "linear");
		expect(Number.isFinite(d.max)).toBe(true);
		expect(d.max).toBeGreaterThan(d.min);
		// The largest value sits at the top of the axis: a full bar.
		expect(barPercent(Number.MAX_VALUE, d, "linear")).toBe(100);
	});

	test("a huge log value keeps a finite axis with max above min", () => {
		const d = scaleDomain([1e308], "log");
		expect(Number.isFinite(d.max)).toBe(true);
		expect(d.max).toBeGreaterThan(d.min);
		// The largest value sits at the top of its axis: a full bar.
		expect(barPercent(1e308, d, "log")).toBe(100);
		expect(barPercent(Number.MAX_VALUE, d, "log")).toBe(100);
	});

	test("non-finite values are ignored, as non-positive ones are on a log scale", () => {
		expect(scaleDomain([Number.NaN, 3, Number.POSITIVE_INFINITY, 40], "linear")).toEqual({
			min: 0,
			max: 40,
		});
		expect(scaleDomain([Number.NaN, 3, Number.POSITIVE_INFINITY, 40], "log")).toEqual({
			min: 1,
			max: 100,
		});
	});
});

describe("property: finite bars within 0..100 for any input", () => {
	// Deterministic generator (mulberry32): the same run every time.
	function generator(seed: number) {
		let a = seed >>> 0;
		return () => {
			a = (a + 0x6d2b79f5) >>> 0;
			let t = a;
			t = Math.imul(t ^ (t >>> 15), t | 1);
			t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
			return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
		};
	}
	const special = [
		0,
		-0,
		-1,
		5e-324,
		1e-300,
		0.5,
		3,
		40,
		1e6,
		1e300,
		1e308,
		Number.MAX_VALUE,
		-Number.MAX_VALUE,
		Number.NaN,
		Number.POSITIVE_INFINITY,
		Number.NEGATIVE_INFINITY,
	];

	test("barPercent stays finite in 0..100 for random values and domains", () => {
		const rand = generator(20261224);
		const pick = () => {
			const r = rand();
			if (r < 0.2) return special[Math.floor(rand() * special.length)];
			return (rand() < 0.5 ? -1 : 1) * 10 ** (rand() * 600 - 300);
		};
		for (let i = 0; i < 400; i++) {
			const scale = rand() < 0.5 ? "linear" : "log";
			const domain = { min: pick(), max: pick() };
			const value = pick();
			const w = barPercent(value, domain, scale);
			expect(Number.isFinite(w)).toBe(true);
			expect(w).toBeGreaterThanOrEqual(0);
			expect(w).toBeLessThanOrEqual(100);
		}
	});

	test("scaleDomain gives a finite, increasing axis for random value sets", () => {
		const rand = generator(7);
		for (let i = 0; i < 300; i++) {
			const n = 1 + Math.floor(rand() * 6);
			const values = Array.from({ length: n }, () =>
				rand() < 0.2
					? special[Math.floor(rand() * special.length)]
					: (rand() < 0.5 ? -1 : 1) * 10 ** (rand() * 600 - 300),
			);
			for (const scale of ["linear", "log"] as const) {
				const d = scaleDomain(values, scale);
				expect(Number.isFinite(d.min) && Number.isFinite(d.max)).toBe(true);
				expect(d.max).toBeGreaterThan(d.min);
				const w = barPercent(Math.max(...values.filter(Number.isFinite), 0), d, scale);
				expect(Number.isFinite(w)).toBe(true);
			}
		}
	});
});
