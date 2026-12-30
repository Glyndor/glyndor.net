---
urlSlug: podup-7-0-0
locale: es
title: "podup 7.0.0"
description: "Los valores de entorno salen de las unidades Quadlet y se rechaza un build con varias plataformas."
date: 2026-11-28
kind: release
project: podup
---

## Antes de actualizar

- Ahora falla un build que nombra más de una plataforma: deja una o construye cada una con su etiqueta.
- Una exportación Quadlet guarda los valores del entorno en `<project>-<service>.podup.env`: consérvalo junto a las unidades e instala autostart otra vez para sacarlos de las unidades viejas. Un podup anterior no borra ese archivo al desinstalar.
- `build.isolation` ahora se envía a Podman, así que un nombre que Podman no acepta hace fallar el build.

## Novedades

`up` conserva el secreto anterior si el reemplazo falla y lee los archivos de entorno antes de crear cualquier cosa. `build.labels` acepta claves como `app.kubernetes.io/name`.
