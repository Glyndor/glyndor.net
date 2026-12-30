---
urlSlug: podup-8-3-0
locale: en
title: "podup 8.3.0"
description: "podup reads compose files with its own YAML reader and refuses a misplaced byte order mark."
date: 2026-12-29
kind: release
project: podup
---

## Before you update

A byte order mark anywhere except the first bytes of a compose file is refused: delete it, or save the file as UTF-8 without BOM. A client over its own ingress limit is now logged as `limit.client-rate` or `limit.client-connections`; update log readers that match only `limit.rate`.

## New

Compose errors name the key, line and column. An idle connection no longer spends the rate limit, and `podup update` uses the releases page when GitHub limits your address. PHP pack 1.1.0 refuses upload names with a PHP suffix in the middle.
