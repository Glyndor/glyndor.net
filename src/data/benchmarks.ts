// Real numbers pulled from docs/benchmarks.md in each product's own repo --
// median over 10 measured iterations. Never invented, never rounded past
// what the source publishes. A product with no published benchmark suite
// simply has no entry here.
export interface BenchmarkSeries {
	name: string;
	values: number[];
}

export interface BenchmarkChart {
	unit: string;
	scale: "linear" | "log";
	categories: string[];
	series: [BenchmarkSeries, BenchmarkSeries, BenchmarkSeries];
}

export interface ProductBenchmarks {
	memory: BenchmarkChart;
	time: BenchmarkChart;
}

// Source: https://github.com/Glyndor/podup/blob/main/docs/benchmarks.md
// podup 5.10.8 vs. docker-compose 5.5.1 vs. podman-compose 1.6.0, Podman 5.7.0,
// run 2026-09-29, the same-engine tables of that run.
const podupCategories = [
	"single · up",
	"scale · up",
	"network-ipam · up",
	"volume-heavy · up",
	"many-services · up",
	"wide-level · up",
	"build",
	"running-ops · ps",
];

export const benchmarks: Record<string, ProductBenchmarks> = {
	podup: {
		memory: {
			unit: "MiB",
			scale: "linear",
			categories: podupCategories,
			series: [
				{ name: "podup", values: [6.0, 6.1, 6.0, 6.1, 6.3, 6.9, 6.0, 5.5] },
				{
					name: "docker-compose",
					values: [29.7, 30.0, 30.1, 30.3, 31.5, 34.6, 61.1, 29.3],
				},
				{
					name: "podman-compose",
					values: [52.5, 52.9, 52.5, 52.4, 53.2, 53.5, 65.6, 49.2],
				},
			],
		},
		time: {
			unit: "ms",
			scale: "log",
			categories: podupCategories,
			series: [
				{ name: "podup", values: [92.4, 197, 110.4, 105, 393, 1132, 285, 7.9] },
				{
					name: "docker-compose",
					values: [118.4, 385, 186, 159, 899, 2971, 1469, 29.3],
				},
				{
					name: "podman-compose",
					values: [417.4, 1085, 595.3, 920.9, 2259, 7319, 368, 120.9],
				},
			],
		},
	},
};
