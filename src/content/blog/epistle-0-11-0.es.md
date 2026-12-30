---
urlSlug: epistle-0-11-0
locale: es
title: "epistle 0.11.0"
description: "Un solo camino de envío para API y JMAP, actualizaciones seguras y un stack endurecido."
date: 2026-10-13
kind: release
project: epistle
---

## Antes de actualizar

Namecheap ahora pide `[dns] client_ip`. PostgreSQL 18 es el mínimo; `epistle db upgrade` lo sube. Se rechazan envíos con un `From` que la cuenta no posee, y las rutas HTTP y JMAP exigen los permisos de la clave y el estado de la cuenta.

## Novedades

Sincronización incremental y avisos en JMAP, actualizaciones con marcha atrás, un stack de contenedores endurecido, una CLI coherente `epistle <resource> <action>` con `--json` y muchas correcciones de correo y de proveedores DNS.
