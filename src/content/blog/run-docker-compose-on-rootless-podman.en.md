---
urlSlug: run-docker-compose-on-rootless-podman
locale: en
title: "Run Docker Compose on rootless Podman with podup"
description: "Run your docker-compose.yml on rootless Podman with podup up: install, check, fix ports and bind mount permissions, and start the stack at boot."
date: 2026-12-29
project: podup
kind: guide
---

To run a Docker Compose project on rootless Podman, install podup and run `podup up -d` in the folder that holds your file. Ports below 1024, bind mount ownership and client addresses behave differently without root, and each has a fix below.

```sh
podup up -d
```

podup reads your `compose.yaml` or `docker-compose.yml` and drives Podman. There is no root daemon and no daemon of its own, and `podup audit` shows what your file leaves exposed before you run it.

*Checked on 29 December 2026 with Ubuntu 26.04, Podman 6.2.1 and podup 8.3.0.*

## Install podup

On Debian 13 and Ubuntu 24.04 or 26.04:

```sh
curl -fsSL https://apt.glyndor.net/install/podup | sudo sh
```

This also installs the Podman that podup needs, 6.2.0 or newer. Your distribution's Podman 4 or 5 will not work.

On Fedora, openSUSE and the other systems of the [rpm repository](/install#rpm):

```sh
curl -fsSL https://rpm.glyndor.net/install/podup | sudo sh
```

On Arch, from the [pacman repository](/install#pacman), which upgrades the whole system as part of the install:

```sh
curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podup | sudo sh
```

Then turn on the Podman API socket for your user, once:

```sh
systemctl --user enable --now podman.socket
```

Rootless Podman also needs a range of IDs for your user in `/etc/subuid` and `/etc/subgid`.

## Run your Compose file

Go to your project folder. If you want something to try first, save this as `compose.yaml` and put any web page in `site/index.html`:

```yaml
name: shop

services:
  web:
    image: docker.io/library/nginx:1.27-alpine
    ports:
      - "127.0.0.1:8080:80"
    volumes:
      - ./site:/usr/share/nginx/html:ro
    depends_on:
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD", "wget", "-q", "-O", "/dev/null", "http://127.0.0.1/"]
      interval: 5s
      timeout: 3s
      retries: 5

  redis:
    image: docker.io/library/redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redis-data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

volumes:
  redis-data:
```

Write image names in full, registry included, so Podman does not have to guess where to pull from. Then look at what podup understood, and start it:

```sh
podup config
podup up -d
```

`podup config` prints the resolved file and any warnings. Read them: they usually point at one of the differences below.

On Fedora or another system with SELinux enforcing, a bind mount also needs a label. Add `:z` (shared) or `:Z` (private) to the volume; if it already ends in `:ro`, write `:ro,z`.

## Check that it works

```sh
podup ps
```

```text
NAME          IMAGE                               SERVICE CREATED                STATUS          PORTS
shop-redis-1  docker.io/library/redis:7-alpine    redis   Less than a second ago Up 0s (healthy)
shop-web-1    docker.io/library/nginx:1.27-alpine web     Less than a second ago Up 0s           127.0.0.1:8080->80/tcp
```

The web container takes a few seconds to turn healthy. Then ask it for the page, and check that one service can reach the other by name:

```sh
curl -s -i http://127.0.0.1:8080/
podup exec web sh -c 'nc -z -w 2 redis 6379 && echo redis-reachable-from-web'
podup logs --tail 2 redis
```

You want `HTTP/1.1 200 OK` and `redis-reachable-from-web`. Each project gets its own network, here `shop_default`, and its own volume names, here `shop_redis-data`.

## Fix what changes without root

### "cannot expose privileged port 80"

Your user cannot open ports below 1024. With `"127.0.0.1:80:80"` you get:

```text
podup: error: podman error: podman API error (HTTP 500): rootlessport cannot expose privileged port 80 ... (currently 1024) ... bind: permission denied
```

Run `podup down` to remove the container that was left half created. Then publish a higher port, such as `8080:80`. If you really need 80, you can lower the limit, which then applies to every user on the machine:

```sh
sudo sysctl net.ipv4.ip_unprivileged_port_start=80
```

That lasts until you reboot, unless you add it under `/etc/sysctl.d/`.

### "Permission denied" writing to a bind mount

Root inside a container is your own user outside, so its files are yours. A service that runs as another user, say 1001, cannot write to a folder you own. Give the folder to that user:

```sh
podman unshare chown 1001:1001 ./out
```

Use the folder and the IDs of your service. On your side the folder now belongs to a high number such as 101000, taken from your range in `/etc/subuid`. That is expected. Running the same command with `0:0` gives the folder back to you.

### Your app sees one address for every visitor

A published port goes through a proxy, so nginx logs an internal Podman address for all clients. If you need the real one, for rate limits or logs, set this on the service that publishes the port:

```yaml
    network_mode: pasta
```

Pasta takes that service off the project network, so it can no longer reach `redis` by name. Use it for a front service that does not call others that way.

## Know what podup does differently

- **One platform per build.** `build.platforms` with two entries, such as `linux/amd64` and `linux/arm64`, is refused. Build each under its own tag.
- **`podup wait --down-project`** is not supported.
- **`build.isolation: process` or `hyperv`** fails the build, since Podman has neither.
- **`.dockerignore` patterns start at the root of the build context.** `*.pem` does not match `certs/server.pem`. Write `**/*.pem`, or a `COPY .` may put that key in your image.
- **`podup ps --status run`** matches `running`, because the filter compares the beginning of the word.

Before you put the project on a server, run:

```sh
podup audit
```

It lists, per service, things like a writable root filesystem, capabilities that were not dropped, no PID limit or no restart policy. It only reports. In a CI job, `podup audit --strict` exits with code 1 when there is any finding.

## Start the stack at boot

Run `podup up -d` once so the images are on disk, then:

```sh
sudo loginctl enable-linger "$USER"
podup autostart install
podup autostart status
```

Lingering lets your services start without you logging in. `autostart install` writes a systemd unit for your user that runs the project at boot. If you prefer one Podman Quadlet unit per service, use `podup autostart install --mode quadlet`. These steps follow the [autostart guide](https://github.com/Glyndor/podup/blob/main/docs/autostart.md).

## Stop it, or go back to Docker Compose

If you set up autostart, remove it first:

```sh
podup autostart uninstall
podup down
```

`podup down` removes containers and networks and keeps your volumes. `podup down -v` deletes the volumes and their data too.

Your Compose file stays a Compose file, so you can use it with Docker Compose again. The data in named volumes does not travel with it: it stays in Podman, so copy what you need first.
