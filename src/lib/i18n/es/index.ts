import type { Dictionary } from "..";

// Español (Colombia). Mirrors the shape of the English source of truth.
export const es: Dictionary = {
	site: {
		name: "Glyndor",
		skipToContent: "Saltar al contenido",
		tagline: "Infraestructura segura y autoalojada que de verdad es tuya.",
		description:
			"Glyndor crea herramientas de código abierto centradas en seguridad para autoalojar: panel de hosting, contenedores sin root y servidor de correo headless.",
	},
	nav: {
		home: "Inicio",
		projects: "Proyectos",
		blog: "Blog",
		support: "Apoyar",
		github: "GitHub",
	},
	common: {
		viewProject: "Ver proyecto",
		sourceCode: "Código fuente",
		visitPlatform: "Visitar plataforma",
		platform: "Plataforma",
		runsOn: "Corre en Glyndor Panel",
		learnMore: "Saber más",
		backToProjects: "Volver a proyectos",
		status: "Estado",
		features: "Características",
		components: "Componentes",
		componentOf: "Componente de",
		fullBenchmarks: "Ver todos los benchmarks y la metodología",
		memoryUsage: "Uso de memoria",
		wallClockTime: "Tiempo real de ejecución",
		logScaleCaption: "Escala logarítmica — cada línea es 10× la anterior.",
		scenario: "escenario",
		viewAsTable: "Ver como tabla",
		benchmarkMetric: "Métrica del benchmark",
		docSection: "Sección de documentación",
	},
	home: {
		hero: {
			eyebrow: "Código abierto · Seguridad primero",
			title: "Infraestructura tuya,",
			titleAccent: "segura desde el principio.",
			subtitle:
				"Glyndor es una familia de herramientas de código abierto para quienes se autoalojan y para empresas que quieren el control sin renunciar a la seguridad. Endurecidas, livianas y diseñadas tomando OWASP ASVS como referencia.",
			primaryCta: "Explorar los proyectos",
			secondaryCta: "Ver en GitHub",
		},
		terminal: {
			heading: "estado en vivo",
			secure: "todo endurecido",
		},
		console: {
			identities: [
				"Infraestructura de código abierto y centrada en seguridad — tuya.",
				"Autoalojada. Reforzada por defecto.",
				"Diseñada tomando OWASP ASVS como referencia.",
			],
			hint: "selecciona un proyecto para inspeccionar",
		},
		projects: {
			heading: "Los proyectos",
			subheading:
				"Cada herramienta funciona por sí sola: usa una, o ponlas a trabajar juntas.",
		},
		showcase: {
			heading: "Hecho sobre Glyndor",
			subheading:
				"Las herramientas son la mitad de la historia — esto es lo que construimos encima.",
		},
		tree: {
			helmlyAgent: "componente · agente firmado, sobre WireGuard + mTLS",
			epistlePanel: "componente · UI de administración sobre la API de epistle",
		},
	},
	projectsIndex: {
		title: "Proyectos",
		subtitle: "Piezas de código abierto para armar tu infraestructura autoalojada.",
	},
	blog: {
		title: "Blog",
		subtitle: "Lanzamientos y noticias de todo Glyndor.",
		projectSubtitle:
			"Lanzamientos y noticias de {project}: versiones nuevas, correcciones y los cambios que afectan cómo lo usas.",
		empty: "Todavía no hay publicaciones.",
		allTopics: "Todos",
		backToBlog: "Volver al blog",
		published: "Publicado",
		relatedProject: "Sobre",
		readMore: "Leer publicación",
		contributors: "Colaboradores",
		prevPage: "Más recientes",
		nextPage: "Más antiguas",
		page: "Página",
		pageOfSeparator: "de",
	},
	notFound: {
		title: "Página no encontrada",
		message: "La dirección no corresponde a ninguna página de este sitio.",
		home: "Volver al inicio",
		projects: "Ver los proyectos",
	},
	installNotes: {
		pacmanUpgrade:
			"Actualiza todo el sistema (pacman -Syu) y reemplaza netavark y aardvark-dns por las versiones de Glyndor.",
	},
	statuses: {
		inDevelopment: "En desarrollo",
		released: "Publicado",
		comingSoon: "Próximamente",
	},
	projects: {
		helmly: {
			name: "helmly",
			tagline: "Un panel de hosting autoalojado y seguro.",
			metaDescription:
				"Panel de hosting autoalojado que administra firewall, puertos, SSH, contenedores y túneles WireGuard desde un solo lugar.",
			summary:
				"helmly administra el firewall, los puertos, SSH, contenedores y túneles WireGuard desde un solo lugar — una alternativa autoalojada a cPanel/Plesk/Coolify. Hecho con Rust + Next.js, seguro desde el principio y diseñado tomando OWASP ASVS como referencia. Funciona en un solo servidor, o controla una flota de agentes por WireGuard y mTLS.",
			features: [
				"Gestión de firewall, puertos y SSH",
				"Contenedores y túneles WireGuard",
				"Seguro desde el principio, con OWASP ASVS como referencia",
				"Un solo servidor o flota de agentes",
			],
			status: "inDevelopment",
			repo: "https://github.com/Glyndor/helmly",
			components: [
				{
					name: "helmly-agent",
					description:
						"Daemon en Rust endurecido instalado en cada servidor gestionado — ejecuta comandos firmados con Ed25519 y reporta telemetría por WireGuard + mTLS. Es componente de helmly, no funciona solo.",
					repo: "https://github.com/Glyndor/helmly-agent",
					status: "released",
				},
			],
		},
		podup: {
			name: "podup",
			tagline: "docker-compose, traducido a Podman sin root.",
			metaDescription:
				"Ejecuta tu docker-compose.yml sobre Podman sin root: un solo programa de línea de comandos que reemplaza a docker-compose, con publicaciones firmadas.",
			summary:
				"podup lee tu docker-compose.yml y lo ejecuta en Podman sin root: es un programa de línea de comandos independiente que puedes adoptar como reemplazo directo de docker-compose. Multiplataforma, con publicaciones firmadas y los repositorios firmados de Glyndor para Debian, Ubuntu, Fedora, openSUSE y Arch Linux.",
			features: [
				"Reemplazo directo de docker-compose",
				"Podman sin root, seguro desde el principio",
				"Programa independiente de línea de comandos",
				"Publicaciones firmadas y atestadas, multiplataforma",
			],
			status: "released",
			repo: "https://github.com/Glyndor/podup",
			requirements:
				"Requiere Podman 6.2.0 o posterior. En macOS y Windows, una podman machine en ejecución.",
			benchmarks: {
				highlight:
					"Un solo up, memoria pico / tiempo de CPU: 6.0 MiB / 7.0 ms, contra 29.7 MiB / 35.3 ms de docker-compose y 52.5 MiB / 475.4 ms de podman-compose. Medido con podup 5.10.8 sobre Podman 5.7.0; falta repetirlo sobre Podman 6.2.",
				url: "https://github.com/Glyndor/podup/blob/main/docs/benchmarks.md",
			},
		},
		epistle: {
			name: "epistle",
			tagline: "Un servidor de correo autoalojado y headless.",
			metaDescription:
				"Servidor de correo autoalojado y headless con SMTP, IMAP, DKIM, SPF, DMARC y TLS, manejado por API y CLI.",
			summary:
				"SMTP, IMAP y seguridad de correo moderna —DKIM, SPF, DMARC y TLS— expuestos por API y CLI, sin una interfaz que estorbe. El correo se guarda como archivos en disco, PostgreSQL y ClamAV corren como contenedores en su propio stack, con el mismo ADN de seguridad del resto de Glyndor.",
			features: [
				"SMTP e IMAP4rev2",
				"DKIM, SPF, DMARC y TLS",
				"Primero la API, manejado por CLI",
				"Correo en disco, PostgreSQL y ClamAV en su propio stack",
			],
			status: "released",
			repo: "https://github.com/Glyndor/epistle",
			requirements: "Requiere Podman 6.2 o posterior y podup 6.0 o posterior.",
			components: [
				{
					name: "epistle-panel",
					description:
						"UI de administración en Next.js sobre la API de epistle: dominios, cuentas, buzones, colas y entregas. Acompaña a epistle; el servidor sigue headless.",
					repo: "https://github.com/Glyndor/epistle-panel",
					status: "inDevelopment",
				},
			],
		},
		authcore: {
			name: "authcore",
			tagline: "Autenticación lista para usar en Go, segura por defecto.",
			metaDescription:
				"Librería en Go para autenticación: hash con Argon2id, JWT EdDSA, API keys y login social OIDC u OAuth2. Sin servidor que correr.",
			summary:
				"authcore es una librería en Go, independiente, para autenticación: hash de contraseñas con Argon2id, JWT EdDSA con rotación de refresh, API keys opacas, login social OIDC + OAuth2, y validación de email/usuario — segura por defecto, sin código repetitivo. No es un servicio que corres, es una dependencia.",
			features: [
				"Hash de contraseñas con Argon2id",
				"JWT EdDSA con rotación de refresh",
				"Login social OIDC + OAuth2",
				"API keys opacas, sin código repetitivo",
			],
			status: "released",
			url: "https://pkg.go.dev/github.com/Glyndor/authcore",
			repo: "https://github.com/Glyndor/authcore",
		},
	},
	helmlyAgent: {
		name: "helmly-agent",
		tagline: "El agente endurecido detrás de cada servidor gestionado.",
		metaDescription:
			"Daemon en Rust endurecido en cada servidor gestionado por helmly; ejecuta comandos firmados con Ed25519 por WireGuard y mTLS.",
		summary:
			"Un daemon en Rust endurecido instalado en cada servidor que administra helmly. Solo ejecuta comandos firmados con Ed25519 y reporta telemetría de vuelta por WireGuard + mTLS — es componente de helmly, nunca se expone solo.",
		features: [
			"Ejecución de comandos firmados con Ed25519",
			"Transporte por WireGuard + mTLS",
			"Telemetría y reporte de salud",
			"Auto-actualizaciones firmadas y atestadas",
		],
		status: "released",
		repo: "https://github.com/Glyndor/helmly-agent",
		componentOf: { name: "helmly", slug: "helmly" },
	},
	epistlePanel: {
		name: "epistle-panel",
		tagline: "La UI de administración de epistle.",
		metaDescription:
			"Panel web de administración para el servidor de correo epistle: dominios, cuentas, colas, entregas y lista de supresión, en seis idiomas.",
		summary:
			"Una interfaz de administración en Next.js sobre la API de epistle: gestiona dominios, cuentas, colas, entregas y la lista de supresión. El servidor sigue headless — epistle-panel es solo otro consumidor de la API, disponible en seis idiomas.",
		features: [
			"Dominios, cuentas y buzones",
			"Lista de supresión",
			"Visibilidad de colas y entrega",
			"Seis idiomas, manejado por API",
		],
		status: "inDevelopment",
		repo: "https://github.com/Glyndor/epistle-panel",
		componentOf: { name: "epistle", slug: "epistle" },
	},
	support: {
		title: "Apoyar a Glyndor",
		intro: "Glyndor es código abierto y se financia con recursos propios. Donar mantiene los servidores, da tiempo a las auditorías y sostiene cada proyecto libre.",
		funds: [
			"Infraestructura para demos y despliegues públicos",
			"Tiempo para desarrollo, auditorías y publicaciones",
			"Mantener cada proyecto libre y de código abierto",
		],
		sponsors: {
			label: "sponsors",
			description: "Apoyo mensual o por una sola vez con GitHub Sponsors.",
			url: "https://github.com/sponsors/Jaro-c",
		},
		cta: "Patrocinar en GitHub",
		thanks: "Cada aporte cuenta. Gracias.",
	},
	privacy: {
		title: "Privacidad",
		intro: "Glyndor es un sitio estático. No tiene cuentas, formularios, publicidad ni comentarios, y no usa cookies. Esta página explica qué se mide y quién trata los datos que llegan al sitio.",
		updated: "Última actualización",
		updatedDate: "25 de diciembre de 2026",
		sections: {
			measure: {
				heading: "Qué se mide",
				body: [
					"El sitio cuenta las visitas con Cloudflare Web Analytics. Por cada visita registra la dirección de la página, de dónde llegó la visita, el país, el tipo de navegador y de dispositivo, y qué tan rápido cargó la página.",
					"El conteo no usa cookies ni ningún identificador que siga a una persona de un sitio a otro. El script se carga desde static.cloudflareinsights.com y las mediciones se envían a Cloudflare, a cloudflareinsights.com.",
				],
			},
			processors: {
				heading: "Quién trata los datos",
				body: [
					"Cloudflare sirve este sitio y los repositorios de paquetes apt.glyndor.net, rpm.glyndor.net y pacman.glyndor.net. Para entregar cada visita y proteger el servicio, Cloudflare trata la dirección IP y la solicitud de cada visita.",
				],
				link: {
					label: "Política de privacidad de Cloudflare",
					url: "https://www.cloudflare.com/privacypolicy/",
				},
			},
			javascript: {
				heading: "Navegadores que no se cuentan",
				body: [
					"Un navegador con JavaScript desactivado, o con un bloqueador de contenido, no se cuenta.",
				],
			},
			questions: {
				heading: "Preguntas",
				body: [
					"Las preguntas sobre esta página o sobre los datos que aquí se describen se hacen en la organización de Glyndor en GitHub.",
				],
				link: {
					label: "Glyndor en GitHub",
					url: "https://github.com/Glyndor",
				},
			},
		},
	},
	footer: {
		tagline: "Seguro, autoalojado, código abierto.",
		madeWith: "Construido a la vista de todos en GitHub.",
		sections: {
			projects: "Proyectos",
			resources: "Recursos",
		},
		links: {
			github: "GitHub",
			documentation: "Documentación",
			privacy: "Privacidad",
		},
		copyright: "Glyndor. Publicado bajo la licencia MIT.",
	},
	language: {
		label: "Idioma",
	},
};
