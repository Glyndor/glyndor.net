---
urlSlug: podup-8-4-0
locale: es
title: "podup 8.4.0"
description: "Ahora se rechazan dos formas de escribir números, y el filtro de entrada quita los encabezados que nombran tu software."
date: 2026-12-29
kind: release
project: podup
---

## Antes de actualizar

Un número con cero a la izquierda, como `replicas: 0644`, y una fracción de bytes sin comillas, como `mem_limit: 1.5`, detienen la carga. Escribe `644` o `420`, bytes enteros o una cantidad entre comillas como `"1.5g"`. También se rechaza una fusión con más de un millón de entradas `<<`.

## Novedades

`podup audit` suma dos comprobaciones de severidad baja: telemetría encendida y frameworks web sin filtro de entrada. Se corrigen `run -i`, `exec -T` y `update` en Windows. El filtro quita `Server`, `X-Powered-By` y encabezados parecidos cuando vuelves a crear el servicio.
