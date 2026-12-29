import { describe, expect, test } from "bun:test";
import versions from "@/data/versions.json";
import { getVersion } from ".";

describe("displayed versions", () => {
	test("leaves out the packaging revision", () => {
		expect(versions["Glyndor/podman"]).toContain("+r");
		expect(getVersion("Glyndor/podman")).toBe(versions["Glyndor/podman"].split("+r")[0]);
	});

	test("leaves out the lane prefix", () => {
		expect(getVersion("Glyndor/helmly")).toBe(`v${versions["Glyndor/helmly"].split("@")[1]}`);
	});

	test("shows a plain tag as it is and nothing for an unknown repository", () => {
		expect(getVersion("Glyndor/podup")).toBe(versions["Glyndor/podup"]);
		expect(getVersion("Glyndor/unknown")).toBeNull();
	});
});
