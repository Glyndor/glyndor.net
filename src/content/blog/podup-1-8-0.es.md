---
urlSlug: podup-1-8-0
locale: es
title: "podup 1.8.0"
description: "Los nombres de réplicas escaladas ahora siempre llevan sufijo de índice, igual que docker/podman-compose."
date: 2026-06-29
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-8-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.8.0. Una corrección real:

- Los nombres de réplicas escaladas ahora siempre llevan sufijo de índice. Antes la primera réplica de un servicio escalado podía volver sin sufijo, inconsistente con el resto. Ahora el nombrado tiene paridad con docker/podman-compose.

El resto de esta versión es infraestructura de integración continua: un control de regresión nightly + en cada PR para la ruta de pruebas de Podman, con reintento en fallos transitorios, llevado de develop a main.

Lista completa de cambios: [v1.7.1...v1.8.0](https://github.com/Glyndor/podup/compare/v1.7.1...v1.8.0).
