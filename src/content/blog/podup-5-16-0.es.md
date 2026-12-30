---
urlSlug: podup-5-16-0
locale: es
title: "podup 5.16.0"
description: "ps --services ahora funciona como en Docker Compose."
date: 2026-11-02
kind: release
project: podup
---

## Antes de actualizar

`ps --services` ahora imprime los servicios de los contenedores listados, ordenados y con los mismos filtros de la tabla. Si un script leía los servicios del archivo, cámbialo a `ps --all-services`.

## Novedades

`ps --all-services` imprime los servicios del archivo en su orden y `ps --format ndjson` imprime un objeto por contenedor. Los caracteres de control en los nombres salen escapados.
