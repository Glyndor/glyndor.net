// The page on how the projects connect: /architecture.
export const architecture = {
	title: "Cómo encaja todo",
	lead: "Qué habla con qué en un servidor que usa Glyndor, cómo demuestra cada lado quién es, y qué pasa cuando algo no cuadra.",
	connections: {
		title: "Las conexiones",
		// Said by a screen reader in place of the arrow.
		to: "a",
		nodes: {
			application: "tu aplicación",
			database: "su base de datos",
			server: "el servidor",
		},
		groups: { mail: "Contenedores y correo", servers: "Servidores", alone: "Por su cuenta" },
		podupPodman:
			"Le pide crear redes, secretos y contenedores, por un socket local. No acepta una dirección remota.",
		epistlePodup:
			"Usa podup para arrancar el correo, la base de datos y el antivirus, con un usuario que no es root.",
		epistleDatabase:
			"Por un socket en la misma máquina. La base de datos no tiene red, así que nadie más la alcanza.",
		panelEpistle:
			"Por la API, dentro de la misma máquina, con una llave hecha solo para el panel. Sin llave, o con una equivocada, la API responde 401.",
		applicationEpistle:
			"Por la API, con una llave que limitas a enviar, a un dominio o a ciertas direcciones. Ponle HTTPS por delante.",
		helmlyAgent:
			"Por un túnel WireGuard, con un certificado en cada lado y una firma en cada orden. Una orden repetida, para otro servidor o de más de 30 segundos se rechaza.",
		agentServer:
			"Cambia el firewall, los túneles y los contenedores. Revisa cada archivo de compose antes de correrlo.",
		authcore: "Vive dentro de tu programa en Go y no se conecta a nada por sí sola.",
	},
	layers: {
		title: "Qué frena cada capa",
		text: "De afuera hacia adentro. La última columna dice si viene puesta o si la activas tú.",
		columns: { layer: "Capa", stops: "Qué frena", who: "Quién la pone", start: "Viene puesta" },
		rows: [
			{
				layer: "Paquetes firmados",
				stops: "Un paquete que alguien cambió en el camino",
				who: "Repositorios apt, rpm y pacman",
				start: "Sí",
			},
			{
				layer: "Sin root",
				stops: "Que quien se salga de un contenedor tome control de la máquina",
				who: "podup, epistle",
				start: "Sí, si corres podup con un usuario normal",
			},
			{
				layer: "Menos privilegios",
				stops: "Un proceso que cambia sus propios archivos o se queda con todos los recursos",
				who: "epistle; podup con su perfil protegido",
				start: "En epistle sí, en podup cuando lo pides",
			},
			{
				layer: "Sin red",
				stops: "Una conexión a la base de datos desde cualquier otro lado",
				who: "epistle",
				start: "Sí",
			},
			{
				layer: "Lista de destinos",
				stops: "Un servicio que manda datos a donde no debe",
				who: "podup",
				start: "La activas tú",
			},
			{
				layer: "Filtro en la entrada",
				stops: "Peticiones que no cumplen tus reglas",
				who: "podup",
				start: "Lo activas tú",
			},
			{
				layer: "Secretos aparte",
				stops: "Una contraseña que cualquiera lee en un archivo o una variable",
				who: "podup, epistle",
				start: "En epistle sí; en podup, cuando los declaras como secretos",
			},
			{
				layer: "Correo cifrado en disco",
				stops: "Alguien que se lleva el disco",
				who: "epistle",
				start: "Lo activas tú",
			},
		],
	},
	steps: {
		title: "Paso a paso",
		mail: {
			title: "De un servidor vacío a tu propio correo.",
			note: "En Debian 13 o Ubuntu 24.04 y 26.04, con un dominio tuyo. Tu proveedor tiene que dejar abiertos los puertos 25, 465, 587, 993 y 995.",
			items: [
				{
					label: "Instalar.",
					commands: ["curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh"],
				},
				{ label: "Contestar unas preguntas.", commands: ["sudo epistle init"] },
				{ label: "Arrancarlo.", commands: ["sudo epistle stack up"] },
				{
					label: "Crear una cuenta.",
					commands: ["sudo epistle account add alice --address alice@example.org"],
				},
				{
					label: "Ver qué registros DNS publicar.",
					commands: ["sudo epistle dns-records"],
				},
				{ label: "Comprobarlos.", commands: ["sudo epistle verify-dns"] },
			],
		},
		service: {
			title: "De tu archivo de compose a un servicio protegido.",
			items: [
				{
					label: "Instalar.",
					commands: ["curl -fsSL https://apt.glyndor.net/install/podup | sudo sh"],
				},
				{
					label: "Activar el socket de Podman para tu usuario.",
					commands: ["systemctl --user enable --now podman.socket"],
				},
				{ label: "Ver qué deja abierto tu archivo.", commands: ["podup audit"] },
				{
					label: "Agregarle una línea al servicio.",
					fileLine: "x-podup-profile: hardened",
				},
				{ label: "Arrancarlo.", commands: ["podup up -d"] },
				{
					label: "Hacer que vuelva después de un reinicio.",
					commands: ["sudo loginctl enable-linger $USER", "podup autostart install"],
				},
			],
		},
	},
	next: {
		title: "Lo que sigue (planeado)",
		text: "helmly va a manejar podup y epistle en cada servidor. Hoy se instalan y se manejan por separado.",
	},
	limits: {
		title: "Límites",
		items: [
			"podup no juzga tu archivo de compose: corre lo que el archivo pide.",
			"helmly-agent corre como root, y los contenedores que administra pueden salir a internet.",
			"Ninguna empresa externa ha auditado estos proyectos.",
		],
	},
};
