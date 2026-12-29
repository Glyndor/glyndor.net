// The page on how the projects connect: /architecture.
export const architecture = {
	title: "How it fits together",
	lead: "What talks to what on a server that runs Glyndor, how each side proves who it is, and what happens when something does not match.",
	connections: {
		title: "The connections",
		// Said by a screen reader in place of the arrow.
		to: "to",
		nodes: { application: "your application", database: "its database", server: "the server" },
		groups: { mail: "Containers and mail", servers: "Servers", alone: "On its own" },
		podupPodman:
			"Asks it to create networks, secrets and containers, through a local socket. It does not accept a remote address.",
		epistlePodup:
			"Uses podup to start the mail server, the database and the virus scanner, as a user that is not root.",
		epistleDatabase:
			"Through a socket on the same machine. The database has no network, so nobody else can reach it.",
		panelEpistle:
			"Through the API, inside the same machine, with a key made only for the panel. With no key, or a wrong one, the API answers 401.",
		applicationEpistle:
			"Through the API, with a key that you limit to sending, to one domain or to some addresses. Put HTTPS in front of it.",
		helmlyAgent:
			"Through a WireGuard tunnel, with a certificate on each side and a signature on every order. An order that is repeated, for another server, or older than 30 seconds is refused.",
		agentServer:
			"Changes the firewall, the tunnels and the containers. It checks each compose file before it runs it.",
		authcore: "It lives inside your Go program and connects to nothing by itself.",
	},
	layers: {
		title: "What stops what",
		text: "From the outside in. The last column says whether you get it from the start or have to turn it on.",
		columns: {
			layer: "Layer",
			stops: "What it stops",
			who: "Who does it",
			start: "From the start",
		},
		rows: [
			{
				layer: "Signed packages",
				stops: "A package that somebody changed on the way",
				who: "apt, rpm and pacman repositories",
				start: "Yes",
			},
			{
				layer: "No root",
				stops: "Someone who escapes a container taking over the machine",
				who: "podup, epistle",
				start: "Yes, if you run podup with a normal user",
			},
			{
				layer: "Fewer privileges",
				stops: "A process that changes its own files or takes every resource",
				who: "epistle; podup with its hardened profile",
				start: "epistle yes, podup when you ask",
			},
			{
				layer: "No network",
				stops: "A connection to the database from anywhere else",
				who: "epistle",
				start: "Yes",
			},
			{
				layer: "A list of destinations",
				stops: "A service that sends data where it should not",
				who: "podup",
				start: "You turn it on",
			},
			{
				layer: "A filter at the door",
				stops: "Requests that break your rules",
				who: "podup",
				start: "You turn it on",
			},
			{
				layer: "Secrets apart",
				stops: "A password that anyone can read in a file or a variable",
				who: "podup, epistle",
				start: "Yes in epistle; in podup, when you declare them as secrets",
			},
			{
				layer: "Encrypted mail on disk",
				stops: "Somebody who takes the disk",
				who: "epistle",
				start: "You turn it on",
			},
		],
	},
	steps: {
		title: "Step by step",
		mail: {
			title: "From an empty server to your own mail.",
			note: "On Debian 13 or Ubuntu 24.04 and 26.04, with a domain of yours. Your provider has to leave ports 25, 465, 587, 993 and 995 open.",
			items: [
				{
					label: "Install.",
					commands: ["curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh"],
				},
				{ label: "Answer a few questions.", commands: ["sudo epistle init"] },
				{ label: "Start it.", commands: ["sudo epistle stack up"] },
				{
					label: "Create an account.",
					commands: ["sudo epistle account add alice --address alice@example.org"],
				},
				{
					label: "See which DNS records to publish.",
					commands: ["sudo epistle dns-records"],
				},
				{ label: "Check them.", commands: ["sudo epistle verify-dns"] },
			],
		},
		service: {
			title: "From your compose file to a protected service.",
			items: [
				{
					label: "Install.",
					commands: ["curl -fsSL https://apt.glyndor.net/install/podup | sudo sh"],
				},
				{
					label: "Turn on the socket of Podman for your user.",
					commands: ["systemctl --user enable --now podman.socket"],
				},
				{ label: "See what your file leaves open.", commands: ["podup audit"] },
				{ label: "Add one line to the service.", fileLine: "x-podup-profile: hardened" },
				{ label: "Start it.", commands: ["podup up -d"] },
				{
					label: "Make it come back after a reboot.",
					commands: ["sudo loginctl enable-linger $USER", "podup autostart install"],
				},
			],
		},
	},
	next: {
		title: "What comes next (planned)",
		text: "helmly will manage podup and epistle on each server. Today they are installed and run separately.",
	},
	limits: {
		title: "Limits",
		items: [
			"podup does not judge your compose file: it runs what the file asks for.",
			"helmly-agent runs as root, and the containers that it manages can reach the internet.",
			"No outside company has audited these projects.",
		],
	},
};
