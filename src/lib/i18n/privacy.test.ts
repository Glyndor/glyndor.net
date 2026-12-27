import { describe, expect, test } from "bun:test";
import { beaconEndpoint, beaconUrl } from "../analytics";
import { getDictionary, locales, privacyUpdated } from ".";

const pageSources = {
	en: "../../pages/privacy/index.astro",
	es: "../../pages/es/privacidad/index.astro",
} as const;

// The day written as visible text, in the form each locale shows it.
const visibleDate: Record<(typeof locales)[number], string> = {
	en: privacyUpdated,
	es: new Intl.DateTimeFormat("es", { dateStyle: "long", timeZone: "UTC" }).format(
		new Date(`${privacyUpdated}T00:00:00Z`),
	),
};

// The hosts come from the analytics constants, so the text cannot name a host
// that the site does not load or send to.
const beaconHost = new URL(beaconUrl).host;
const endpointHost = new URL(beaconEndpoint).host;

describe("privacy page names the real analytics hosts", () => {
	for (const locale of locales) {
		test(`${locale}: the measurement section names the beacon and endpoint hosts`, () => {
			const text = getDictionary(locale).privacy.sections.measure.body.join(" ");
			expect(text).toContain(beaconHost);
			expect(text).toContain(endpointHost);
		});
	}
});

describe("privacy page dates", () => {
	for (const locale of locales) {
		test(`${locale}: the visible date is the day of privacyUpdated`, () => {
			expect(getDictionary(locale).privacy.updatedDate).toBe(visibleDate[locale]);
		});

		test(`${locale}: the page writes privacyUpdated as its datetime`, async () => {
			const source = await Bun.file(new URL(pageSources[locale], import.meta.url)).text();
			expect(source).toContain("datetime={privacyUpdated}");
		});
	}
});
