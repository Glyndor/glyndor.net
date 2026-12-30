// The install page: /install. Commands, fingerprints and repositories are in src/data/channels.ts.
export const install = {
	title: "Install Glyndor software",
	lead: "Choose a program, then copy the command for your system.",
	channelsTitle: "The five channels",
	program: {
		legend: "Program",
		notServed: "{channel} does not serve {program}.",
		leads: {
			podup: "Commands that install podup. It needs Podman 6.2.0 or newer, not Podman 5.",
			podman: "Commands that install Podman.",
			epistle: "Commands that install epistle.",
		},
	},
	labels: {
		details: "Details",
		packages: "What it serves",
		updates: "Updates",
		check: "Check the signature",
		fingerprint: "Key fingerprint",
		repository: "Repository",
	},
	channels: {
		apt: {
			systems: "Debian 13, Ubuntu 24.04 and 26.04; amd64 and arm64.",
			notes: "Debian 12 and Ubuntu 22.04 are refused: their glibc is older than the packages need.",
			packages:
				"podup, podman and epistle. Installing podup also installs the Podman it needs.",
			updates:
				"apt keeps the packages current. The keyring package also installs glyndor-upgrade.timer, which runs daily and upgrades only this archive's packages. To turn it off, run sudo systemctl disable --now glyndor-upgrade.timer; the choice survives upgrades.",
			check: "The installer compares the archive key with the fingerprint below before it trusts the key. To check it yourself, run both blocks; the fingerprint must match exactly. Do not install the keyring package with apt: run the install command, which sets up the upgrade timer.",
		},
		rpm: {
			systems:
				"Fedora, RHEL family, Amazon Linux, openSUSE; x86_64 (aarch64 built, not tested).",
			notes: "Tested: Fedora 44 and 45, AlmaLinux 9 and 10, Rocky Linux 9, CentOS Stream 9 and 10, Oracle Linux 9, Amazon Linux 2023, openSUSE Leap 16.1 and Tumbleweed. RHEL 9 and 10 use the same repositories but are not tested.",
			packages: "podup, podman and epistle.",
			updates:
				"On Fedora, RHEL and Amazon Linux: sudo dnf upgrade --refresh podup podman epistle. On openSUSE: sudo zypper refresh glyndor, then sudo zypper update podup podman epistle. Name only the programs you installed.",
			check: "The script checks the key's fingerprint before it imports anything. To check it yourself, download the key and compare its fingerprint with the one below.",
		},
		pacman: {
			systems: "Arch Linux; x86_64 only.",
			notes: "Arch has no official aarch64 port, so nothing is built for it.",
			packages:
				"podman, podman-docker, podup and epistle. helmly-agent, helmly and epistle-panel follow when they publish a package.",
			updates:
				"Upgrade with sudo pacman -Syu. The repository replaces Arch's netavark and aardvark-dns, and that replacement needs a full upgrade: a partial one (pacman -Sy with one package) fails on a host with Arch's Podman.",
			check: "The script adds the repository key to pacman's keyring. To check it yourself, compare the fingerprint below before you trust the key. The only signature pacman checks on your machine is the Ed25519 one: pacman cannot check a post-quantum signature yet. The script comes from the same storage as the packages, so read it first, or do the steps by hand.",
		},
		homebrew: {
			systems: "macOS and Linux; x86_64 and arm64.",
			notes: "On macOS, start a podman machine first. On Linux, install Podman separately.",
			packages: "podup only.",
			updates:
				"brew upgrade brings new releases. The tap checks every hour, so a release is usually served within a few hours.",
			check: "The formula's checksum comes from a SHA256SUMS file that the tap verified against the organisation's Ed25519 release key, not from the release asset. To check a version, compare the sha256 values in Formula/podup.rb with the SHA256SUMS file of that podup release. The tap's README publishes no fingerprint for that key.",
		},
		scoop: {
			systems: "Windows; x86_64 and arm64.",
			notes: "Start a podman machine first. The Windows binary is not Authenticode-signed, and Smart App Control has been reported to block it.",
			packages: "podup only.",
			updates:
				"Run scoop update, then scoop update podup. Alone, scoop update podup can report your current version as the latest until Scoop refreshes the bucket, which it does every hour.",
			check: "As with the Homebrew tap, the hash comes from a SHA256SUMS file verified against the Ed25519 release key. To check a version, compare the hash values in bucket/podup.json with the SHA256SUMS file of that podup release.",
		},
	},
	withoutScript: {
		text: "The apt, rpm and pacman commands run a script from Glyndor's server; Homebrew and Scoop run none. To do the steps yourself, read the channel's README:",
		linkHint: "manual steps",
	},
};
