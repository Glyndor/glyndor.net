---
urlSlug: podup-1-11-1
locale: es
title: "podup 1.11.1"
description: "Un solo sondeo de healthcheck cubre a los dependientes de un contenedor, el tar del contexto de build se transmite y las versiones traen un SBOM por target."
date: 2026-07-19
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-11-1.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.11.1. Tres cosas para destacar:

- El sondeo de healthcheck ahora se comparte: un contenedor con varios dependientes antes generaba un sondeo por cada uno. Ahora hay un solo sondeo para el contenedor, compartido entre todos.
- `up` ya no guarda en memoria el tar del build-context antes de enviarlo. Ahora se transmite.
- Cada archivo publicado ahora incluye un SBOM por target.

Lista completa de cambios: [v1.11.0...v1.11.1](https://github.com/Glyndor/podup/compare/v1.11.0...v1.11.1).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
