---
urlSlug: podup-4-0-0
locale: es
title: "podup 4.0.0"
description: "Las redes puente quedan aisladas entre sí, como en Docker."
date: 2026-08-20
kind: release
project: podup
---

## Antes de actualizar

Las redes puente que crea podup quedan aisladas, así que un proyecto ya no llega a los puertos sin publicar de otro. Si tu proyecto cruza redes a propósito, pon `driver_opts.isolate: false`. Las estructuras de opciones públicas ahora son `#[non_exhaustive]`.

## Novedades

Las unidades Quadlet llevan `Notify=healthy` en los servicios con healthcheck, así que `depends_on: service_healthy` se cumple, y `build.ulimits` ahora llega al build.
