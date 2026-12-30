---
urlSlug: podup-8-3-0
locale: es
title: "podup 8.3.0"
description: "podup lee los archivos compose con su propio lector de YAML y rechaza una marca BOM fuera de lugar."
date: 2026-12-29
kind: release
project: podup
---

## Antes de actualizar

Una marca BOM en cualquier parte que no sean los primeros bytes de un archivo compose se rechaza: bórrala o guarda el archivo como UTF-8 sin BOM. Un cliente que supera su propio límite de entrada queda registrado como `limit.client-rate` o `limit.client-connections`; ajusta lo que solo buscaba `limit.rate`.

## Novedades

Los errores de compose dicen la clave, la línea y la columna. Una conexión inactiva ya no gasta el límite de tasa, y `podup update` usa la página de versiones cuando GitHub limita tu dirección. El paquete PHP 1.1.0 rechaza nombres de archivos subidos con un sufijo PHP en medio.
