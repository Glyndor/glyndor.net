---
urlSlug: epistle-0-14-0
locale: en
title: "epistle 0.14.0"
description: "Manage aliases through the API; requires podup 6.0.0 and Podman 6.2.0."
date: 2026-11-25
kind: release
project: epistle
---

## Before you update

Podman 5 and podup 5 are no longer supported: `apt upgrade` installs podup 6 and Podman 6.2.0. The `[[alias]]` tables only seed `address-aliases.toml`, so change aliases with `epistle alias` or the API.

## New

Alias routes, automatic restart of services with a failing health check, a `restore` that never writes the dump to a file, and a dependency advisory cleared.
