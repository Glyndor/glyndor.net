---
urlSlug: epistle-0-19-2
locale: es
title: "epistle 0.19.2"
description: "Las sesiones se cierran al cambiar la credencial y los borrados archivan primero el correo en retención."
date: 2026-12-28
kind: release
project: epistle
---

## Antes de actualizar

- Un cambio de contraseña, segundo factor o clave de aplicación, o una suspensión, cierra todas las sesiones abiertas con la credencial anterior, así que los clientes vuelven a entrar. Las claves de API no cambian y los cambios de contraseña en LDAP no se ven.
- El extremo de `[antispam_llm]` debe ser `https` o `http` local; en red privada pide `allow_private_endpoint = true`. La próxima versión menor no arrancará sin eso.
- Con retención, si falla el archivado no se borra.

## Novedades

`epistle account sign-out NAME` cierra las sesiones que guarda el servidor. El filtro de URL en DNSBL lee las partes de texto decodificadas. En seguridad: las sesiones y tokens viejos ya no siguen válidos y el clasificador ya no envía su clave por `http` a cualquier dirección.
