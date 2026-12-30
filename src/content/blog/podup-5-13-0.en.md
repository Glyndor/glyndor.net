---
urlSlug: podup-5-13-0
locale: en
title: "podup 5.13.0"
description: "pre_start init containers and more settings in the Quadlet export."
date: 2026-10-25
kind: release
project: podup
---

## Before you update

A compose file with a top-level `jobs` section is now refused, because podup has no job runner in this release and dropped those jobs silently. Remove the section to load the file.

## New

A service `pre_start` list runs, `build.no_cache_filter` is supported, and the Quadlet export writes more build and network settings, including bridge isolation like `podup up`.
