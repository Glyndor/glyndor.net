// Where a benchmark bar sits on its chart's scale. Pure: no DOM, no site data.

export type ChartScale = "linear" | "log";

export interface ScaleDomain {
	min: number;
	max: number;
}

// The chart's own domain, with the same ticks the chart has always drawn for
// real data. Only positive values can sit on a log axis, so on a log scale the
// domain ignores zeros and negatives; a chart with none gets a 1..10 axis.
export function scaleDomain(values: readonly number[], scale: ChartScale): ScaleDomain {
	const finite = values.filter((v) => Number.isFinite(v));
	if (scale === "log") {
		const positive = finite.filter((v) => v > 0);
		if (positive.length === 0) return { min: 1, max: 10 };
		const min = 10 ** Math.floor(Math.log10(Math.min(...positive)));
		let max = 10 ** Math.ceil(Math.log10(Math.max(...positive)));
		// All values equal to a power of ten: keep a non-empty axis.
		if (max <= min) max = min * 10;
		return { min, max };
	}
	const top = finite.length > 0 ? Math.max(...finite) : 0;
	// No positive value at all: a unit axis, so every bar is 0% wide.
	if (top <= 0) return { min: 0, max: 1 };
	const tick = 10 ** Math.floor(Math.log10(top / 4));
	return { min: 0, max: Math.ceil(top / 4 / tick) * tick * 4 };
}

// Width of a bar, in percent of the track, never NaN, Infinity or negative.
// A zero or negative value on a log scale has no position on the axis (log10
// of zero is -Infinity), so its bar is empty; the table still shows the value.
// A degenerate axis (no span) gives an empty bar rather than a division by zero.
export function barPercent(value: number, domain: ScaleDomain, scale: ChartScale): number {
	if (!Number.isFinite(value)) return 0;
	let percent: number;
	if (scale === "log") {
		if (value <= 0) return 0;
		const span = Math.log10(domain.max) - Math.log10(domain.min);
		if (!(span > 0)) return 0;
		percent = ((Math.log10(value) - Math.log10(domain.min)) / span) * 100;
	} else {
		const span = domain.max - domain.min;
		if (!(span > 0)) return 0;
		percent = ((value - domain.min) / span) * 100;
	}
	return Math.min(100, Math.max(0, percent));
}
