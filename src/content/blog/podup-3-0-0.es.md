---
urlSlug: podup-3-0-0
locale: es
title: "podup 3.0.0"
description: "Cambio incompatible: las opciones de compose ahora son no exhaustivas. También nuevo: exec y run interactivos en Windows."
date: 2026-07-23
kind: release
project: podup
banner: ../../assets/og/blog/podup-3-0-0.es.png
contributors: ["Jaro-c"]
---

Salió podup 3.0.0. Es una versión mayor con un cambio incompatible:

- **Incompatible:** se agregaron opciones long-form para endurecer los montajes, y como parte de eso los bloques de opciones de compose (structs) ahora son no exhaustivos. Si tu código los desarma campo por campo, dejará de compilar: agrega `..` al patrón.
- `exec` y `run` interactivos ahora funcionan en Windows. Antes era una función exclusiva de Linux/macOS.

## Ejemplo

Si usas la librería, agrega `..` cuando desarmes uno de estos bloques:

```rust
use podup::compose::types::BindOptions;

fn show(options: &BindOptions) {
    match options {
        BindOptions { propagation, .. } => println!("{propagation:?}"),
    }
}
```

Lista completa de cambios: [v2.1.0...v3.0.0](https://github.com/Glyndor/podup/compare/v2.1.0...v3.0.0).

Para instalar o actualizar: ver los métodos de instalación en la [página de podup](/es/proyectos/podup).
