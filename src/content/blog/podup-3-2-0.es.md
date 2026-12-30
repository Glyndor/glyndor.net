---
urlSlug: podup-3-2-0
locale: es
title: "podup 3.2.0"
description: "logs ahora sale con código distinto de cero cuando su flujo se corta, en vez de descartar la salida en silencio."
date: 2026-07-27
kind: release
project: podup
banner: ../../assets/og/blog/podup-3-2-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 3.2.0. Una cosa para destacar:

- `logs` podía descartar salida en silencio si su flujo se cortaba a mitad de ejecución, y aun así salir con código 0. Ahora sale con código distinto de cero cuando eso pasa.

El resto de esta versión es mantenimiento de integración continua y de archivos de bloqueo.

Lista completa de cambios: [v3.1.0...v3.2.0](https://github.com/Glyndor/podup/compare/v3.1.0...v3.2.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
