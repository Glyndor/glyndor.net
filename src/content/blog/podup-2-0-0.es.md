---
urlSlug: podup-2-0-0
locale: es
title: "podup 2.0.0"
description: "podup 2.0.0 es una versión mayor: exec/run ahora tienen una terminal real, la detención de autostart está acotado, y un up interrumpido sale con código 130."
date: 2026-07-21
kind: release
project: podup
banner: ../../assets/og/blog/podup-2-0-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 2.0.0. Es una versión mayor con cuatro cambios incompatibles:

- **Incompatible:** `exec` y `run` ahora asignan una terminal real en Unix. Esto cambia el comportamiento de stdio de ambos comandos.
- **Incompatible:** la detención en modo servicio de autostart ahora está acotado por encima del tiempo de gracia más largo entre los servicios que se están deteniendo, en vez de poder durar más que eso.
- **Incompatible:** un `up` en primer plano ahora sale con código 130 al ser interrumpido. Antes salía con un código distinto.
- **Incompatible:** ahora se acepta la opción `--sig-proxy` de docker sin valor (sin `=valor`).

También en esta versión:

- Los volumes ahora se deduplican por target, manejando correctamente las etiquetas `!override` y `!reset`.
- Un contenedor unhealthy ahora puede disparar `x-podman-on-failure`.
- Los servicios ahora arrancan en cuanto sus propias dependencias están listas, en vez de esperar a todo su nivel de dependencias.

## Ejemplo

Con podup 8.3.0, `exec` abre una terminal salvo que pases `-T`, y Ctrl+C sobre un `up` en primer plano termina con 130:

```console
$ podup exec web tty
/dev/pts/0
$ podup exec -T web tty
not a tty
$ podup up web      # Ctrl+C
$ echo $?
130
```

Lista completa de cambios: [v1.13.0...v2.0.0](https://github.com/Glyndor/podup/compare/v1.13.0...v2.0.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
