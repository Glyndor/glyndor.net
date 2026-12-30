---
urlSlug: podup-5-13-0
locale: es
title: "podup 5.13.0"
description: "Contenedores de arranque pre_start y más ajustes en la exportación a Quadlet."
date: 2026-10-25
kind: release
project: podup
---

## Antes de actualizar

Ahora se rechaza un archivo compose con una sección `jobs` en la raíz, porque esta versión no ejecuta trabajos y antes los descartaba sin avisar. Borra la sección para cargar el archivo.

## Novedades

La lista `pre_start` de un servicio se ejecuta, se admite `build.no_cache_filter` y la exportación a Quadlet escribe más ajustes de build y de red, incluido el aislamiento de redes puente como hace `podup up`.
