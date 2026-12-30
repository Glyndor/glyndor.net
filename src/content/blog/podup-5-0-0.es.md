---
urlSlug: podup-5-0-0
locale: es
title: "podup 5.0.0"
description: "Los errores de include tienen su propia variante y up puede detener todo cuando un contenedor termina."
date: 2026-08-22
kind: release
project: podup
---

## Antes de actualizar

Si usas podup como librería de Rust y comparas con `ComposeError::Io` para detectar un archivo incluido que falta, compara con `ComposeError::Include`.

## Novedades

Se agregaron `up --abort-on-container-exit` y `--exit-code-from SERVICE`, y `config` avisa de puertos publicados en todas las interfaces. El paquete vuelve a enlazarse estáticamente, así que se instala en Debian 12 y Ubuntu 22.04.
