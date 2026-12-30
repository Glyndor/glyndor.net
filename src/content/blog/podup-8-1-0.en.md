---
urlSlug: podup-8-1-0
locale: en
title: "podup 8.1.0"
description: "Windows fixes and three changes on every platform about port ranges, one letter volumes and .env files."
date: 2026-12-27
kind: release
project: podup
---

## Before you update

A host port range that starts or ends at `0` is refused: omit the host port or write a fixed one. A volume with a one letter name is no longer read as a Windows drive, so check those entries. A `.env` that is not valid UTF-8 stops the command: save it as UTF-8.

## New

`commit --format` chooses the image format. The egress proxy starts next to a `keep-id` container, host folders work as bind mounts on Windows, and variable names match without regard to case there.
