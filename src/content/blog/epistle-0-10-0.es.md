---
urlSlug: epistle-0-10-0
locale: es
title: "epistle 0.10.0"
description: "Opera con comandos en vez de editar mail.toml."
date: 2026-10-11
kind: release
project: epistle
---

## Antes de actualizar

`epistle oauth-keygen` escribe el par de claves en el archivo que das con `--out` y ya no imprime la privada. Los registros nombran las cuentas con un seudónimo; `epistle account find-log-id` lo traduce.

## Novedades

`epistle status`, `check` y un comando por recurso editan `mail.toml`. Hay `epistle probe` y rotación más segura de DKIM, TLS y claves de API. Las credenciales a proveedores DNS y OIDC viajan solo por `https`.
