---
urlSlug: podup-8-1-0
locale: es
title: "podup 8.1.0"
description: "Correcciones en Windows y tres cambios en todas las plataformas sobre rangos de puertos, volúmenes de una letra y archivos .env."
date: 2026-12-27
kind: release
project: podup
---

## Antes de actualizar

Se rechaza un rango de puertos del host que empiece o termine en `0`: omite el puerto del host o escribe uno fijo. Un volumen de una sola letra ya no se lee como unidad de Windows, así que revisa esas entradas. Un `.env` que no sea UTF-8 válido detiene el comando: guárdalo como UTF-8.

## Novedades

`commit --format` elige el formato de la imagen. El proxy de salida arranca junto a un contenedor `keep-id`, las carpetas del host funcionan como montajes en Windows y ahí los nombres de variables no distinguen mayúsculas.
