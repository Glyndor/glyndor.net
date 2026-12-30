---
urlSlug: podup-6-2-0
locale: es
title: "podup 6.2.0"
description: "Las unidades Quadlet quedan atadas a su proyecto; vuelve a instalar el arranque automático."
date: 2026-11-27
kind: release
project: podup
---

## Antes de actualizar

Si usas `autostart --mode quadlet`, instálalo de nuevo: las unidades anteriores quedan sin las protecciones nuevas. `generate quadlet` ahora rechaza dos unidades que se volverían el mismo servicio de systemd. Compilar desde el código pide Rust 1.91 o más nuevo.

## Novedades

Una unidad instalada solo reemplaza y borra los contenedores y pods de su propio proyecto. Los secretos se montan donde los monta `up`. Los dos instaladores respetan un tope de 200 MB al leer una descarga.
