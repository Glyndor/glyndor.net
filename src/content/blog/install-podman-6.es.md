---
urlSlug: instalar-podman-6
locale: es
title: "Instala Podman 6: Debian, Ubuntu, Fedora, openSUSE"
description: "Instalar Podman 6 en Debian 13, Ubuntu 24.04 y 26.04, Fedora, openSUSE Leap o Arch: un comando, cómo comprobarlo, actualizarlo y volver atrás."
date: 2026-12-29
project: podman
kind: guide
---

Para instalar Podman 6 en Debian 13 o Ubuntu basta un comando del repositorio de Glyndor, que empaqueta el Podman estable más nuevo. Fedora, openSUSE y Arch tienen su propia línea más abajo.

```sh
curl -fsSL https://apt.glyndor.net/install/podman | sudo sh
```

*Versiones comprobadas el 29 de diciembre de 2026.*

## Mira qué trae tu sistema

| Sistema | Podman de la distribución | Podman de Glyndor |
|---|---|---|
| Debian 13 | 5.4.2 | 6.2.1+r9 |
| Ubuntu 24.04 | 4.9.3 | 6.2.1+r9 |
| Ubuntu 26.04 | 5.7.0 | 6.2.1+r9 |
| Fedora 44 | 5.8.11 | 6.2.1+r9 |
| Fedora 45 | 6.2.1 | 6.2.1+r9 |
| openSUSE Leap 16.1 | 5.8.2 | 6.2.1+r9 |
| openSUSE Tumbleweed | 6.2.1 | 6.2.1+r9 |
| Arch Linux | 6.2.1 | 6.2.1+r9 |

`+r9` es la revisión de empaquetado de Glyndor.

## Decide si te conviene

Cambia si necesitas Podman 6 y tu fila muestra 4 o 5, por ejemplo para correr proyectos Compose con [podup](https://github.com/Glyndor/podup), que exige 6.2.0 o más nuevo.

En Fedora 45, Tumbleweed y Arch ya tienes la 6.2.1, así que ganas poco. Si tu versión hace lo que necesitas, quédate con ella: viene de tu distribución y no tienes que confiar en otro repositorio.

Revisa algo antes. El netavark nuevo solo funciona con nftables. Si tu `containers.conf` tiene `firewall_driver = "iptables"`, los contenedores en una red bridge van a fallar con `Must provide a valid firewall backend, got iptables`. Borra esa línea o cámbiala a `nftables`.

## Si ya tienes contenedores

Pasar de Podman 4 o 5 a 6 cambia cosas por debajo de tus contenedores. Según las [notas de la versión 6.0](https://github.com/containers/podman/releases/tag/v6.0.0), Podman intenta pasar una base BoltDB antigua a SQLite al arrancar, y ya no hay soporte para redes CNI, iptables ni cgroups v1. Mira antes de cambiar nada:

```sh
podman info --format '{{.Host.DatabaseBackend}}'
podman info --format '{{.Host.NetworkBackend}}'
podman info --format '{{.Host.CgroupsVersion}}'
```

Podman 6 espera `sqlite`, `netavark` y `v2`. `boltdb` es lo que intenta migrar solo. Si sale `cni` o `v1`, resuélvelo primero.

Después copia los volúmenes que te importan, con los nombres de los tuyos:

```sh
podman volume ls
podman volume export shop_redis-data -o shop_redis-data.tar
```

## Instala en Debian 13 y Ubuntu 24.04 o 26.04

```sh
curl -fsSL https://apt.glyndor.net/install/podman | sudo sh
```

El script agrega el repositorio apt de Glyndor, compara la llave de firma con la huella publicada e instala el paquete. Si ya tienes el Podman de la distribución, lo reemplaza, y apt quita sus paquetes `netavark`, `aardvark-dns`, `passt`, `podman-remote` y `golang-github-containers-common`, porque el paquete nuevo los cubre.

El script necesita `curl` y `ca-certificates`. Un contenedor mínimo no trae ninguno, ni `sudo`. Allí, como root, instálalos primero y corre el comando sin `sudo`:

```sh
apt-get update && apt-get install -y ca-certificates curl
```

Ubuntu 22.04 y Debian 12 quedan por fuera: su biblioteca C es muy vieja.

## Instala en Fedora

```sh
curl -fsSL https://rpm.glyndor.net/install/podman | sudo sh
```

Sirve en un sistema limpio y en uno que ya tiene el Podman de Fedora. En el segundo caso se reemplaza el que estaba, y se quitan `netavark` y `aardvark-dns` porque el paquete nuevo los incluye.

El mismo instalador atiende la familia RHEL y Amazon Linux; mira el [repositorio rpm](/es/instalar#rpm).

## Instala en openSUSE Leap 16.1 o Tumbleweed

```sh
curl -fsSL https://rpm.glyndor.net/install/podman | sudo sh
```

Agrega un repositorio llamado `glyndor`, instala Podman encima del de la distribución y quita sus paquetes `netavark` y `aardvark-dns`.

## Instala en Arch Linux

```sh
curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podman | sudo sh
```

No quites la opción `--user-agent`, o el repositorio no responde. Ten esto presente antes de dar Enter: el script ejecuta `pacman -Syu`, así que **actualiza todo el sistema**, no solo Podman. También agrega un bloque `[glyndor]` en `/etc/pacman.conf` y guarda una copia del archivo anterior. Puedes leer el script y hacer los mismos pasos a mano desde la [página del repositorio pacman](/es/instalar#pacman).

## Lee antes el script, si quieres

Pasar un script directo a `sudo sh` pide confianza. Puedes bajarlo, leerlo y después ejecutarlo. En Fedora y openSUSE:

```sh
curl -fsSL https://rpm.glyndor.net/install/podman -o install-podman.sh
less install-podman.sh
sudo sh install-podman.sh
```

Hay paquetes para Intel/AMD de 64 bits y ARM de 64 bits en Debian, Ubuntu y los sistemas rpm, y solo para `x86_64` en Arch. En Debian y Ubuntu, la [página del repositorio apt](/es/instalar#apt) explica cómo revisar a mano la llave de firma.

## Comprueba qué quedó

```sh
podman --version
```

Debes ver `podman version 6.2.1`. Para saber de qué paquete salió, en Debian y Ubuntu:

```sh
apt-cache policy podman
```

En Fedora y openSUSE, busca `glyndor` en el número de versión:

```sh
rpm -q podman
```

En Arch debe salir `6.2.1+r9-1`:

```sh
pacman -Q podman
```

En Arch, `pacman -Q netavark` también responde con el paquete `podman`, que lo provee. No es un sobrante.

## Mantenlo al día

En Debian y Ubuntu, una actualización normal trae las versiones nuevas:

```sh
sudo apt-get update && sudo apt-get upgrade
```

En máquinas con systemd hay además un temporizador diario que actualiza solo los paquetes de Glyndor. Para apagarlo:

```sh
sudo systemctl disable --now glyndor-upgrade.timer
```

En Fedora:

```sh
sudo dnf upgrade --refresh podman
```

En openSUSE:

```sh
sudo zypper refresh glyndor
sudo zypper update podman
```

En Arch basta con `sudo pacman -Syu`.

## Vuelve al Podman de tu distribución

Quitar el repositorio no alcanza: el paquete nuevo sigue instalado hasta que pidas el anterior.

### Debian y Ubuntu

```sh
sudo rm /etc/apt/sources.list.d/glyndor.sources /usr/share/keyrings/glyndor.gpg
sudo apt-get update
apt-cache madison podman
```

Después instala la versión exacta que muestre el último comando. En Ubuntu 26.04:

```sh
sudo apt-get install --allow-downgrades podman=5.7.0+ds2-3build1
```

Sin `=versión`, apt dice que no hay nada que hacer y deja la 6.2.1.

### Fedora

```sh
sudo rm /etc/yum.repos.d/glyndor.repo /etc/pki/rpm-gpg/RPM-GPG-KEY-glyndor
sudo dnf distro-sync podman
```

En Fedora 44 esto devuelve la 5.8.11, con su `netavark` y su `aardvark-dns`.

### openSUSE Leap

```sh
sudo zypper removerepo glyndor
zypper search -s -x podman
sudo zypper install --oldpackage podman=5.8.2-160100.2.3
sudo rm /etc/zypp/vendors.d/glyndor /etc/pki/rpm-gpg/RPM-GPG-KEY-glyndor
```

Usa la versión que la búsqueda muestre para el repositorio de openSUSE.

### openSUSE Tumbleweed

```sh
sudo rm /etc/zypp/repos.d/glyndor.repo /etc/zypp/vendors.d/glyndor /etc/pki/rpm-gpg/RPM-GPG-KEY-glyndor
sudo zypper install --allow-downgrade --allow-vendor-change podman netavark aardvark-dns
```

### Arch

Primero borra a mano el bloque `[glyndor]` de `/etc/pacman.conf`. El instalador dejó `/etc/pacman.conf.glyndor-backup`, el archivo como estaba antes; restáuralo solo si desde entonces no cambiaste nada más. Después:

```sh
sudo pacman -Sy podman netavark aardvark-dns
sudo pacman -Rns glyndor-keyring
sudo pacman-key -d 4C48E135D4C0454F2399CB3A0707655C657AF921
```

Quedas en la 6.2.1-1 de Arch.
