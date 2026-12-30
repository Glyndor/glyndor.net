---
urlSlug: epistle-0-12-1
locale: es
title: "epistle 0.12.1"
description: "Clases de correo con registro a prueba de manipulación, análisis de adjuntos y calentamiento de IP."
date: 2026-10-17
kind: release
project: epistle
---

## Antes de actualizar

- El código de salida 3 de la CLI significa que una regla del servidor rechaza el cambio, y un alias, dominio, relevo o alerta desconocidos salen con 2 en vez de 1. Revisa tus scripts.
- Los límites de envío se aplican por primera vez, y `epistle limits set submission-rate 0` se rechaza: usa `unset`.
- El SMTP entrante tiene topes de memoria, conexiones y velocidad mínima. Con red puente sin privilegios todos los clientes llegan con una sola dirección: sube `max_connections_per_ip`.
- `epistle status` falla en más casos, así que revisa tus alertas.

## Novedades

Clases de correo con evidencia de envío, adjuntos evaluados por sus bytes, calentamiento de IP, entrega concurrente y `epistle dns lockdown`. Las firmas DKIM `rsa-sha256` entrantes ya se verifican y los errores de DNS no imprimen claves de API.
