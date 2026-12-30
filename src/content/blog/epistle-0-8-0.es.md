---
urlSlug: epistle-0-8-0
locale: es
title: "epistle 0.8.0"
description: "Almacenamiento S3, límites por inquilino y protecciones que pasan a ser obligatorias."
date: 2026-09-03
kind: release
project: epistle
---

## Antes de actualizar

- Una base de datos por TCP debe usar `sslmode=require` o más estricto.
- Cada dominio atendido necesita `postmaster@`.
- El reenvío necesita `srs_secret`.
- La rotación DKIM es obligatoria con `[dns]`, y `rotate_days` ya no es un ajuste.
- Se rechaza PostgreSQL anterior a 14.
- Los dominios se normalizan a etiquetas A en minúsculas y se rechazan los nombres que se confunden con otros.

## Novedades

Un almacenamiento de blobs intercambiable con S3, límites por inquilino, límites de envío por dominio y un paquete que crea su propio usuario aislado. Con el disco lleno se rechaza el correo con `452` en vez de perderlo.
