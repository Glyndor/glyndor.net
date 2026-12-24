// Where a benchmark bar sits on its chart's scale. Pure: no DOM, no site data.
// Both functions are total: whatever the inputs, they return finite numbers,
// and every bar width is within 0..100.

export type ChartScale = "linear" | "log";

export interface ScaleDomain {
	min: number;
	max: number;
}

// Smallest positive float: the floor of any log-axis bound (10 ** -324 underflows to 0).
const SMALLEST = Number.MIN_VALUE;

// The chart's own domain, with the same ticks the chart has always drawn for
// real data. Only finite values count, and on a log scale only positive ones
// (as zeros and negatives have no position there). With no usable value the
// domain is a fixed unit axis: 1..10 on log, 0..1 on linear.
//
// The result is always finite with max > min. Bounds that would overflow are
// capped at Number.MAX_VALUE, so the largest value of such a chart sits at the
// top of its axis. The work is constant: no loop, so no worst case to bound.
export function scaleDomain(values: readonly number[], scale: ChartScale): ScaleDomain {
	const finite = values.filter((v) => Number.isFinite(v));
	if (scale === "log") {
		const positive = finite.filter((v) => v > 0);
		if (positive.length === 0) return { min: 1, max: 10 };
		const low = Math.min(...positive);
		const high = Math.max(...positive);
		let min = Math.max(10 ** Math.floor(Math.log10(low)), SMALLEST);
		let max = Math.min(Number.MAX_VALUE, 10 ** Math.ceil(Math.log10(high)));
		// Powers of ten are not exact in floats: keep every value inside the axis.
		if (min > low) min = Math.max(min / 10, SMALLEST);
		if (max < high) max = Math.min(Number.MAX_VALUE, max * 10);
		if (max <= min) {
			// All values equal to one power of ten: one decade of axis above it,
			// or, when that overflows, one decade below the cap.
			const up = Math.min(Number.MAX_VALUE, min * 10);
			if (up > min) {
				max = up;
			} else {
				max = Number.MAX_VALUE;
				min = Number.MAX_VALUE / 10;
			}
		}
		return { min, max };
	}
	const top = finite.length > 0 ? Math.max(...finite) : 0;
	// No positive value at all: a unit axis, so every bar is 0% wide.
	if (!(top > 0)) return { min: 0, max: 1 };
	// Ticks are a power of ten; the quarter keeps top/4 finite and above zero.
	const quarter = Math.max(top / 4, SMALLEST);
	const tick = Math.max(10 ** Math.floor(Math.log10(quarter)), SMALLEST);
	const max = Math.min(Number.MAX_VALUE, Math.ceil(quarter / tick) * tick * 4);
	return { min: 0, max: max > 0 && Number.isFinite(max) ? max : Number.MAX_VALUE };
}

// Width of a bar, in percent of the track, always a finite number in 0..100.
// Degenerate cases each draw an empty bar (0%):
// - a non-finite value, or a domain bound that is not finite;
// - a domain with no span (min >= max);
// - on a log scale, a value or a domain minimum that is zero or negative
//   (log10 has no position for them: log10(0) is -Infinity).
// The last step checks the result itself, not only the inputs.
export function barPercent(value: number, domain: ScaleDomain, scale: ChartScale): number {
	const { min, max } = domain;
	if (!Number.isFinite(value) || !Number.isFinite(min) || !Number.isFinite(max)) return 0;
	if (!(max > min)) return 0;
	let percent: number;
	if (scale === "log") {
		if (value <= 0 || min <= 0) return 0;
		const span = Math.log10(max) - Math.log10(min);
		if (!(span > 0)) return 0;
		percent = ((Math.log10(value) - Math.log10(min)) / span) * 100;
	} else {
		const span = max - min;
		if (Number.isFinite(span)) {
			if (!(span > 0)) return 0;
			percent = ((value - min) / span) * 100;
		} else {
			// The span overflows (bounds of opposite huge sign): halve first.
			const halfSpan = max / 2 - min / 2;
			if (!(halfSpan > 0) || !Number.isFinite(halfSpan)) return 0;
			percent = ((value / 2 - min / 2) / halfSpan) * 100;
		}
	}
	if (!Number.isFinite(percent)) return 0;
	return Math.min(100, Math.max(0, percent));
}
