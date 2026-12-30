---
urlSlug: podup-3-6-0
locale: en
title: "podup 3.6.0"
description: "podup events prints local time with its offset in a wider column."
date: 2026-08-03
kind: release
project: podup
---

## Before you update

`podup events` now prints your local time with its offset, and the `TIME` column grows from 19 to 26 characters. A script that slices the output by position needs updating; use `--format json`.

## New

`ps` and `volumes` gain `-s/--size`, and `cp` and `watch sync` no longer report a failure for a copy that landed.
