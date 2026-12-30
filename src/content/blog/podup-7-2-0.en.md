---
urlSlug: podup-7-2-0
locale: en
title: "podup 7.2.0"
description: "Egress by domain, a hardened profile and audit severities; 7.0 changed multi-platform builds and Quadlet env files."
date: 2026-12-25
kind: release
ownPage: true
project: podup
---

podup 7.2.0 is out. It adds three things to a Compose file: a proxy that limits which domains a service may reach, a profile that fills in safe defaults, and audit findings with severities. This entry covers the releases from 7.0.0 to 7.2.0. Read the upgrade sections before you install.

## Added in 7.2.0

- **Egress by domain.** A service that declares `x-podup-egress` may connect only to the hosts its list names. podup generates a proxy for it, named `<service>-egress`, and that proxy is the only container with a route out. Every network the service names must be declared `internal: true`, or the file is refused at load. A `tcp:` entry forwards one destination without the proxy variables.
- **Hardened profile.** `x-podup-profile: hardened` fills in the keys a service leaves out: a read-only root with a 64 MiB `/tmp`, `cap_drop: [ALL]`, `no-new-privileges:true`, a 512 MiB memory limit, one CPU, 256 processes, `restart: on-failure:3` and `init: true`. A value the file writes always wins, `false` included.
- **Audit severities.** Every finding of `podup audit` has a level: `critical`, `high`, `medium` or `low`. `--fail-on LEVEL` exits 1 at that level or above. `x-podup-private-ports` names container ports that must not be published on the host, on any address.
- **Restarted dependents.** When `up` replaces a service, each running dependent that declares `depends_on: {<service>: {restart: true}}` is restarted too.

## Changed in 7.0.0 that can need an edit

- A build that names more than one platform now fails, in `build` and in `up`. List one platform, or build each one under its own tag. A Quadlet export still uses the first platform of the list.
- A Quadlet export keeps environment values out of the units. They go to `<project>-<service>.podup.env`, next to the units, and that file must stay with them. Install the autostart again to move the values out of units an earlier release wrote. An older podup does not delete that file on uninstall.
- `build.isolation` is sent to Podman, so a name Podman does not accept makes the build fail.

## Changed in 7.2.0 that can need an edit

- A compose file with U+0085, U+2028 or U+2029 outside quotes no longer loads, comments included. Put the text in quotes, or write the character as `\N`, `\L` or `\P`. `grep -nP '[\x{85}\x{2028}\x{2029}]' compose.yaml` finds them.
- A port with no host address, such as `ports: ["9000"]`, now counts as published on every interface, and `audit --strict` fails on it. Write `ports: ["127.0.0.1::9000"]` to keep it on loopback.
- `up` restarts the dependents described above. `up --no-deps` turns that off.
- `--remove-orphans` keeps scaled replicas. Lower the count with `podup scale SERVICE=N` to remove them.

## Fixed since 7.0.0

7.0.1 raised dependencies that had security advisories. 7.0.3 made `up --wait` fail with the exit code of a service that exits, when the healthcheck interval is 150 ms or less. 7.1.0 added `PODUP_SOCKET_TIMEOUT` and made `up` survive a Podman socket that answers late. None of these changes your files or commands.

## Install or upgrade

podup needs Podman 6.2.0 or newer. On Debian and Ubuntu, the installer adds the signed Glyndor apt repository and installs podup as a package, so `apt upgrade` keeps it current:

```sh
curl -fsSL https://apt.glyndor.net/install/podup | sudo sh
```

On macOS, `brew install glyndor/tap/podup` installs it. The [podup project page](/projects/podup) lists the other platforms.
