---
urlSlug: podup-3-0-0
locale: en
title: "podup 3.0.0"
description: "Breaking change: compose options are now non-exhaustive. Also new: interactive exec and run on Windows."
date: 2026-07-23
kind: release
project: podup
banner: ../../assets/og/blog/podup-3-0-0.en.png
contributors: ["Jaro-c"]
---

podup 3.0.0 is out. This is a major version bump with a breaking change:

- **Breaking:** long-form mount hardening options were added, and as part of that the compose option blocks (structs) are now non-exhaustive. If your code destructures them field by field, it will no longer compile: add `..` to the pattern.
- Interactive `exec` and `run` now work on Windows. Previously that was a Linux/macOS-only feature.

## Example

Library users add `..` when they match one of these blocks:

```rust
use podup::compose::types::BindOptions;

fn show(options: &BindOptions) {
    match options {
        BindOptions { propagation, .. } => println!("{propagation:?}"),
    }
}
```

Full changelog: [v2.1.0...v3.0.0](https://github.com/Glyndor/podup/compare/v2.1.0...v3.0.0).

Install or upgrade: see the [podup project page](/projects/podup) for install methods.
