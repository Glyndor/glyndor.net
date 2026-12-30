---
urlSlug: podup-7-1-0
locale: es
title: "podup 7.1.0"
description: "up resiste un socket de Podman lento, y los archivos de firma quedan atestados."
date: 2026-12-14
kind: release
project: podup
---

No tienes que cambiar nada en tus archivos ni en tus comandos.

## Novedades

`PODUP_SOCKET_TIMEOUT` fija cuánto esperar al socket. `up -d` ya no se detiene a los 120 segundos dejando servicios creados sin arrancar, y si `up` falla te dice cuáles contenedores quedaron sin iniciar. Cada archivo `.sig` queda atestado igual que el archivo que firma.
