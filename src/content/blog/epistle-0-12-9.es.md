---
urlSlug: epistle-0-12-9
locale: es
title: "epistle 0.12.9"
description: "Interruptores de envío y recepción por cuenta y roles por dominio."
date: 2026-11-13
kind: release
project: epistle
---

## Antes de actualizar

Se rechazan archivos de claves y de respuestas que otros puedan leer: ponlos en `0600`. Una clave de API sin el permiso de una ruta ahora recibe `403` en lugar de `401`.

## Novedades

Interruptores de envío y recepción, un rol por dominio (`full`, `send-only` o `receive-only`), un `dns lockdown` más amplio, `--no-restart` con `epistle stack apply` y topes a lo que IMAP, WebDAV, la API y los servidores remotos pueden gastar.
