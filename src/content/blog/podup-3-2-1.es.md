---
urlSlug: podup-3-2-1
locale: es
title: "podup 3.2.1"
description: "Versión de mantenimiento: endurecimiento de la integración continua, documentación de benchmarks, pruebas de transmisión y una subida de dependencia."
date: 2026-07-28
kind: release
project: podup
banner: ../../assets/og/blog/podup-3-2-1.es.png
contributors: ["Jaro-c", "dependabot[bot]"]
---

Salió podup 3.2.1. Esta versión es interna, no afecta al uso:

- La ruta de pruebas de Podman en integración continua ahora registra qué imagen arrancó cada tramo y detecta un cuerpo de respuesta perdido, no solo una cabecera.
- La transmisión ganó más pruebas: las formas de flujo terminado o cortado quedaron fijadas, incluyendo cómo se clasifica un EOF de body.
- Se publicó el benchmark de 3.2.0, con un error de reporte del arnés de pruebas corregido.
- Subida de `clap_complete` de 4.6.7 a 4.6.8.

Sin cambios de comportamiento para las instalaciones existentes.

Lista completa de cambios: [v3.2.0...v3.2.1](https://github.com/Glyndor/podup/compare/v3.2.0...v3.2.1).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
