---
urlSlug: podup-6-2-0
locale: en
title: "podup 6.2.0"
description: "Quadlet units stay with their own project; install autostart again."
date: 2026-11-27
kind: release
project: podup
---

## Before you update

If you use `autostart --mode quadlet`, install it again: old units stay without the new protections. `generate quadlet` now refuses two units that would become the same systemd service. Building from source needs Rust 1.91 or newer.

## New

An installed unit replaces and removes only the containers and pods of its own project. Secrets are mounted where `up` mounts them. Both installers keep a 200 MB limit while reading a download.
