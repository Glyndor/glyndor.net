// The five channels the install page describes. Every command, fingerprint and
// repository URL here is copied from the channel's README on origin/main (podman
// is read from podman-deb, origin/develop). The text around them lives in
// src/lib/i18n, once per language; these facts are the same in both.
export const channelIds = ["apt", "rpm", "pacman", "homebrew", "scoop"] as const;
export type ChannelId = (typeof channelIds)[number];

// The programs the install page offers. Which channel serves which one comes from
// what each public address answers: apt, rpm and pacman each have an installer
// for all three; the Homebrew tap and the Scoop bucket carry podup only.
export const programIds = ["podup", "podman", "epistle"] as const;
export type ProgramId = (typeof programIds)[number];

export const servedBy: Record<ChannelId, readonly ProgramId[]> = {
	apt: ["podup", "podman", "epistle"],
	rpm: ["podup", "podman", "epistle"],
	pacman: ["podup", "podman", "epistle"],
	homebrew: ["podup"],
	scoop: ["podup"],
};

const commands: Record<ChannelId, (program: ProgramId) => string> = {
	apt: (program) => `curl -fsSL https://apt.glyndor.net/install/${program} | sudo sh`,
	rpm: (program) => `curl -fsSL https://rpm.glyndor.net/install/${program} | sudo sh`,
	pacman: (program) =>
		`curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/${program} | sudo sh`,
	homebrew: () => "brew install glyndor/tap/podup",
	scoop: () =>
		"scoop install git\nscoop bucket add glyndor https://github.com/Glyndor/scoop-bucket\nscoop install podup",
};

// The install command of a channel for one program, or undefined when the channel does not serve it.
export function commandFor(channel: ChannelId, program: ProgramId): string | undefined {
	return servedBy[channel].includes(program) ? commands[channel](program) : undefined;
}

export interface Channel {
	id: ChannelId;
	// Name of the package manager or the tool, as the reader meets it.
	label: string;
	repository: string;
	// Commands that check the signature, verbatim from the README. Empty when
	// the README publishes no key to compare against.
	checks: string[];
	// The fingerprint the README publishes, copied exactly as printed there.
	fingerprint?: string;
}

export const channels: Channel[] = [
	{
		id: "apt",
		label: "apt",
		repository: "https://github.com/Glyndor/apt",
		checks: [
			`curl -fsSLO --proto '=https' --proto-redir '=https' --max-filesize 8388608 https://apt.glyndor.net/glyndor-archive-keyring.deb
curl -fsSLO --proto '=https' --proto-redir '=https' --max-filesize 65536 https://apt.glyndor.net/glyndor-archive-keyring.deb.asc
dpkg-deb --fsys-tarfile glyndor-archive-keyring.deb | tar -t -v --numeric-owner |
  awk '$3 !~ /^[0-9]+$/ { bad = 1 } { total += $3 } END { exit (bad || total > 8 * 1024 * 1024) }'
dpkg-deb -x glyndor-archive-keyring.deb keyring-check
gpg --show-keys --fingerprint keyring-check/usr/share/keyrings/glyndor.gpg`,
			`GNUPGHOME="$(mktemp -d)" gpg --no-default-keyring \\
  --keyring "$PWD/keyring-check/usr/share/keyrings/glyndor.gpg" \\
  --verify glyndor-archive-keyring.deb.asc glyndor-archive-keyring.deb`,
		],
		fingerprint: "9ADF 04EA 8C31 39CD B673  03CF A670 5C2E A153 F3D6",
	},
	{
		id: "rpm",
		label: "rpm",
		repository: "https://github.com/Glyndor/rpm",
		checks: [
			`curl -fsSL https://rpm.glyndor.net/glyndor-rpm-key.asc -o glyndor-rpm-key.asc
gpg --show-keys --with-fingerprint glyndor-rpm-key.asc`,
		],
		fingerprint: "EFB7 86FD 546F 1A15 0BC0 DB86 8449 E54C 746C 11D5",
	},
	{
		id: "pacman",
		label: "pacman",
		repository: "https://github.com/Glyndor/pacman",
		checks: [
			`curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/glyndor-pacman-key.asc -o glyndor-pacman-key.asc
gpg --show-keys --with-fingerprint glyndor-pacman-key.asc`,
		],
		fingerprint: "4C48 E135 D4C0 454F 2399 CB3A 0707 655C 657A F921",
	},
	{
		id: "homebrew",
		label: "Homebrew",
		repository: "https://github.com/Glyndor/homebrew-tap",
		checks: [],
	},
	{
		id: "scoop",
		label: "Scoop",
		repository: "https://github.com/Glyndor/scoop-bucket",
		checks: [],
	},
];

// The manual steps of each channel, for readers who will not run a script.
// Homebrew and Scoop have no script: their install line is the whole path.
export const manualSteps: Record<ChannelId, string> = {
	apt: "https://github.com/Glyndor/apt#verify-the-signing-key",
	rpm: "https://github.com/Glyndor/rpm#manual-install",
	pacman: "https://github.com/Glyndor/pacman#install",
	homebrew: "https://github.com/Glyndor/homebrew-tap#install",
	scoop: "https://github.com/Glyndor/scoop-bucket#install",
};
