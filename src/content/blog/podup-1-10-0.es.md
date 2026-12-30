---
urlSlug: podup-1-10-0
locale: es
title: "podup 1.10.0"
description: "El modo servicio ahora soporta autostart con quadlet, y hay una guía nueva que cubre los dos modos de arranque automático sin root."
date: 2026-07-17
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-10-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.10.0. Una cosa para destacar:

- El modo servicio ahora soporta autostart con quadlet: es el equivalente en podup a un servicio de systemd para un stack de compose, en Podman sin root. Tu stack puede volver a levantarse al arrancar o al iniciar sesión, sin daemon como root.
- Documentación nueva: una guía de arranque automático sin root que cubre los dos modos, para que elijas el que encaje con tu instalación.

Lista completa de cambios: [v1.9.3...v1.10.0](https://github.com/Glyndor/podup/compare/v1.9.3...v1.10.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
