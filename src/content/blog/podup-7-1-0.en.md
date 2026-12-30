---
urlSlug: podup-7-1-0
locale: en
title: "podup 7.1.0"
description: "up survives a slow Podman socket, and release signature files are attested."
date: 2026-12-14
kind: release
project: podup
---

Nothing to change in your files or commands.

## New

`PODUP_SOCKET_TIMEOUT` sets the socket timeout. `up -d` no longer stops after 120 seconds leaving services created and never started, and a failed `up` names the containers still to start. Each `.sig` file is attested like the file it signs.
