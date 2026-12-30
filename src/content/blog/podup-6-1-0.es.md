---
urlSlug: podup-6-1-0
locale: es
title: "podup 6.1.0"
description: "Los stacks arrancan desde las unidades Quadlet generadas y ya no se imprimen credenciales."
date: 2026-11-25
kind: release
project: podup
---

## Antes de actualizar

`--no-warn` ya no calla las advertencias de seguridad sobre espacios del host, privilegios y puertos en todas las interfaces. `generate quadlet` ahora se detiene ante un secreto o config `file:` que `up` rechaza, como un enlace o un ejecutable.

## Novedades

La exportación a Quadlet crea secretos y configs, y `-t -1` espera sin límite. `up --wait` falla ante un reinicio en bucle, `exec` pasa las señales y el código de salida, y `rm` sin `-f` salta los contenedores en ejecución.
