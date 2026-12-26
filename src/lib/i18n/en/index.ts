// English is the base language and the source of truth for every key.
// Other locales mirror this shape (see ../es).
export type StatusKey = "inDevelopment" | "released" | "comingSoon";

export const en = {
	site: {
		name: "Glyndor",
		skipToContent: "Skip to content",
		tagline: "Secure, self-hosted infrastructure you actually own.",
		description:
			"Glyndor builds open-source, security-first tools for self-hosting: a hosting panel, a rootless container runner, and a headless mail server.",
	},
	nav: {
		home: "Home",
		projects: "Projects",
		blog: "Blog",
		support: "Support",
		github: "GitHub",
	},
	common: {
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
			eyebrow: "Open source · Security first",
			title: "Infrastructure you own,",
			titleAccent: "secure by default.",
			subtitle:
				"Glyndor is a family of open-source tools for self-hosters and companies who want control without giving up security. Hardened, lightweight, and designed with OWASP ASVS as a reference.",
			primaryCta: "Explore the projects",
			secondaryCta: "View on GitHub",
		},
		terminal: {
			heading: "live status",
			secure: "all systems hardened",
		},
		console: {
			identities: [
				"Open-source, security-first infrastructure — yours to own.",
				"Self-hosted. Hardened by default.",
				"Designed with OWASP ASVS as a reference.",
			],
			hint: "select a project to inspect",
		},
		projects: {
			heading: "The projects",
			subheading: "Each tool stands on its own — use one, or run them together.",
		},
		showcase: {
			heading: "Built on Glyndor",
			subheading: "Tools are only half the story — here's what we build on top of them.",
		},
		tree: {
			helmlyAgent: "component · signed agent over WireGuard + mTLS",
			epistlePanel: "component · admin UI on the epistle API",
		},
	},
	projectsIndex: {
		title: "Projects",
		subtitle: "Open-source building blocks for self-hosted infrastructure.",
	},
	blog: {
		title: "Blog",
		subtitle: "Releases and news from across Glyndor.",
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
		helmly: {
			name: "helmly",
			tagline: "A secure self-hosted hosting panel.",
			metaDescription:
				"Self-hosted hosting panel that manages firewalls, ports, SSH, containers and WireGuard tunnels from one place.",
			summary:
				"helmly manages firewalls, ports, SSH, containers and WireGuard tunnels from one place — a cPanel/Plesk/Coolify alternative you host yourself. Built on lightweight Rust + Next.js, secure by default and designed with OWASP ASVS as a reference. Runs single-server, or controls a fleet of agents over WireGuard and mTLS.",
			features: [
				"Firewall, ports and SSH management",
				"Containers and WireGuard tunnels",
				"Secure by default, with OWASP ASVS as a reference",
				"Single-server or fleet of agents",
			],
			status: "inDevelopment" as StatusKey,
			repo: "https://github.com/Glyndor/helmly",
			components: [
				{
					name: "helmly-agent",
					description:
						"Hardened Rust daemon installed on each managed server — runs Ed25519-signed commands and reports telemetry over WireGuard + mTLS. A component of helmly, not standalone.",
					repo: "https://github.com/Glyndor/helmly-agent",
					status: "released" as StatusKey,
				},
			],
		},
		podup: {
			name: "podup",
			tagline: "docker-compose, translated to rootless Podman.",
			metaDescription:
				"Runs docker-compose.yml files on rootless Podman: a single command-line program, drop-in for docker-compose, with signed releases.",
			summary:
				"podup reads your docker-compose.yml and runs it on rootless Podman: a standalone command-line program you can adopt as a drop-in docker-compose replacement. Cross-platform, with signed releases and Glyndor's own signed repositories for Debian, Ubuntu, Fedora, openSUSE and Arch Linux.",
			features: [
				"Drop-in docker-compose replacement",
				"Rootless Podman, secure by default",
				"Standalone command-line program",
				"Signed, attested cross-platform releases",
			],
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
			tagline: "A headless, self-hosted mail server.",
			metaDescription:
				"Headless, self-hosted mail server with SMTP, IMAP, DKIM, SPF, DMARC and TLS, driven through an API and a CLI.",
			summary:
				"SMTP, IMAP and modern email security — DKIM, SPF, DMARC and TLS — exposed through an API and CLI, with no UI to get in the way. Mail stored as files on disk, PostgreSQL and ClamAV running as containers in its own stack, and the same security DNA as the rest of Glyndor.",
			features: [
				"SMTP and IMAP4rev2",
				"DKIM, SPF, DMARC and TLS",
				"API-first and CLI-driven",
				"Mail on disk, PostgreSQL and ClamAV in its own stack",
			],
			status: "released" as StatusKey,
			repo: "https://github.com/Glyndor/epistle",
			requirements: "Needs Podman 6.2 or newer and podup 6.0 or newer.",
			components: [
				{
					name: "epistle-panel",
					description:
						"Next.js admin UI on top of the epistle API: domains, accounts, mailboxes, queues and deliveries. Pairs with epistle; the server stays headless.",
					repo: "https://github.com/Glyndor/epistle-panel",
					status: "inDevelopment" as StatusKey,
				},
			],
		},
		authcore: {
			name: "authcore",
			tagline: "Drop-in authentication for Go, secure by default.",
			metaDescription:
				"Standalone Go library for authentication: Argon2id hashing, EdDSA JWTs, API keys and OIDC or OAuth2 login. No server to run.",
			summary:
				"authcore is a standalone Go library for authentication: Argon2id password hashing, EdDSA JWTs with refresh rotation, opaque API keys, OIDC + OAuth2 social login, and email/username validation — secure by default, zero boilerplate to wire up. No server to run; it's a dependency, not a service.",
			features: [
				"Argon2id password hashing",
				"EdDSA JWTs with refresh rotation",
				"OIDC + OAuth2 social login",
				"Opaque API keys, zero boilerplate",
			],
			status: "released" as StatusKey,
			url: "https://pkg.go.dev/github.com/Glyndor/authcore",
			repo: "https://github.com/Glyndor/authcore",
		},
	},
	helmlyAgent: {
		name: "helmly-agent",
		tagline: "The hardened agent behind every managed server.",
		metaDescription:
			"Hardened Rust daemon on each helmly-managed server, running Ed25519-signed commands over WireGuard and mTLS.",
		summary:
			"A hardened Rust daemon installed on each server helmly manages. It executes only Ed25519-signed commands and reports telemetry back over WireGuard + mTLS — a component of helmly, never exposed on its own.",
		features: [
			"Ed25519-signed command execution",
			"WireGuard + mTLS transport",
			"Telemetry and health reporting",
			"Signed, attested self-updates",
		],
		status: "released" as StatusKey,
		repo: "https://github.com/Glyndor/helmly-agent",
		componentOf: { name: "helmly", slug: "helmly" },
	},
	epistlePanel: {
		name: "epistle-panel",
		tagline: "The admin UI for epistle.",
		metaDescription:
			"Web admin panel for the epistle mail server: domains, accounts, queues, deliveries and the suppression list, in six languages.",
		summary:
			"A Next.js admin interface on top of epistle's API: manage domains, accounts, queues, deliveries and the suppression list. The mail server stays headless — epistle-panel is just another API consumer, available in six languages.",
		features: [
			"Domains, accounts and mailboxes",
			"Suppression list",
			"Queue and delivery insight",
			"Six languages, API-driven",
		],
		status: "inDevelopment" as StatusKey,
		repo: "https://github.com/Glyndor/epistle-panel",
		componentOf: { name: "epistle", slug: "epistle" },
	},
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
		tagline: "Secure, self-hosted, open source.",
		madeWith: "Built in the open on GitHub.",
		sections: {
			projects: "Projects",
			resources: "Resources",
		},
		links: {
			github: "GitHub",
			documentation: "Documentation",
			privacy: "Privacy",
		},
		copyright: "Glyndor. Released under the MIT license.",
	},
	language: {
		label: "Language",
	},
};
