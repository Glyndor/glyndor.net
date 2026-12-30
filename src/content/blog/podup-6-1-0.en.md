---
urlSlug: podup-6-1-0
locale: en
title: "podup 6.1.0"
description: "Stacks start from generated Quadlet units, and credentials are no longer printed."
date: 2026-11-25
kind: release
project: podup
---

## Before you update

`--no-warn` no longer silences the security warnings about host namespaces, privilege and ports on every interface. `generate quadlet` now stops on a `file:` secret or config that `up` refuses, such as a link or an executable file.

## New

The Quadlet export creates secrets and configs, and `-t -1` waits without limit. `up --wait` fails for a crash loop, `exec` forwards signals and the exit status, and `rm` without `-f` skips running containers.
