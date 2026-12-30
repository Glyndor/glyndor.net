---
urlSlug: podup-1-0-0
locale: es
title: "podup 1.0.0"
description: "Primera versión estable: API de la librería congelada para 1.0, correcciones de TOCTOU y XDG, ulimit y limpieza de secretos en Quadlet, y versiones firmadas."
date: 2026-06-16
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-0-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.0.0, la primera versión estable. Algunas cosas para destacar:

- La API pública de la librería queda estabilizada para 1.0: la superficie se congela.
- Correcciones de seguridad: una comprobación de TOCTOU y XDG en la preparación, validación de ulimit, y limpieza de secretos en Quadlet.
- Quadlet ahora emite memory y apparmor vía PodmanArgs, con una advertencia cuando se pierde semántica en el proceso.
- El motor rechaza esquemas de socket remoto y muestra los errores ya analizados en las rutas de transmisión en vez de tragárselos.
- Las versiones ahora están firmadas: NOTICES.html se firma por medio del venv, las versiones quedan limitadas a main, y el mínimo es Podman >=5.0.

Lista completa de cambios: [v0.24.1...v1.0.0](https://github.com/Glyndor/podup/compare/v0.24.1...v1.0.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
