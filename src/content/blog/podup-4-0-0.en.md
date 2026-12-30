---
urlSlug: podup-4-0-0
locale: en
title: "podup 4.0.0"
description: "Bridge networks are isolated from each other, like in Docker."
date: 2026-08-20
kind: release
project: podup
---

## Before you update

Bridge networks created by podup are isolated, so projects no longer reach each other's unpublished ports. A project that deliberately spans networks sets `driver_opts.isolate: false`. Public option structs are now `#[non_exhaustive]` for library users.

## New

Quadlet units carry `Notify=healthy` for services with a healthcheck, so `depends_on: service_healthy` is honoured, and `build.ulimits` now reaches the build.
