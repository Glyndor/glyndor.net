---
urlSlug: epistle-0-12-3
locale: es
title: "epistle 0.12.3"
description: "epistle init guiado, sonda externa del reloj e inicio con token más estricto."
date: 2026-10-26
kind: release
project: epistle
---

## Antes de actualizar

- El inicio de sesión por token de un proveedor externo pide un `email` verificado que sea la dirección de la cuenta, y por defecto una cuenta con TOTP ya no entra así.
- Se rechazan los dominios de una sola etiqueta como `localhost`: corre `epistle config-check` antes de reiniciar.
- WebDAV, la API de gestión y autoconfig solo se publican en `127.0.0.1`.
- Un `max_message_size` menor de 64 KiB sube a 64 KiB, y un nombre de script ManageSieve que empiece por `~sha256-` ya no es válido.
- Pide podup 5.14.0.

## Novedades

Un `epistle init` guiado, una sonda externa del reloj, un registro para reanudar migraciones IMAP, vencimiento legible de claves de API y topes de memoria en POP3, WebDAV y CalDAV.
