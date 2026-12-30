// English is the base language and the source of truth for every key.
// Other locales mirror this shape (see ../es).
import { architecture } from "./architecture";
import { install } from "./install";

export type StatusKey = "inDevelopment" | "released" | "comingSoon";

// A feature, with the command or configuration key that does it when there is one.
export type Feature = { name: string; text: string; code?: string };

// One line per project: the home page and the component lists use them.
const lines = {
	podman: "Current Podman for distributions that ship an older one, tested on clean systems before it is published.",
	podup: "Runs your docker-compose files on Podman, without root, and tells you what they leave open.",
	epistle: "The mail server. It runs on podup, and its database has no network.",
	epistlePanel: "A web panel for its domains, its accounts and its sending queue.",
	helmly: "A panel for the firewall, the containers and the tunnels of your servers.",
	helmlyAgent: "Runs on each server and obeys only the orders that your panel signed.",
	authcore: "A Go library for passwords, sessions, API keys and sign-in with other accounts.",
};

export const en = {
	site: {
		name: "Glyndor",
		skipToContent: "Skip to content",
		tagline: "Containers and mail on your own servers.",
		description:
			"Open-source tools for servers that you run yourself: current Podman, podup for compose files, the epistle mail server, the helmly panel and authcore for Go.",
	},
	nav: {
		home: "Home",
		projects: "Projects",
		blog: "Blog",
		support: "Support",
		github: "GitHub",
	},
	common: {
		seeArchitecture: "See how it fits together",
		everyWayToInstall: "Every way to install",
		copied: "Copied",
		copyFailed: "Not copied",
		installMethod: "Install method",
		viewProject: "View project",
		sourceCode: "Source code",
		visitPlatform: "Visit platform",
		platform: "Platform",
		runsOn: "Runs on Glyndor Panel",
		learnMore: "Learn more",
		backToProjects: "Back to projects",
		status: "Status",
		features: "Features",
		components: "Components",
		componentOf: "Component of",
		fullBenchmarks: "Full benchmarks and methodology",
		memoryUsage: "Memory usage",
		wallClockTime: "Wall-clock time",
		logScaleCaption: "Log scale — each gridline is 10× the last.",
		scenario: "scenario",
		viewAsTable: "View as table",
		benchmarkMetric: "Benchmark metric",
		docSection: "Documentation section",
	},
	home: {
		hero: {
			title: "Run containers and mail on your own servers.",
			lead: "podup runs your docker-compose files on rootless Podman. epistle is a complete mail server in one binary. Both are open source and install from signed package repositories. podup audit also points out risky settings in a compose file.",
			primaryCta: "Install podup",
			secondaryCta: "See the mail server",
		},
		console: {
			identity: "Compose files on rootless Podman.",
			hint: "select a project to inspect",
		},
		copy: "Copy",
		podupDemo: {
			title: "This file works. Would you publish it?",
			text: "It starts fine. It also runs privileged, keeps a token in plain sight and opens port 8080 to the whole network. podup audit tells you before you start it, and changes nothing.",
			more: "9 more findings not shown here.",
		},
		epistleDemo: {
			title: "Send mail with one request",
			text: "epistle builds the message, signs it with your domain's key and queues it. The answer carries the identifier to follow its delivery.",
		},
		ecosystem: {
			title: "What Glyndor is made of",
			text: "Containers at the base, mail on top of them, a panel for your servers and a library for your own code. Take one, or the ones you need.",
			groups: {
				containers: "Containers",
				mail: "Mail",
				servers: "Servers",
				code: "Your code",
			},
			lines,
		},
	},
	projectsIndex: {
		title: "Projects",
		subtitle: "Open-source building blocks for self-hosted infrastructure.",
	},
	blog: {
		title: "Blog",
		subtitle:
			"Releases and news from across Glyndor: new versions, fixes and the changes that affect how you run them.",
		projectSubtitle:
			"Releases and news about {project}: new versions, fixes and the changes that affect how you run it.",
		empty: "No posts yet.",
		allTopics: "All",
		backToBlog: "Back to blog",
		published: "Published",
		relatedProject: "About",
		readMore: "Read post",
		contributors: "Contributors",
		prevPage: "Newer",
		nextPage: "Older",
		page: "Page",
		pageOfSeparator: "of",
	},
	notFound: {
		title: "Page not found",
		message: "The address does not match any page on this site.",
		metaDescription:
			"The address does not match any page on this site. You can go back to the home page or browse the projects.",
		home: "Back to the home page",
		projects: "Browse the projects",
	},
	installNotes: {
		pacmanUpgrade:
			"Runs a full system upgrade (pacman -Syu) and replaces netavark and aardvark-dns with the Glyndor builds.",
	},
	statuses: {
		inDevelopment: "In development",
		released: "Released",
		comingSoon: "Coming soon",
	},
	projects: {
		podman: {
			name: "podman",
			tagline: "Current Podman, packaged for your distribution.",
			metaDescription:
				"Signed packages of the current Podman for Debian, Ubuntu, Fedora, AlmaLinux, openSUSE, Amazon Linux and Arch Linux.",
			summary:
				"Distributions often ship an older Podman. These packages bring the current one, together with the network pieces that it needs, from repositories that your package manager can verify.",
			features: [
				{
					name: "Tested before it is published",
					text: "Each package is installed and run on a clean system of its distribution.",
				},
				{
					name: "The right network pieces",
					text: "netavark and aardvark-dns are built together with Podman, so their versions match.",
				},
				{
					name: "New versions arrive on their own",
					text: "Every six hours it looks for a new Podman, builds it, tests it and publishes it.",
				},
				{
					name: "Signed",
					text: "The packages and the repositories are signed, and each version comes with its checksums.",
				},
			],
			goodToKnow: {
				label: "Good to know",
				text: "They replace the Podman of your distribution. Debian 12 and Ubuntu 22.04 are too old for them.",
			},
			status: "released" as StatusKey,
			repo: "https://github.com/Glyndor/podman",
		},
		helmly: {
			name: "helmly",
			tagline: "A hosting panel for your own servers.",
			metaDescription:
				"helmly manages the firewall, the containers and the WireGuard tunnels of one server or of many, from your browser. Every order reaches the server signed.",
			summary:
				"helmly manages the firewall, the containers and the WireGuard tunnels of one server or of many, from your browser. Every order reaches the server signed.",
			features: [
				{
					name: "Signed orders",
					text: "Each one is signed, lasts 30 seconds and cannot be sent twice.",
				},
				{
					name: "Many servers, one panel",
					text: "A private WireGuard tunnel joins the panel with each server.",
				},
				{
					name: "A firewall that starts closed",
					text: "It lets in SSH and the tunnel, and what you open later.",
				},
				{
					name: "Updates that recover",
					text: "The panel checks the signature of its new version, and puts the former one back if it does not start.",
				},
			],
			goodToKnow: {
				label: "Good to know",
				text: "It is still in development. Its agent runs as root on each server, because it manages the firewall and the network.",
			},
			status: "inDevelopment" as StatusKey,
			repo: "https://github.com/Glyndor/helmly",
			components: [
				{
					name: "helmly-agent",
					description: lines.helmlyAgent,
					repo: "https://github.com/Glyndor/helmly-agent",
					status: "released" as StatusKey,
				},
			],
		},
		podup: {
			name: "podup",
			tagline: "Your docker-compose files on rootless Podman.",
			metaDescription:
				"podup runs docker-compose files on rootless Podman from one binary, and audits what they leave exposed. Packages for Linux, macOS and Windows.",
			summary:
				"podup reads the compose.yaml that you already have and talks to Podman directly. It is one binary with no daemon of its own. A key that it does not know gives a warning instead of being dropped in silence.",
			features: [
				{
					name: "Audit before you start",
					text: "Read-only checks list what a file leaves open, from published ports to secrets in plain sight.",
					code: "podup audit --strict",
				},
				{
					name: "One line to harden a service",
					text: "It drops every capability, makes the disk read-only and limits memory, processor and processes wherever the file says nothing.",
					code: "x-podup-profile: hardened",
				},
				{
					name: "A list of who it may talk to",
					text: "The service reaches the hosts you name and has no route to anything else.",
					code: "x-podup-egress: [{host: api.example.com}]",
				},
				{
					name: "A filter at the door",
					text: "Requests that break your rules are refused before they reach the service.",
					code: 'x-podup-ingress: {policy: ./ingress.policy, port: 3000, publish: "127.0.0.1:8080"}',
				},
				{
					name: "Back after a reboot",
					text: "It writes the systemd units that start the project with the machine.",
					code: "podup generate quadlet",
				},
				{
					name: "Updates you can check",
					text: "Every release is signed. A binary you downloaded checks the signature before it replaces itself; with apt, dnf, pacman, Homebrew or Scoop, the package manager brings the update.",
					code: "podup update",
				},
			],
			goodToKnow: {
				label: "Good to know",
				text: "podup does not protect you from a hostile compose file: the file can still ask Podman for more privileges. Run only the ones you trust.",
			},
			status: "released" as StatusKey,
			repo: "https://github.com/Glyndor/podup",
			requirements:
				"Needs Podman 6.2.0 or newer. On macOS and Windows, a running podman machine.",
			benchmarks: {
				highlight:
					"Single up, peak memory / CPU time: 6.0 MiB / 7.0 ms, vs. 29.7 MiB / 35.3 ms for docker-compose and 52.5 MiB / 475.4 ms for podman-compose. Measured with podup 5.10.8 on Podman 5.7.0; not yet re-measured on Podman 6.2.",
				url: "https://github.com/Glyndor/podup/blob/main/docs/benchmarks.md",
			},
		},
		epistle: {
			name: "epistle",
			tagline: "A mail server you run from the command line.",
			metaDescription:
				"epistle is a self-hosted mail server in one binary: SMTP, IMAP, POP3 and JMAP, with DKIM, SPF, DMARC and an HTTP API, run from the command line.",
			summary:
				"epistle sends, receives and stores the mail of your domains. You install it, run epistle init, and it tells you which DNS records to publish and checks them afterwards.",
			features: [
				{
					name: "Works with your mail app",
					text: "SMTP, IMAP, POP3 and JMAP, plus basic calendars and contacts over CalDAV and CardDAV.",
					code: "epistle service enable jmap",
				},
				{
					name: "Signed mail, keys that change",
					text: "It signs what you send with DKIM and changes the key every 90 days. On what arrives it checks SPF, DKIM, DMARC and ARC.",
					code: "epistle dkim rotate",
				},
				{
					name: "It checks who it delivers to",
					text: "By default it checks the certificate of the server it delivers to, and holds the message if it is not valid.",
					code: "epistle queue show <id>",
				},
				{
					name: "Spam rules you can read",
					text: "Greylisting, a filter that learns, sender reputation and blocklists, each one set with a command.",
					code: "epistle antispam",
				},
				{
					name: "Send from your application",
					text: "One request to the API, with a key that can only send.",
					code: "POST /api/v1/send",
				},
				{
					name: "The database has no network",
					text: "It runs in rootless containers, and epistle reaches it through a socket on the same machine.",
					code: "epistle stack up",
				},
			],
			goodToKnow: {
				label: "Good to know",
				text: "There is no webmail: you read the mail in your own app. The admin panel is a separate project, still in development.",
			},
			status: "released" as StatusKey,
			repo: "https://github.com/Glyndor/epistle",
			requirements: "Needs Podman 6.2 or newer and podup 6.0 or newer.",
			components: [
				{
					name: "epistle-panel",
					description: lines.epistlePanel,
					repo: "https://github.com/Glyndor/epistle-panel",
					status: "inDevelopment" as StatusKey,
				},
			],
		},
		authcore: {
			name: "authcore",
			tagline: "Sign-in and sessions for Go services.",
			metaDescription:
				"authcore adds accounts to a Go program: passwords, sessions, API keys, and sign-in with Google, Apple, Microsoft, GitHub, Vercel or Discord.",
			summary:
				"authcore adds accounts to a Go program: passwords, sessions, API keys, codes from an app, and sign-in with Google, Apple, Microsoft, GitHub, Vercel or Discord. It runs inside your program, with no server or database of its own.",
			features: [
				{
					name: "Passwords",
					text: "Hashed with Argon2id, with a policy that refuses weak ones.",
				},
				{
					name: "Sessions",
					text: "Signed tokens, renewed with one that changes on every use.",
				},
				{
					name: "API keys",
					text: "You store a fingerprint, never the key.",
				},
				{
					name: "Columns that stay private",
					text: "It encrypts a value and still lets you find it by an exact match.",
				},
			],
			goodToKnow: {
				label: "Good to know",
				text: "You connect it to your own database and your own routes. Glyndor's other projects do not use it yet.",
			},
			status: "released" as StatusKey,
			url: "https://pkg.go.dev/github.com/Glyndor/authcore",
			repo: "https://github.com/Glyndor/authcore",
		},
	},
	helmlyAgent: {
		name: "helmly-agent",
		tagline: lines.helmlyAgent,
		metaDescription:
			"helmly-agent is the part of helmly that lives on each server. It receives orders through a private tunnel and runs only those that your panel signed.",
		summary:
			"It receives orders through a private tunnel and runs only those that your panel signed.",
		features: [
			{
				name: "It checks before it obeys",
				text: "The signature, the time and the server that the order names.",
			},
			{
				name: "It does not start unprotected",
				text: "Without its certificates it refuses to run.",
			},
			{
				name: "Each customer apart",
				text: "The containers of each one run as a different user of the system, without root.",
			},
			{
				name: "Signed updates",
				text: "It checks each new version before installing it.",
			},
		],
		goodToKnow: {
			label: "Good to know",
			text: "It runs as root, because it manages the firewall and the network of the server. The containers that it manages can reach the internet.",
		},
		status: "released" as StatusKey,
		repo: "https://github.com/Glyndor/helmly-agent",
		componentOf: { name: "helmly", slug: "helmly" },
	},
	epistlePanel: {
		name: "epistle-panel",
		tagline: "A web panel for epistle.",
		metaDescription:
			"epistle-panel manages epistle from the browser: domains, accounts, the sending queue, deliveries and blocked addresses.",
		summary:
			"epistle-panel manages epistle from the browser: domains, accounts, the sending queue, deliveries and blocked addresses. It runs beside the server and talks to its API.",
		features: [
			{
				name: "A door that does not show",
				text: "Whoever is not an administrator gets the same answer as for a page that does not exist.",
			},
			{
				name: "A key of its own",
				text: "epistle creates an API key only for the panel.",
			},
			{
				name: "Secrets outside the environment",
				text: "It reads them from files, never from plain variables.",
			},
			{
				name: "Six languages",
				text: "Each administrator chooses theirs.",
			},
		],
		goodToKnow: {
			label: "Good to know",
			text: "It has no published version yet, and it does not read mail.",
		},
		status: "inDevelopment" as StatusKey,
		repo: "https://github.com/Glyndor/epistle-panel",
		componentOf: { name: "epistle", slug: "epistle" },
	},
	architecture,
	install,
	support: {
		title: "Support Glyndor",
		intro: "Glyndor is open source and self-funded. Donations keep the servers running, give time to security audits, and keep every project free and open.",
		funds: [
			"Infrastructure for demos and public deployments",
			"Time for development, audits and releases",
			"Keeping every project free and open source",
		],
		sponsors: {
			label: "sponsors",
			description: "Monthly or one-time backing through GitHub Sponsors.",
			url: "https://github.com/sponsors/Jaro-c",
		},
		cta: "Sponsor on GitHub",
		thanks: "Every contribution counts. Thank you.",
	},
	privacy: {
		title: "Privacy",
		intro: "Glyndor is a static site. It has no accounts, forms, advertising or comments, and it sets no cookies. This page says what is measured and who processes the data that reaches the site.",
		metaDescription:
			"Glyndor is a static site with no accounts, forms, advertising, comments or cookies. This page says what is measured and who processes the data.",
		updated: "Last updated",
		updatedDate: "2026-12-25",
		sections: {
			measure: {
				heading: "What is measured",
				body: [
					"The site counts visits with Cloudflare Web Analytics. For each visit it records the address of the page, where the visit came from, the country, the type of browser and device, and how fast the page loaded.",
					"The count uses no cookies and no identifier that follows a person from one site to another. The script is loaded from static.cloudflareinsights.com, and the measurements are sent to Cloudflare, at cloudflareinsights.com.",
				],
			},
			processors: {
				heading: "Who processes the data",
				body: [
					"Cloudflare serves this site and the package channels apt.glyndor.net, rpm.glyndor.net and pacman.glyndor.net. To deliver each visit and protect the service, Cloudflare processes the IP address and the request of every visit.",
				],
				link: {
					label: "Cloudflare privacy policy",
					url: "https://www.cloudflare.com/privacypolicy/",
				},
			},
			javascript: {
				heading: "Browsers that are not counted",
				body: [
					"A browser with JavaScript turned off, or with a content blocker, is not counted.",
				],
			},
			questions: {
				heading: "Questions",
				body: [
					"Ask questions about this page or the data described here on the Glyndor organization on GitHub.",
				],
				link: {
					label: "Glyndor on GitHub",
					url: "https://github.com/Glyndor",
				},
			},
		},
	},
	footer: {
		tagline: "Open source, for servers you run yourself.",
		madeWith: "Built in the open on GitHub.",
		sections: {
			projects: "Projects",
			resources: "Resources",
		},
		links: {
			github: "GitHub",
			documentation: "Documentation",
			architecture: "Architecture",
			install: "Install",
			privacy: "Privacy",
		},
		copyright: "Glyndor. Released under the MIT license.",
	},
	language: {
		label: "Language",
	},
};
