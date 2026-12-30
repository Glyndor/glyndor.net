---
urlSlug: podup-1-13-0
locale: es
title: "podup 1.13.0"
description: "Quadlet descubre y fusiona overrides de compose; correcciones de la opción sin TTY, .containerignore, descargas que fallaban en silencio y logs colgados al cerrar el pipe."
date: 2026-07-20
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-13-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.13.0. Algunas cosas para destacar:

- Quadlet ahora descubre y fusiona el archivo de override de compose automáticamente, y fusiona `networks`, `sysctls`, `dns` y `env_file` en vez de reemplazarlos.
- `run` y `exec` aceptan ambas grafías de la opción sin TTY.
- `.containerignore` ahora se lee por separado, en vez de unirse con `.dockerignore`.
- Una descarga que libpod rechazaba antes salía con código 0 en silencio; ahora se reporta como fallo.
- `logs` se quedaba colgado cuando el lector cerraba el pipe; ahora termina correctamente.

Lista completa de cambios: [v1.12.0...v1.13.0](https://github.com/Glyndor/podup/compare/v1.12.0...v1.13.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
