---
urlSlug: podup-5-0-0
locale: en
title: "podup 5.0.0"
description: "Include errors have their own variant, and up can stop everything when one container exits."
date: 2026-08-22
kind: release
project: podup
---

## Before you update

If you use podup as a Rust library and match on `ComposeError::Io` to detect a missing included file, match `ComposeError::Include` instead.

## New

`up --abort-on-container-exit` and `--exit-code-from SERVICE` were added, and `config` warns about ports published on every interface. The package links statically again, so it installs on Debian 12 and Ubuntu 22.04.
