---
urlSlug: podup-8-4-0
locale: en
title: "podup 8.4.0"
description: "Two number spellings are now refused, and the ingress filter drops the headers that name your software."
date: 2026-12-29
kind: release
project: podup
---

## Before you update

A number with a leading zero, such as `replicas: 0644`, and an unquoted fraction of bytes, such as `mem_limit: 1.5`, stop the load. Write `644` or `420`, whole bytes, or a quoted amount such as `"1.5g"`. A merge with more than a million `<<` entries is refused too.

## New

`podup audit` adds two low severity checks, for telemetry left on and for web frameworks without an ingress filter. `run -i`, `exec -T` and `update` on Windows are fixed. The filter removes `Server`, `X-Powered-By` and similar headers once the service is created again.
