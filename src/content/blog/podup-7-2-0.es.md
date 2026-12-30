---
urlSlug: podup-7-2-0
locale: es
title: "podup 7.2.0"
description: "Salida por dominio, un perfil endurecido y severidades en audit; 7.0 cambió los builds multiplataforma y el entorno de Quadlet."
date: 2026-12-25
kind: release
ownPage: true
project: podup
---

Salió podup 7.2.0. Agrega tres cosas a un archivo Compose: un proxy que limita a qué dominios puede llegar un servicio, un perfil que completa valores seguros por defecto, y hallazgos de audit con severidades. Esta entrada cubre las versiones de 7.0.0 a 7.2.0. Lee las secciones de actualización antes de instalar.

## Agregado en 7.2.0

- **Salida por dominio.** Un servicio que declara `x-podup-egress` solo puede conectarse a los hosts que su lista nombra. podup genera un proxy para él, llamado `<service>-egress`, y ese proxy es el único contenedor con ruta hacia afuera. Cada red que nombra el servicio debe estar declarada con `internal: true`, o el archivo se rechaza al cargarlo. Una entrada `tcp:` reenvía un único destino sin las variables del proxy.
- **Perfil endurecido.** `x-podup-profile: hardened` completa las claves que un servicio deja fuera: una raíz de solo lectura con `/tmp` de 64 MiB, `cap_drop: [ALL]`, `no-new-privileges:true`, un límite de memoria de 512 MiB, una CPU, 256 procesos, `restart: on-failure:3` e `init: true`. Un valor que escribe el archivo siempre gana, incluso `false`.
- **Severidades en audit.** Cada hallazgo de `podup audit` tiene un nivel: `critical`, `high`, `medium` o `low`. `--fail-on NIVEL` sale con 1 en ese nivel o superior. `x-podup-private-ports` nombra puertos del contenedor que no deben publicarse en el host, en ninguna dirección.
- **Dependientes reiniciados.** Cuando `up` reemplaza un servicio, cada dependiente en ejecución que declara `depends_on: {<service>: {restart: true}}` también se reinicia.

## Cambiado en 7.0.0 que puede pedir una edición

- Un build que nombra más de una plataforma ahora falla, en `build` y en `up`. Deja una sola plataforma, o construye cada una con su propia etiqueta. Una exportación a Quadlet sigue usando la primera plataforma de la lista.
- Una exportación a Quadlet saca los valores de entorno de las units. Van a `<project>-<service>.podup.env`, junto a las units, y ese archivo tiene que quedarse con ellas. Vuelve a instalar el autostart para sacar los valores de las units que escribió una versión anterior. Un podup anterior no borra ese archivo al desinstalar.
- `build.isolation` se envía a Podman, así que un nombre que Podman no acepta hace fallar el build.

## Cambiado en 7.2.0 que puede pedir una edición

- Un archivo Compose con U+0085, U+2028 o U+2029 fuera de comillas ya no carga, los comentarios incluidos. Pon el texto entre comillas, o escribe el carácter como `\N`, `\L` o `\P`. `grep -nP '[\x{85}\x{2028}\x{2029}]' compose.yaml` los encuentra.
- Un puerto sin dirección de host, como `ports: ["9000"]`, ahora cuenta como publicado en todas las interfaces, y `audit --strict` falla por él. Escribe `ports: ["127.0.0.1::9000"]` para dejarlo en loopback.
- `up` reinicia los dependientes descritos arriba. `up --no-deps` lo desactiva.
- `--remove-orphans` conserva las réplicas escaladas. Baja el número con `podup scale SERVICE=N` para quitarlas.

## Arreglado desde 7.0.0

7.0.1 subió dependencias que tenían avisos de seguridad. 7.0.3 hizo que `up --wait` falle con el código de salida de un servicio que termina, cuando el intervalo del healthcheck es de 150 ms o menos. 7.1.0 agregó `PODUP_SOCKET_TIMEOUT` y hizo que `up` aguante un socket de Podman que responde tarde. Ninguna de estas versiones cambia tus archivos ni tus comandos.

## Instalar o actualizar

podup necesita Podman 6.2.0 o uno más nuevo. En Debian y Ubuntu, el instalador agrega el repositorio apt firmado de Glyndor e instala podup como paquete, así que `apt upgrade` lo mantiene al día:

```sh
curl -fsSL https://apt.glyndor.net/install/podup | sudo sh
```

En macOS, `brew install glyndor/tap/podup` lo instala. La [página de podup](/es/proyectos/podup) lista las otras plataformas.
