---
urlSlug: podup-6-0-0
locale: es
title: "podup 6.0.0"
description: "Pide Podman 6.2.0 o más nuevo y agrega --dry-run global."
date: 2026-11-22
kind: release
project: podup
---

## Antes de actualizar

Actualiza Podman a 6.2.0 o más nuevo: podup rechaza Podman 5. En Debian y Ubuntu, Podman 6.2.0 llega por `apt.glyndor.net`.

## Novedades

`--dry-run` es una opción global y `generate quadlet` escribe claves nativas de Quadlet en vez de argumentos sueltos de Podman. Los límites de reinicio quedan en `[Unit]`, donde systemd los lee.
