---
urlSlug: podup-1-7-0
locale: es
title: "podup 1.7.0"
description: "Un barrido de correcciones de 220 hallazgos en todo el CLI, más operaciones de ciclo de vida en paralelo, salida de progreso y mejor presentación de las tablas."
date: 2026-06-29
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-7-0.es.png
contributors: ["Jaro-c", "dependabot[bot]"]
---

Salió podup 1.7.0. Esta versión integra una ronda amplia de correcciones: 220 hallazgos verificados en toda la superficie del CLI (réplicas, política de reinicio, profiles, señales, watch, volúmenes, redes, update, creación de contenedores, build, formato de salida, archivos env, lectura de compose, ciclo de vida up/down, run/exec/cp, mensajes de error, opciones de la línea de comandos, y más), cada área corregida y verificada por separado.

Algunos cambios concretos más allá del barrido:

- `stats` sumó las opciones `--format`, `--all` y `--no-trunc`, y ahora trunca nombres de contenedor largos.
- Las operaciones de ciclo de vida independientes dentro del mismo nivel de dependencia ahora corren en paralelo en vez de secuencialmente.
- Los comandos de ciclo de vida (up/down y similares) ahora reportan éxito y progreso mientras trabajan, en vez de quedarse en silencio hasta terminar.
- Las tablas de `ls`, `ps` e `images` ahora ajustan y truncan columnas según su contenido en vez de usar anchos fijos.

Lista completa de cambios: [v1.6.0...v1.7.0](https://github.com/Glyndor/podup/compare/v1.6.0...v1.7.0).
