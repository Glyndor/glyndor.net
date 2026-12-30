---
urlSlug: podup-3-6-0
locale: es
title: "podup 3.6.0"
description: "podup events muestra la hora local con su desfase en una columna más ancha."
date: 2026-08-03
kind: release
project: podup
---

## Antes de actualizar

`podup events` ahora imprime tu hora local con su desfase, y la columna `TIME` pasa de 19 a 26 caracteres. Un script que corte la salida por posición necesita ajuste; usa `--format json`.

## Novedades

`ps` y `volumes` ganan `-s/--size`, y `cp` y `watch sync` ya no reportan como fallida una copia que sí llegó.
