---
urlSlug: podup-5-16-0
locale: en
title: "podup 5.16.0"
description: "ps --services now follows Docker Compose."
date: 2026-11-02
kind: release
project: podup
---

## Before you update

`ps --services` now prints the services of the listed containers, sorted, with the same filters as the table. A script that read the services of the file must use `ps --all-services`.

## New

`ps --all-services` prints the services of the compose file in file order, and `ps --format ndjson` prints one object per container. Control characters in printed names are escaped.
