---
urlSlug: podup-1-11-0
locale: es
title: "podup 1.11.0"
description: "Los comandos de ciclo de vida fallan con el código de salida correcto, se cierra una escalada de privilegios en quadlet uninstall y el desmontaje se paraleliza."
date: 2026-07-18
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-11-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.11.0. Lo más destacado:

- Los comandos de ciclo de vida (`up`, `down`, etc.) salían con código 0 aunque la operación hubiera fallado de verdad. Ahora reportan el fallo correctamente.
- `ps` y `logs` devolvían resultados incorrectos después de escalar un servicio, al usar `--status`, o contra contenedores en puertos poco comunes. Corregido.
- Corrección de seguridad: los especificadores de systemd ahora se escapan, y la propiedad en `quadlet uninstall` se podía falsificar; esa vía ya no existe.
- Se endureció el transporte de descarga del instalador, se corrigió el mensaje de error del nombre de proyecto, y se limpió el archivo de respaldo que quedaba en Windows.
- `down` ahora derriba los contenedores de cada nivel de dependencia en paralelo, en vez de uno a uno.
- Las imágenes se descargan por adelantado, las réplicas se reparten en paralelo, y se eliminan los descargas duplicadas en contenedores standalone.
- El búfer de registro por línea ahora tiene un límite, en vez de crecer sin control.

Lista completa de cambios: [v1.10.1...v1.11.0](https://github.com/Glyndor/podup/compare/v1.10.1...v1.11.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
