---
urlSlug: podup-1-1-0
locale: es
title: "podup 1.1.0"
description: "podup alcanza paridad total de opciones de línea de comandos con docker-compose, suma soporte nativo de libpod y varios comandos nuevos, y corrige la red por defecto."
date: 2026-06-19
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-1-0.es.png
contributors: ["Jaro-c", "dependabot[bot]"]
---

Salió podup 1.1.0. Esta es la versión donde cierra la épica de paridad CLI con docker-compose: podup ahora cubre las opciones de prácticamente todos los comandos de compose.

Algunas cosas para destacar:

- `-t`/`--timeout` llegó a `up`, `down`, `stop` y `restart`.
- `exec` sumó `-e`/`-u`/`-w`/`--privileged`/`-d`/`--index`.
- `build` sumó `--no-cache`/`--pull`/`--build-arg`/`-q`, y `ps`/`images` recibieron sus opciones de salida (incluido `ps -a`).
- `up --scale` más un subcomando `scale` independiente.
- Comandos nuevos que completan el conjunto: `create`, `ls`, `stats`, `push`, `wait`, `commit`, `export`, `events`, `attach`, `volumes`.
- Endpoints nativos de libpod: comprobación previa de versión, reinicio atómico y un diagnóstico de enlaces.
- `config` sumó `--no-interpolate` y `--resolve-image-digests`.
- Ahora se sintetiza una red por defecto para los servicios sin bloque `networks:` explícito: una corrección de comportamiento, no solo una opción.

## Ejemplo

Lleva un servicio a tres contenedores, con podup 8.3.0:

```console
$ podup scale web=3
$ podup ps
NAME            IMAGE                      SERVICE CREATED       STATUS PORTS
gnexample-web-1 docker.io/library/alpine:3 web     3 seconds ago Up 3s
gnexample-web-2 docker.io/library/alpine:3 web     1 second ago  Up 0s
gnexample-web-3 docker.io/library/alpine:3 web     1 second ago  Up 0s
```

Lista completa de cambios: [v1.0.0...v1.1.0](https://github.com/Glyndor/podup/compare/v1.0.0...v1.1.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
