---
urlSlug: podup-1-3-0
locale: es
title: "podup 1.3.0"
description: "Podman 5 es la API mínima exigida, paridad CLI con docker-compose, etiquetas de propiedad en quadlet y una corrección que limita la lectura de secrets de build."
date: 2026-06-24
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-3-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.3.0. Lo más destacado:

- Corrección de seguridad: la lectura de un archivo de secret de build ahora tiene un tope de `MAX_FILE_BYTES`, cerrando una vía de lectura sin límite.
- Podman 5 ya es la API mínima exigida, y specgen sumó los campos health-on-failure y startup para estar a la par.
- La CLI ganó paridad con docker-compose en las opciones `run`, `logs`, `restart` y `events`.
- quadlet ahora pone etiquetas de propiedad en las units generadas y usa las claves nativas `Memory` y `AppArmor` en vez de traducirlas.
- Corregido: una espera bloqueante sobre un contenedor ya no se corta por el tiempo límite de lectura de 120 s: las esperas largas ahora lo sobreviven.
- Rendimiento: las cargas se transmiten sin copias, y stdout se bloquea una vez por flujo en vez de una vez por chunk.

Lista completa de cambios: [v1.2.0...v1.3.0](https://github.com/Glyndor/podup/compare/v1.2.0...v1.3.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
