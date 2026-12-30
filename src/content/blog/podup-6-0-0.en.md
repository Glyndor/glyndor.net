---
urlSlug: podup-6-0-0
locale: en
title: "podup 6.0.0"
description: "Requires Podman 6.2.0 or newer and adds a global --dry-run."
date: 2026-11-22
kind: release
project: podup
---

## Before you update

Upgrade Podman to 6.2.0 or newer: podup refuses Podman 5. Debian and Ubuntu get Podman 6.2.0 from `apt.glyndor.net`.

## New

`--dry-run` is a global option, and `generate quadlet` writes native Quadlet keys instead of raw Podman arguments. It writes restart limits in `[Unit]`, where systemd reads them.
