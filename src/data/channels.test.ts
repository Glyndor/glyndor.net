import { describe, expect, test } from "bun:test";
import { getDictionary, locales } from "@/lib/i18n";
import { channelIds, channels, commandFor, manualSteps, programIds, servedBy } from "./channels";

const anchors = ["apt", "rpm", "pacman", "homebrew", "scoop"];

describe("install channels", () => {
	test("the five anchors, in the same order in every language", () => {
		expect(channelIds).toEqual(anchors as typeof channelIds);
		expect(channels.map((channel) => channel.id)).toEqual(anchors as typeof channelIds);
		for (const locale of locales) {
			const names = Object.keys(getDictionary(locale).install.channels);
			expect(names.sort()).toEqual([...anchors].sort());
			const leads = Object.keys(getDictionary(locale).install.program.leads);
			expect(leads).toEqual([...programIds]);
		}
	});

	test("every channel has a command for each program it serves, and none otherwise", () => {
		for (const channel of channels) {
			for (const program of programIds) {
				const command = commandFor(channel.id, program);
				expect(command !== undefined).toBe(servedBy[channel.id].includes(program));
			}
			expect(channel.repository).toMatch(/^https:\/\/github\.com\/Glyndor\//);
		}
	});

	test("the commands match the READMEs", () => {
		expect(commandFor("apt", "podup")).toBe(
			"curl -fsSL https://apt.glyndor.net/install/podup | sudo sh",
		);
		expect(commandFor("apt", "epistle")).toBe(
			"curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh",
		);
		expect(commandFor("rpm", "podman")).toBe(
			"curl -fsSL https://rpm.glyndor.net/install/podman | sudo sh",
		);
		expect(commandFor("pacman", "podman")).toBe(
			"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podman | sudo sh",
		);
		expect(commandFor("homebrew", "podup")).toBe("brew install glyndor/tap/podup");
		expect(commandFor("homebrew", "podman")).toBeUndefined();
		expect(commandFor("scoop", "podup")).toContain(
			"scoop bucket add glyndor https://github.com/Glyndor/scoop-bucket",
		);
	});

	test("the published fingerprints have the printed shape", () => {
		// The READMEs print the apt key with two spaces in its middle, the others with one.
		const fingerprint = /^[0-9A-F]{4}( {1,2}[0-9A-F]{4}){9}$/;
		const withKey = channels.filter((channel) => channel.fingerprint !== undefined);
		expect(withKey.map((channel) => channel.id)).toEqual(["apt", "rpm", "pacman"]);
		for (const channel of withKey) expect(channel.fingerprint).toMatch(fingerprint);
	});

	test("every program and channel gives exactly this command", () => {
		const apt = (program: string) =>
			`curl -fsSL https://apt.glyndor.net/install/${program} | sudo sh`;
		const scoop =
			"scoop install git\nscoop bucket add glyndor https://github.com/Glyndor/scoop-bucket\nscoop install podup";
		const table = {
			podup: [
				apt("podup"),
				"curl -fsSL https://rpm.glyndor.net/install/podup | sudo sh",
				"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podup | sudo sh",
				"brew install glyndor/tap/podup",
				scoop,
			],
			podman: [
				"curl -fsSL https://apt.glyndor.net/install/podman | sudo sh",
				"curl -fsSL https://rpm.glyndor.net/install/podman | sudo sh",
				"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podman | sudo sh",
				undefined,
				undefined,
			],
			epistle: [
				"curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh",
				"curl -fsSL https://rpm.glyndor.net/install/epistle | sudo sh",
				"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/epistle | sudo sh",
				undefined,
				undefined,
			],
		} as const;
		for (const program of programIds) {
			expect(channelIds.map((id) => commandFor(id, program))).toEqual([...table[program]]);
		}
	});

	test("the fingerprints are the ones the READMEs print", () => {
		expect(channels.map((channel) => channel.fingerprint)).toEqual([
			"9ADF 04EA 8C31 39CD B673  03CF A670 5C2E A153 F3D6",
			"EFB7 86FD 546F 1A15 0BC0 DB86 8449 E54C 746C 11D5",
			"4C48 E135 D4C0 454F 2399 CB3A 0707 655C 657A F921",
			undefined,
			undefined,
		]);
	});

	test("the signature checks of each channel", () => {
		expect(channels.map((channel) => channel.checks.length)).toEqual([2, 1, 1, 0, 0]);
		expect(channels[0].checks[1]).toContain("--verify glyndor-archive-keyring.deb.asc");
	});

	test("every channel links its manual steps", () => {
		for (const id of anchors as (keyof typeof manualSteps)[]) {
			expect(manualSteps[id]).toMatch(/^https:\/\/github\.com\/Glyndor\//);
		}
	});
});
