---
urlSlug: podup-1-5-0
locale: es
title: "podup 1.5.0"
description: "Las firmas de cada versión ahora se verifican con verify_strict, los fallos de rm propagan en vez de dar salida 0, y la actualización propia se prueba con marcha atrás."
date: 2026-06-26
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-5-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.5.0. Llegaron muchos arreglos pequeños; esto es lo que destaca:

- Las firmas de cada versión ahora se verifican con `verify_strict` en vez del modo por defecto, más laxo.
- Los fallos de `rm` se enmascaraban como salida 0. Ahora propagan.
- La expansión de variables anidadas funciona en los valores por defecto de interpolación.
- Las claves sueltas de `env_file` ahora pasan desde el host.
- La generación de Quadlet emite una unidad `.build` para los servicios con configuración de build.
- La actualización propia ahora se prueba con el binario nuevo antes de confirmarlo, y vuelve atrás si falla, y fuerza https.

También barrí los secrets de proyecto huérfanos en `down`, e trabajé en el rendimiento: descarga anticipada de contenedores y sondeo en paralelo para `down`, `wait` y `watch`.

Lista completa de cambios: [v1.4.0...v1.5.0](https://github.com/Glyndor/podup/compare/v1.4.0...v1.5.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
