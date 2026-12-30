---
urlSlug: podup-1-4-0
locale: es
title: "podup 1.4.0"
description: "STATUS de ps ahora refleja el estado real del contenedor, stats dejó de unir containers con comas, y el ciclo de vida tiene códigos de salida idempotentes."
date: 2026-06-25
kind: release
project: podup
banner: ../../assets/og/blog/podup-1-4-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 1.4.0. Algunas correcciones para destacar:

- `ps` ahora muestra STATUS a partir del State real del contenedor en vez de un valor obsoleto, y por defecto asigna correctamente la IP del puerto en el host.
- `stats` unía el parámetro `containers` con comas en un solo valor; ahora repite el parámetro por cada contenedor, igualando la forma real de la API.
- Las réplicas en vivo ahora se resuelven correctamente para los comandos de ciclo de vida y consulta después de escalar, así que un escalado hacia arriba o hacia abajo anterior ya no deja a esos comandos mirando conteos de réplicas obsoletos.
- Las líneas de registro ahora llevan el nombre del contenedor como prefijo.
- `ContainerName` en Quadlet ahora usa por defecto `project-service` en vez de quedar sin definir.
- Los comandos de ciclo de vida ahora devuelven códigos de salida consistentes e idempotentes.

Lista completa de cambios: [v1.3.0...v1.4.0](https://github.com/Glyndor/podup/compare/v1.3.0...v1.4.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
