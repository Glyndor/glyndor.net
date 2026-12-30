---
urlSlug: epistle-0-14-0
locale: es
title: "epistle 0.14.0"
description: "Administra alias por la API; pide podup 6.0.0 y Podman 6.2.0."
date: 2026-11-25
kind: release
project: epistle
---

## Antes de actualizar

Ya no se admiten Podman 5 ni podup 5: `apt upgrade` instala podup 6 y Podman 6.2.0. Las tablas `[[alias]]` solo siembran `address-aliases.toml`, así que cambia los alias con `epistle alias` o con la API.

## Novedades

Rutas para alias, reinicio automático de los servicios cuyo chequeo de salud falla, un `restore` que no escribe el volcado en ningún archivo y un aviso de seguridad de una dependencia resuelto.
