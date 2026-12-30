---
urlSlug: epistle-0-15-0
locale: es
title: "epistle 0.15.0"
description: "Los permisos de las claves se dividen entre gestión y correo."
date: 2026-11-27
kind: release
project: epistle
---

## Antes de actualizar

- Los permisos son ahora `manage:read`, `manage:write`, `mail:read` y `mail:write`; las claves viejas conservan su alcance. Desde 0.17.0 `stack update` rechazará un stack que aún use `read` o `write`: sepáralos con `epistle api-key set`.
- Volver a 0.14.0: esa versión rechaza las claves que no sabe expresar hasta que regreses a 0.15.0. Si 0.14.0 cambia el archivo de claves mientras tanto, hay que crearlas de nuevo. Un stack con un escucha `jmap`, `scim` u `oauth` o con `[api] surfaces` no se revierte hasta que los quites.
- Quitar una cuenta junto con su cola descarta los mensajes que esa cuenta envió, no los que solo nombran su dirección como remitente.
- Se rechaza con `400` un mensaje vacío.
- Los envíos por JMAP se revisan como los de la API.
- Se rechaza un envío si no se puede comprobar el tope de destinatarios nuevos.

## Novedades

Hay rutas nuevas para registros DNS, la cola de entrega, bloqueos y salud. JMAP, SCIM y las concesiones OAuth pueden escuchar en sus propios puertos, y las credenciales se vuelven a comprobar cuando llega el cuerpo de la petición.
