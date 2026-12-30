// La página de instalación: /es/instalar. Los comandos, las huellas y los repositorios están en src/data/channels.ts.
export const install = {
	title: "Instalar el software de Glyndor",
	lead: "Elige un programa y copia el comando de tu sistema.",
	channelsTitle: "Los cinco canales",
	program: {
		legend: "Programa",
		notServed: "{channel} no sirve {program}.",
		leads: {
			podup: "Comandos para instalar podup. Necesita Podman 6.2.0 o uno más nuevo, no Podman 5.",
			podman: "Comandos para instalar Podman.",
			epistle: "Comandos para instalar epistle.",
		},
	},
	labels: {
		details: "Detalles",
		packages: "Qué sirve",
		updates: "Actualizaciones",
		check: "Comprobar la firma",
		fingerprint: "Huella de la clave",
		repository: "Repositorio",
	},
	channels: {
		apt: {
			systems: "Debian 13, Ubuntu 24.04 y 26.04; amd64 y arm64.",
			notes: "Debian 12 y Ubuntu 22.04 se rechazan: su glibc es más antigua de lo que necesitan los paquetes.",
			packages:
				"podup, podman y epistle. Al instalar podup se instala también el Podman que necesita.",
			updates:
				"apt mantiene los paquetes al día. El paquete del llavero también instala glyndor-upgrade.timer, que corre cada día y actualiza solo los paquetes de este archivo. Para apagarlo, ejecuta sudo systemctl disable --now glyndor-upgrade.timer; la elección sobrevive a las actualizaciones.",
			check: "El instalador compara la clave del archivo con la huella de abajo antes de confiar en ella. Para comprobarla tú, ejecuta los dos bloques; la huella tiene que coincidir exactamente. No instales el paquete del llavero con apt: ejecuta el comando de instalación, que deja listo el temporizador de actualizaciones.",
		},
		rpm: {
			systems:
				"Fedora, familia RHEL, Amazon Linux, openSUSE; x86_64 (aarch64 compilado, sin probar).",
			notes: "Probado: Fedora 44 y 45, AlmaLinux 9 y 10, Rocky Linux 9, CentOS Stream 9 y 10, Oracle Linux 9, Amazon Linux 2023, openSUSE Leap 16.1 y Tumbleweed. RHEL 9 y 10 usan los mismos repositorios, pero no están probados.",
			packages: "podup, podman y epistle.",
			updates:
				"En Fedora, RHEL y Amazon Linux: sudo dnf upgrade --refresh podup podman epistle. En openSUSE: sudo zypper refresh glyndor y después sudo zypper update podup podman epistle. Nombra solo los programas que instalaste.",
			check: "El script comprueba la huella de la clave antes de importar nada. Para comprobarla tú, descarga la clave y compara su huella con la de abajo.",
		},
		pacman: {
			systems: "Arch Linux; solo x86_64.",
			notes: "Arch no tiene un puerto oficial para aarch64, así que no se compila nada para esa arquitectura.",
			packages:
				"podman, podman-docker, podup y epistle. helmly-agent, helmly y epistle-panel llegarán cuando publiquen un paquete.",
			updates:
				"Actualiza con sudo pacman -Syu. El repositorio reemplaza netavark y aardvark-dns de Arch, y ese reemplazo necesita una actualización completa: una parcial (pacman -Sy con un solo paquete) falla en un equipo con el Podman de Arch.",
			check: "El script agrega la clave del repositorio al llavero de pacman. Para comprobarla tú, compara la huella de abajo antes de confiar en la clave. La única firma que pacman comprueba en tu equipo es la Ed25519: pacman aún no puede comprobar una firma poscuántica. El script viene del mismo almacenamiento que los paquetes, así que léelo antes o da los pasos a mano.",
		},
		homebrew: {
			systems: "macOS y Linux; x86_64 y arm64.",
			notes: "En macOS, inicia antes un podman machine. En Linux, instala Podman por separado.",
			packages: "Solo podup.",
			updates:
				"brew upgrade trae las versiones nuevas. El tap revisa cada hora, así que una versión suele llegar en pocas horas.",
			check: "La suma de comprobación de la fórmula viene de un archivo SHA256SUMS que el tap verificó contra la clave Ed25519 de publicación de la organización, no del archivo de la versión. Para comprobar una versión, compara los valores sha256 de Formula/podup.rb con el archivo SHA256SUMS de esa versión de podup. El README del tap no publica la huella de esa clave.",
		},
		scoop: {
			systems: "Windows; x86_64 y arm64.",
			notes: "Inicia antes un podman machine. El binario de Windows no está firmado con Authenticode, y se ha informado de que Smart App Control lo bloquea.",
			packages: "Solo podup.",
			updates:
				"Ejecuta scoop update y después scoop update podup. Por sí solo, scoop update podup puede decir que tu versión actual es la última hasta que Scoop actualice el bucket, lo que hace cada hora.",
			check: "Igual que con el tap de Homebrew, el hash viene de un archivo SHA256SUMS verificado contra la clave Ed25519 de publicación. Para comprobar una versión, compara los valores hash de bucket/podup.json con el archivo SHA256SUMS de esa versión de podup.",
		},
	},
	withoutScript: {
		text: "Los comandos de apt, rpm y pacman ejecutan un script del servidor de Glyndor; Homebrew y Scoop no ejecutan ninguno. Para hacer los pasos tú mismo, lee el README del canal:",
		linkHint: "pasos a mano",
	},
};
