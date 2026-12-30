---
urlSlug: podup-7-0-0
locale: en
title: "podup 7.0.0"
description: "Environment values stay out of Quadlet units, and a build that names several platforms is refused."
date: 2026-11-28
kind: release
project: podup
---

## Before you update

- A build that names more than one platform now fails: list one, or build each under its own tag.
- A Quadlet export writes environment values to `<project>-<service>.podup.env`: keep it next to the units, and install autostart again to remove values from old units. An older podup does not remove that file on uninstall.
- `build.isolation` is now sent to Podman, so a name Podman does not take fails the build.

## New

`up` keeps the previous secret when a replacement fails and reads env files before creating anything. `build.labels` accepts keys such as `app.kubernetes.io/name`.
