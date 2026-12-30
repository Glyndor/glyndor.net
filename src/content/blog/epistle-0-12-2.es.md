---
urlSlug: epistle-0-12-2
locale: es
title: "epistle 0.12.2"
description: "Se cierran huecos de inicio de sesión y de aislamiento, y llegan scripts Sieve por JMAP."
date: 2026-10-20
kind: release
project: epistle
---

## Antes de actualizar

- Todas las formas de iniciar sesión aplican las reglas de la cuenta: se rechazan las cuentas deshabilitadas y SCRAM rechaza las que tienen TOTP.
- Las claves limitadas con `--domain` solo ven su inquilino. Si emitiste claves así, rótalas.
- Los scripts Sieve que piden una extensión desconocida siguen corriendo, pero no se pueden guardar sin corregirlos. Algunos nombres de script dejan de listarse, una cuenta con más de 50 no puede agregar otro, las cabeceras se comparan tratando varios blancos como un espacio y se rechaza el correo con más de 9.900 campos de cabecera.
- IMAP, POP3, ManageSieve y HTTP limitan las conexiones de un mismo cliente y cierran a los 60 segundos la que no inició sesión. Detrás de un proxy o NAT, sube los topes con `epistle limits`.

## Novedades

Scripts Sieve por JMAP, aprendizaje con el correo que mueves a y desde Junk, `epistle dns provider check` y límites por defecto. El servidor quita los encabezados de confianza que traiga un remitente.
