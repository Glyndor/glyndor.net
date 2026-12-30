---
urlSlug: podup-3-4-0
locale: es
title: "podup 3.4.0"
description: "podup build ahora escribe a stderr en vez de stdout, y up/down/pull/build ahora muestran un tablero en vivo en la terminal."
date: 2026-07-30
kind: release
project: podup
banner: ../../assets/og/blog/podup-3-4-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 3.4.0. Casi todo lo que trae es salida de línea de comandos; la API de la librería no cambió, y `cargo semver-checks` pasó en cada pull request de esta versión.

**Cambios incompatibles:**

- `podup build` ahora escribe a stderr, no a stdout. `podup build > build.log` ya no captura nada: redirige stderr en su lugar (`2> build.log`, o `> build.log 2>&1`). stdout estaba documentado como una tubería limpia, y `build` era el único comando que lo contradecía.
- `podup wait` imprime una línea por contenedor (su nombre y código de salida, en columnas alineadas) en vez de un código suelto por servicio. El nuevo `--format json` es la forma estable para que la lea un programa.
- `podup --version` imprime `podup version v3.4.0`, igual que `podup version`, donde antes imprimía `podup 3.4.0`. `podup version --short` sigue imprimiendo el número solo.
- `stats`, `events` y `top` cambiaron la disposición de sus tablas. El encabezado de `stats` ahora coincide con sus columnas, `events` ganó encabezado y anchos de columna fijos, y `top` pasó a usar la tabla compartida. Cualquier cosa que lea esto por posición de byte necesita actualizarse. `--format json` no se ve afectado en ninguno de los tres.

**Lo nuevo:**

`up`, `down`, `pull` y `build` muestran un tablero en vivo en la terminal: el conjunto completo de recursos desde el principio, repintado a medida que avanza el trabajo, con las filas terminadas subiendo y quedando fijas. En una tubería, un archivo, CI, con `NO_COLOR`, o con `--ansi never`, los mismos eventos salen como líneas planas que solo se agregan, sin secuencias de escape, y ahora incluyen las transiciones intermedias (`Creating` y después `Created`) que ningún renderer mostraba antes. `stats` repinta en el lugar en vez de hacer scroll.

Los comandos que antes terminaban su trabajo y no decían nada ahora lo reportan: `push` marcaba cero bytes escritos mientras subía una imagen de verdad, seis comandos de ciclo de vida salían con código 0 en silencio sobre un proyecto que nunca se había creado, y `up` creaba redes y volúmenes sin nombrarlos. `down` también dejó de reportar eliminaciones de recursos que nunca existieron: en un proyecto que nunca se había creado, anunciaba destruir tres, incluyendo un volumen de datos.

## Ejemplo

Un servicio que corre `exit 3`, con podup 8.3.0:

```console
$ podup wait job
NAME                             EXIT
gnexample-job-1                  3
$ podup wait --format json job
{"Container":"gnexample-job-1","ExitCode":3}
```

Lista completa de cambios: [v3.3.0...v3.4.0](https://github.com/Glyndor/podup/compare/v3.3.0...v3.4.0).
