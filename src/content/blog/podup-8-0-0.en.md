---
urlSlug: podup-8-0-0
locale: en
title: "podup 8.0.0"
description: "A major release: several behaviours existing projects rely on now differ."
date: 2026-12-27
kind: release
project: podup
---

## Before you update

- Ignore patterns without a slash match only the root of the build context: write `**/PATTERN` to exclude everywhere.
- A container gets one free port of a host port range: publish a single port when a client needs a fixed one.
- An unset or empty variable in a volume source is refused.
- Build-only images are named `<project>-<service>:latest`; update scripts that run or push them.
- Pod mode refuses more: host port ranges, containers it does not know and targeted `up` runs that leave a member behind.
- An ignore file that links outside the build context, or an unreadable `.env`, stops the command.
- A literal address the egress proxy refuses stops every command that parses the file, `down`, `ps` and `logs` included.
- `exec` exits 141 on a closed pipe, and `up --wait` and `up --watch` exit 130 on a signal: check your scripts.
- The first `up` replaces some containers once, so expect restarts.
- A Quadlet restart maximum with a window allows one start more, and a health wait without `retries` waits three intervals.
- `podup update` keeps its backup as `<file name>.podup-update-old`: run one update at a time. A root-run update hands the binary to its owner.

## New

`podup egress events` shows refused connections, and `podup update` works again from every release from 6.0.0 to 7.2.0. A copied file stays readable only by its owner until its mode is applied, and engine errors escape invisible and bidirectional characters.
