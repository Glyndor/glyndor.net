import type { Dictionary } from "..";
import { architecture } from "./architecture";
import { install } from "./install";

// Español (Colombia). Mirrors the shape of the English source of truth.
// One line per project: the home page and the component lists use them.
const lines = {
	podman: "Podman al día para distribuciones que traen uno más viejo, probado en sistemas limpios antes de publicarse.",
	podup: "Corre tus archivos de docker-compose en Podman, sin root, y te dice qué dejan abierto.",
	epistle: "El servidor de correo. Corre sobre podup, y su base de datos no tiene red.",
	epistlePanel: "Un panel web para sus dominios, sus cuentas y su cola de envío.",
	helmly: "Un panel para el firewall, los contenedores y los túneles de tus servidores.",
	helmlyAgent: "Corre en cada servidor y obedece solo las órdenes que firmó tu panel.",
	authcore:
		"Una librería de Go para contraseñas, sesiones, llaves de API e inicio de sesión con otras cuentas.",
};

export const es: Dictionary = {
	site: {
		name: "Glyndor",
		skipToContent: "Saltar al contenido",
		tagline: "Contenedores y correo en tus propios servidores.",
		description:
			"Herramientas de código abierto para servidores propios: Podman al día, podup para archivos de compose, el correo epistle, el panel helmly y authcore para Go.",
	},
	nav: {
		home: "Inicio",
		projects: "Proyectos",
		blog: "Blog",
		support: "Apoyar",
		github: "GitHub",
	},
	common: {
		seeArchitecture: "Ver cómo encaja todo",
		everyWayToInstall: "Todas las formas de instalar",
		copied: "Copiado",
		copyFailed: "No se copió",
		installMethod: "Método de instalación",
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
			title: "Contenedores y correo en tus propios servidores.",
			lead: "podup corre tus archivos de docker-compose en Podman sin root. epistle es un servidor de correo completo en un solo binario. Los dos son de código abierto y se instalan desde repositorios de paquetes firmados. podup audit además señala ajustes riesgosos de un archivo de compose.",
			primaryCta: "Instalar podup",
			secondaryCta: "Ver el servidor de correo",
		},
		console: {
			identity: "Archivos de compose en Podman sin root.",
			hint: "selecciona un proyecto para inspeccionar",
		},
		copy: "Copiar",
		podupDemo: {
			title: "Este archivo funciona. ¿Lo pondrías en producción?",
			text: "Arranca bien. También corre con privilegios, deja un token a la vista y abre el puerto 8080 a toda la red. podup audit te lo dice antes de arrancarlo, y no cambia nada.",
			more: "Aquí no se muestran otros 9 hallazgos.",
		},
		epistleDemo: {
			title: "Envía correo con una sola petición",
			text: "epistle arma el mensaje, lo firma con la llave de tu dominio y lo pone en la cola. La respuesta trae el identificador para seguir su entrega.",
		},
		ecosystem: {
			title: "De qué está hecho Glyndor",
			text: "Contenedores en la base, correo encima de ellos, un panel para tus servidores y una librería para tu propio código. Usa uno, o los que necesites.",
			groups: {
				containers: "Contenedores",
				mail: "Correo",
				servers: "Servidores",
				code: "Tu código",
			},
			lines,
		},
	},
	projectsIndex: {
		title: "Proyectos",
		subtitle: "Piezas de código abierto para armar tu infraestructura autoalojada.",
	},
	blog: {
		title: "Blog",
		subtitle:
			"Lanzamientos y noticias de todo Glyndor: versiones nuevas, correcciones y los cambios que afectan cómo los usas.",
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
		metaDescription:
			"La dirección no corresponde a ninguna página de este sitio. Puedes volver al inicio o ver los proyectos.",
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
		podman: {
			name: "podman",
			tagline: "Podman al día, empaquetado para tu distribución.",
			metaDescription:
				"Paquetes firmados del Podman actual para Debian, Ubuntu, Fedora, AlmaLinux, openSUSE, Amazon Linux y Arch Linux.",
			summary:
				"Las distribuciones suelen traer un Podman más viejo. Estos paquetes traen el actual, junto con las piezas de red que necesita, desde repositorios que tu gestor de paquetes puede verificar.",
			features: [
				{
					name: "Probado antes de publicarse",
					text: "Cada paquete se instala y se corre en un sistema limpio de su distribución.",
				},
				{
					name: "Las piezas de red correctas",
					text: "netavark y aardvark-dns se compilan junto con Podman, así que sus versiones coinciden.",
				},
				{
					name: "Las versiones nuevas llegan solas",
					text: "Cada seis horas busca un Podman nuevo, lo compila, lo prueba y lo publica.",
				},
				{
					name: "Firmado",
					text: "Los paquetes y los repositorios van firmados, y cada versión trae sus sumas de comprobación.",
				},
			],
			goodToKnow: {
				label: "Conviene saber",
				text: "Reemplazan el Podman de tu distribución. Debian 12 y Ubuntu 22.04 son demasiado viejos para ellos.",
			},
			status: "released",
			repo: "https://github.com/Glyndor/podman",
		},
		helmly: {
			name: "helmly",
			tagline: "Un panel de hosting para tus propios servidores.",
			metaDescription:
				"helmly maneja el firewall, los contenedores y los túneles WireGuard de un servidor o de muchos, desde tu navegador. Cada orden llega firmada al servidor.",
			summary:
				"helmly maneja el firewall, los contenedores y los túneles WireGuard de un servidor o de muchos, desde tu navegador. Cada orden llega firmada al servidor.",
			features: [
				{
					name: "Órdenes firmadas",
					text: "Cada una va firmada, dura 30 segundos y no se puede enviar dos veces.",
				},
				{
					name: "Muchos servidores, un panel",
					text: "Un túnel privado de WireGuard une el panel con cada servidor.",
				},
				{
					name: "Un firewall que empieza cerrado",
					text: "Deja entrar SSH y el túnel, y lo que tú abras después.",
				},
				{
					name: "Actualizaciones que se recuperan",
					text: "El panel comprueba la firma de su nueva versión, y vuelve a la anterior si no arranca.",
				},
			],
			goodToKnow: {
				label: "Conviene saber",
				text: "Todavía está en desarrollo. Su agente corre como root en cada servidor, porque maneja el firewall y la red.",
			},
			status: "inDevelopment",
			repo: "https://github.com/Glyndor/helmly",
			components: [
				{
					name: "helmly-agent",
					description: lines.helmlyAgent,
					repo: "https://github.com/Glyndor/helmly-agent",
					status: "released",
				},
			],
		},
		podup: {
			name: "podup",
			tagline: "Tus archivos de docker-compose en Podman sin root.",
			metaDescription:
				"podup corre archivos de docker-compose en Podman sin root con un solo binario, y revisa qué dejan expuesto. Paquetes para Linux, macOS y Windows.",
			summary:
				"podup lee el compose.yaml que ya tienes y habla directo con Podman. Es un solo binario, sin un servicio propio corriendo por detrás. Si encuentra una clave que no conoce, te avisa en vez de ignorarla en silencio.",
			features: [
				{
					name: "Revisa antes de arrancar",
					text: "Una revisión que no cambia nada y lista lo que el archivo deja abierto, desde puertos publicados hasta secretos a la vista.",
					code: "podup audit --strict",
				},
				{
					name: "Una línea para proteger un servicio",
					text: "Quita todas las capacidades, deja el disco de solo lectura y limita memoria, procesador y procesos donde el archivo no dice nada.",
					code: "x-podup-profile: hardened",
				},
				{
					name: "Una lista de con quién puede hablar",
					text: "El servicio llega a los servidores que nombras y no tiene salida hacia ningún otro.",
					code: "x-podup-egress: [{host: api.example.com}]",
				},
				{
					name: "Un filtro en la entrada",
					text: "Las peticiones que no cumplen tus reglas se rechazan antes de llegar al servicio.",
					code: 'x-podup-ingress: {policy: ./ingress.policy, port: 3000, publish: "127.0.0.1:8080"}',
				},
				{
					name: "Vuelve después de un reinicio",
					text: "Escribe las unidades de systemd que arrancan el proyecto con la máquina.",
					code: "podup generate quadlet",
				},
				{
					name: "Actualizaciones que se pueden comprobar",
					text: "Cada versión va firmada. El binario que descargaste comprueba la firma antes de reemplazarse; con apt, dnf, pacman, Homebrew o Scoop, la actualización la trae el gestor de paquetes.",
					code: "podup update",
				},
			],
			goodToKnow: {
				label: "Conviene saber",
				text: "podup no te protege de un archivo de compose malicioso: ese archivo puede pedirle más privilegios a Podman. Corre solo los que sean de confianza.",
			},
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
			tagline: "Un servidor de correo que manejas desde la línea de comandos.",
			metaDescription:
				"epistle es un servidor de correo propio en un solo binario: SMTP, IMAP, POP3 y JMAP, con DKIM, SPF, DMARC y API HTTP, manejado desde la línea de comandos.",
			summary:
				"epistle envía, recibe y guarda el correo de tus dominios. Lo instalas, corres epistle init, y te dice qué registros DNS publicar y después los comprueba.",
			features: [
				{
					name: "Funciona con tu programa de correo",
					text: "SMTP, IMAP, POP3 y JMAP, y calendarios y contactos básicos por CalDAV y CardDAV.",
					code: "epistle service enable jmap",
				},
				{
					name: "Correo firmado, llaves que cambian",
					text: "Firma con DKIM lo que envías y cambia la llave cada 90 días. En lo que llega comprueba SPF, DKIM, DMARC y ARC.",
					code: "epistle dkim rotate",
				},
				{
					name: "Comprueba a quién le entrega",
					text: "De fábrica comprueba el certificado del servidor al que entrega, y retiene el mensaje si no es válido.",
					code: "epistle queue show <id>",
				},
				{
					name: "Reglas contra el spam que puedes leer",
					text: "Listas grises, un filtro que aprende, reputación de quien envía y listas de bloqueo, cada una con su comando.",
					code: "epistle antispam",
				},
				{
					name: "Envía desde tu aplicación",
					text: "Una petición a la API, con una llave que solo puede enviar.",
					code: "POST /api/v1/send",
				},
				{
					name: "La base de datos no tiene red",
					text: "Corre en contenedores sin root, y epistle le habla por un socket en la misma máquina.",
					code: "epistle stack up",
				},
			],
			goodToKnow: {
				label: "Conviene saber",
				text: "No trae correo web: lees el correo en tu propio programa. El panel de administración es un proyecto aparte, todavía en desarrollo.",
			},
			status: "released",
			repo: "https://github.com/Glyndor/epistle",
			requirements: "Requiere Podman 6.2 o posterior y podup 6.0 o posterior.",
			components: [
				{
					name: "epistle-panel",
					description: lines.epistlePanel,
					repo: "https://github.com/Glyndor/epistle-panel",
					status: "inDevelopment",
				},
			],
		},
		authcore: {
			name: "authcore",
			tagline: "Inicio de sesión y sesiones para servicios en Go.",
			metaDescription:
				"authcore agrega cuentas a un programa Go: contraseñas, sesiones, llaves de API e inicio de sesión con Google, Apple, Microsoft, GitHub, Vercel o Discord.",
			summary:
				"authcore le agrega cuentas a un programa en Go: contraseñas, sesiones, llaves de API, códigos de una aplicación, e inicio de sesión con Google, Apple, Microsoft, GitHub, Vercel o Discord. Corre dentro de tu programa, sin servidor ni base de datos propios.",
			features: [
				{
					name: "Contraseñas",
					text: "Protegidas con Argon2id, con una política que rechaza las débiles.",
				},
				{
					name: "Sesiones",
					text: "Tokens firmados, que se renuevan con otro que cambia en cada uso.",
				},
				{
					name: "Llaves de API",
					text: "Guardas una huella, nunca la llave.",
				},
				{
					name: "Columnas que siguen privadas",
					text: "Cifra un valor y aun así puedes encontrarlo si lo buscas exacto.",
				},
			],
			goodToKnow: {
				label: "Conviene saber",
				text: "La conectas a tu propia base de datos y a tus propias rutas. Los demás proyectos de Glyndor todavía no la usan.",
			},
			status: "released",
			url: "https://pkg.go.dev/github.com/Glyndor/authcore",
			repo: "https://github.com/Glyndor/authcore",
		},
	},
	helmlyAgent: {
		name: "helmly-agent",
		tagline: lines.helmlyAgent,
		metaDescription:
			"helmly-agent es la parte de helmly que vive en cada servidor. Recibe órdenes por un túnel privado y corre solo las que firmó tu panel.",
		summary: "Recibe órdenes por un túnel privado y corre solo las que firmó tu panel.",
		features: [
			{
				name: "Comprueba antes de obedecer",
				text: "La firma, la hora y el servidor que nombra la orden.",
			},
			{
				name: "No arranca desprotegido",
				text: "Sin sus certificados se niega a correr.",
			},
			{
				name: "Cada cliente por separado",
				text: "Los contenedores de cada uno corren con un usuario distinto del sistema, sin root.",
			},
			{
				name: "Actualizaciones firmadas",
				text: "Comprueba cada versión nueva antes de instalarla.",
			},
		],
		goodToKnow: {
			label: "Conviene saber",
			text: "Corre como root, porque maneja el firewall y la red del servidor. Los contenedores que administra pueden salir a internet.",
		},
		status: "released",
		repo: "https://github.com/Glyndor/helmly-agent",
		componentOf: { name: "helmly", slug: "helmly" },
	},
	epistlePanel: {
		name: "epistle-panel",
		tagline: "Un panel web para epistle.",
		metaDescription:
			"epistle-panel maneja epistle desde el navegador: dominios, cuentas, la cola de envío, las entregas y las direcciones bloqueadas.",
		summary:
			"epistle-panel maneja epistle desde el navegador: dominios, cuentas, la cola de envío, las entregas y las direcciones bloqueadas. Corre al lado del servidor y habla con su API.",
		features: [
			{
				name: "Una puerta que no se ve",
				text: "A quien no es administrador le responde como si la página no existiera.",
			},
			{
				name: "Una llave propia",
				text: "epistle crea una llave de API solo para el panel.",
			},
			{
				name: "Secretos fuera de las variables",
				text: "Los lee de archivos, nunca de variables a la vista.",
			},
			{
				name: "Seis idiomas",
				text: "Cada administrador elige el suyo.",
			},
		],
		goodToKnow: {
			label: "Conviene saber",
			text: "Todavía no tiene una versión publicada, y no sirve para leer el correo.",
		},
		status: "inDevelopment",
		repo: "https://github.com/Glyndor/epistle-panel",
		componentOf: { name: "epistle", slug: "epistle" },
	},
	architecture,
	install,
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
		metaDescription:
			"Glyndor es un sitio estático sin cuentas, formularios, publicidad, comentarios ni cookies. Explica qué se mide y quién trata los datos.",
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
		tagline: "Código abierto, para servidores que administras tú.",
		madeWith: "Construido a la vista de todos en GitHub.",
		sections: {
			projects: "Proyectos",
			resources: "Recursos",
		},
		links: {
			github: "GitHub",
			documentation: "Documentación",
			architecture: "Arquitectura",
			install: "Instalar",
			privacy: "Privacidad",
		},
		copyright: "Glyndor. Publicado bajo la licencia MIT.",
	},
	language: {
		label: "Idioma",
	},
};
