// Real, verified install commands per product — never a placeholder or a
// guessed channel. A product with no working public install path (early
// dev, pending rename, no store listing yet) simply has no entry here.
export type InstallOS = "linux" | "macos" | "windows" | "go";

export interface InstallMethod {
	label: string;
	os: InstallOS;
	// Human-readable target, since the package-manager name alone doesn't
	// tell a reader which OS/distro it's for (e.g. "apt" -> Ubuntu/Debian).
	platform: string;
	command: string;
}

export const installMethods: Record<string, InstallMethod[]> = {
	podup: [
		{
			label: "apt",
			os: "linux",
			platform: "Ubuntu / Debian",
			command: "curl -fsSL https://apt.glyndor.net/install/podup | sudo sh",
		},
		{
			label: "dnf / zypper",
			os: "linux",
			platform: "Fedora / RHEL / openSUSE",
			command: "curl -fsSL https://rpm.glyndor.net/install/podup | sudo sh",
		},
		{
			label: "pacman",
			os: "linux",
			platform: "Arch Linux",
			command:
				"curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podup | sudo sh",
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
				"scoop bucket add glyndor https://github.com/Glyndor/scoop-bucket\nscoop install podup",
		},
	],
	helmly: [
		{
			label: "install script",
			os: "linux",
			platform: "Linux",
			command:
				"curl -fsSL https://raw.githubusercontent.com/Glyndor/helmly/main/install.sh | sudo bash",
		},
	],
	epistle: [
		{
			label: "apt",
			os: "linux",
			platform: "Ubuntu / Debian",
			command: "curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh",
		},
	],
	authcore: [
		{
			label: "go get",
			os: "go",
			platform: "Any OS with Go",
			command: "go get github.com/Glyndor/authcore",
		},
	],
};
