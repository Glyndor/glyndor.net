import type { Locale } from "@/lib/i18n";

// Real, verified install commands per product — never a placeholder or a
// guessed channel. A product with no working public install path (early
// dev, pending rename, no store listing yet) simply has no entry here.
export type InstallOS = "linux" | "macos" | "windows" | "go";

// Text that is the same in every language, or spelled out for each locale.
export type Localized = string | Record<Locale, string>;

// Key of a note in the dictionaries' installNotes, shown under the command.
export type InstallNoteKey = "pacmanUpgrade";

export interface InstallMethod {
	label: Localized;
	os: InstallOS;
	// Human-readable target, since the package-manager name alone doesn't
	// tell a reader which OS/distro it's for (e.g. "apt" -> Ubuntu/Debian).
	platform: Localized;
	command: string;
	noteKey?: InstallNoteKey;
}

// An install method with its text already chosen for one locale.
export interface ResolvedInstallMethod {
	label: string;
	os: InstallOS;
	platform: string;
	command: string;
	note?: string;
}

export const installMethods: Record<string, InstallMethod[]> = {
	podman: [
		{
			label: "apt",
			os: "linux",
			platform: "Debian 13 / Ubuntu 24.04, 26.04",
			command: "curl -fsSL https://apt.glyndor.net/install/podman | sudo sh",
		},
		{
			label: "dnf / zypper",
			os: "linux",
			platform: "Fedora / AlmaLinux, Rocky, CentOS Stream / Amazon Linux 2023 / openSUSE",
			command: "curl -fsSL https://rpm.glyndor.net/install/podman | sudo sh",
		},
		{
			label: "pacman",
			os: "linux",
			platform: "Arch Linux",
			command:
				"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podman | sudo sh",
			noteKey: "pacmanUpgrade",
		},
	],
	podup: [
		{
			label: "apt",
			os: "linux",
			platform: "Debian 13 / Ubuntu 24.04, 26.04",
			command: "curl -fsSL https://apt.glyndor.net/install/podup | sudo sh",
		},
		{
			label: "dnf / zypper",
			os: "linux",
			platform: "Fedora / AlmaLinux, Rocky, CentOS Stream / Amazon Linux 2023 / openSUSE",
			command: "curl -fsSL https://rpm.glyndor.net/install/podup | sudo sh",
		},
		{
			label: "pacman",
			os: "linux",
			platform: "Arch Linux",
			command:
				"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podup | sudo sh",
			noteKey: "pacmanUpgrade",
		},
		{
			label: "brew",
			os: "macos",
			platform: "macOS",
			command: "brew install glyndor/tap/podup",
		},
		{
			label: "scoop",
			os: "windows",
			platform: "Windows",
			command:
				"scoop install git\nscoop bucket add glyndor https://github.com/Glyndor/scoop-bucket\nscoop install podup",
		},
	],
	helmly: [
		{
			label: { en: "install script", es: "script de instalación" },
			os: "linux",
			platform: "Linux",
			command:
				"git clone https://github.com/Glyndor/helmly.git\ncd helmly && sudo bash install.sh",
		},
	],
	epistle: [
		{
			label: "apt",
			os: "linux",
			platform: "Debian 13 / Ubuntu 24.04, 26.04",
			command: "curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh",
		},
		{
			label: "dnf / zypper",
			os: "linux",
			platform: "Fedora / AlmaLinux, Rocky, CentOS Stream / Amazon Linux 2023 / openSUSE",
			command: "curl -fsSL https://rpm.glyndor.net/install/epistle | sudo sh",
		},
		{
			label: "pacman",
			os: "linux",
			platform: "Arch Linux",
			command:
				"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/epistle | sudo sh",
			noteKey: "pacmanUpgrade",
		},
	],
	authcore: [
		{
			label: "go get",
			os: "go",
			platform: { en: "Any OS with Go", es: "Cualquier SO con Go" },
			command: "go get github.com/Glyndor/authcore",
		},
	],
};
