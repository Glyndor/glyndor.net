---
urlSlug: protect-next-app-with-podup
locale: en
title: "Protect a Next.js app on Podman with podup"
description: "Filter incoming requests and limit outgoing connections for a Next.js app on rootless Podman with podup, and know what that does not stop."
date: 2026-12-30
project: podup
kind: guide
---

With two keys in your Compose file, podup puts a filter in front of your app and a proxy behind it. The filter refuses requests that break its rules before your code sees them, such as a `/.env` probe or an oversized header. The proxy lets the app connect only to the domains you list. Neither one fixes a flaw in your own code, so keep Next.js up to date.

*Checked on 29 December 2026 with Ubuntu 26.04, Podman 6.2.1, podup 8.4.0, Next.js 16.5.3 and Node 24.22.3.*

## Before you start

You need [podup installed](/install#apt) (also for [rpm](/install#rpm) and [pacman](/install#pacman) systems), Podman 6.2.0 or newer, and a project that builds your app with a Containerfile or Dockerfile. The guide assumes `output: "standalone"` copied to `/app`, and an app listening on port 3000 with `HOSTNAME=0.0.0.0`. More about the tool is on the [podup page](/projects/podup).

A typical starting point looks like this:

```yaml
name: shop

services:
  web:
    build: .
    ports:
      - "3000:3000"
    environment:
      DATABASE_URL: postgres://postgres:change-me@db:5432/postgres
    depends_on:
      - db

  db:
    image: docker.io/library/postgres:18-alpine
    environment:
      POSTGRES_PASSWORD: change-me
    ports:
      - "5432:5432"
    volumes:
      - db-data:/var/lib/postgresql

volumes:
  db-data:
```

Run `podup audit` on it. It reads the file and starts nothing. Among its findings:

```text
web: port_published_on_all_interfaces: port 3000 is published on every interface
db: secret_in_environment: environment: POSTGRES_PASSWORD is set in compose; move it to secrets:
db: port_published_on_all_interfaces: port 5432 is published on every interface
```

It did not flag the password inside `DATABASE_URL`, so look for those yourself.

## Store the password as a Podman secret

```sh
openssl rand -hex 24 | tr -d '\n' | podman secret create shop_db_password -
```

The password now lives in Podman, not in your file or your repository. Your app has to read it from a file:

```js
import { readFileSync } from "node:fs";
const password = readFileSync(process.env.DATABASE_PASSWORD_FILE, "utf8").trim();
```

## Write the new Compose file

```yaml
name: shop

services:
  web:
    build: .
    user: node
    x-podup-profile: hardened
    userns_mode: auto
    tmpfs:
      - /tmp:size=64m,nosuid,nodev
      - /app/.next/cache:size=256m,nosuid,nodev
      - /app/.next/server/route-cache:size=64m,nosuid,nodev
    healthcheck:
      test: ["CMD", "wget", "-Y", "off", "-q", "-O", "/dev/null", "http://127.0.0.1:3000/"]
      interval: 10s
      timeout: 3s
      retries: 5
      x-podman-on-failure: restart
    environment:
      DATABASE_HOST: db
      DATABASE_PASSWORD_FILE: /run/secrets/shop_db_password
      NODE_USE_ENV_PROXY: "1"
    secrets:
      - shop_db_password
    networks:
      - data
    depends_on:
      db:
        condition: service_healthy
    x-podup-ingress:
      policy: ./ingress.policy
      port: 3000
      publish: "127.0.0.1:8080"
      pack:
        name: nextjs
        version: "1.0.0"
        digest: "sha256:cbcb765b9309e3549ea83f1620e32ba2be2237c069093f41fcf6e9b768a0745e"
    x-podup-egress:
      - host: example.com  # replace with the domains your app calls

  db:
    image: docker.io/library/postgres:18-alpine
    environment:
      POSTGRES_PASSWORD_FILE: /run/secrets/shop_db_password
    secrets:
      - shop_db_password
    networks:
      - data
    volumes:
      - db-data:/var/lib/postgresql
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "postgres", "-h", "127.0.0.1"]
      interval: 5s
      timeout: 3s
      retries: 10

networks:
  data:
    internal: true

volumes:
  db-data:

secrets:
  shop_db_password:
    external: true
```

Next to it, save `ingress.policy` with your public host name:

```text
podup-ingress 1
public-host app.example.com
```

What each part does:

- **`internal: true`** gives the network no route out. The database has no published port and no way to the internet.
- **`x-podup-ingress`** starts a filter that owns the published address. It uses the `nextjs` rule pack, pinned by digest.
- **`x-podup-egress`** starts a proxy that is the app's only way out. Other ports than 443 need `ports:`.
- **`x-podup-profile: hardened`** drops all capabilities, makes the root filesystem read-only and sets limits on memory, CPU and processes. `user: node` fits the official Node images; use your image's user.
- **`tmpfs`** gives Next.js the only folders it needs to write: `/tmp` and its two caches. Without the cache entries the app still starts and serves pages, but logs `Failed to update prerender cache` and `Failed to write image to cache`. If your app writes elsewhere, add that folder too.
- **`NODE_USE_ENV_PROXY`** matters. Without it, `fetch` in your server code ignores the proxy and fails with `getaddrinfo ENOTFOUND`.
- **`-Y off`** in the healthcheck matters too. Without it, BusyBox `wget` sent the local request to the proxy and got `403`. Your image needs `wget`; slim Debian images may not have it.

The example uses the Postgres superuser to stay short. In a real app, create a role with only the permissions the app needs.

## Start it and check it

```sh
podup config
podup up -d
podup ps
```

`podup config` prints the resolved file and tells you what the hardened profile filled in. Then try the filter from the server itself:

```sh
curl -s -i -H 'Host: app.example.com' http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: other.example' http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: app.example.com' -H "X-Big: $(printf 'a%.0s' $(seq 20000))" http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: app.example.com' -H 'x-middleware-subrequest: middleware' http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: app.example.com' http://127.0.0.1:8080/.env
```

The first `curl` returns `200` with your page. The rest return `421` (unknown host), `431` (header too large), `403` (a header only Next.js should set, the subject of the critical advisory GHSA-f82v-jwr5-mffw) and `403` (an environment file).

Client navigation, prefetching, server actions and `next/image` also went through the filter in a real browser, with nothing refused.

The filter also removes `X-Powered-By`. Asked directly inside the container, the app still sends it; the answer on port 8080 does not carry it:

```sh
podup exec web wget -Y off -S -q -O /dev/null http://127.0.0.1:3000/
```

```text
  HTTP/1.1 200 OK
  X-Powered-By: Next.js
```

Now try the way out, one allowed domain and one that is not:

```sh
podup exec web node -e "fetch('https://example.com').then(r=>console.log(r.status)).catch(e=>console.log(e.cause?.message??e.message))"
podup exec web node -e "fetch('https://example.org').then(r=>console.log(r.status)).catch(e=>console.log(e.cause?.message??e.message))"
```

They print `200` and `Request was cancelled.`. To see what was refused:

```sh
podup egress events
podup logs web-ingress
```

```text
TIME                       SERVICE  EVENT          HOST         PORT  REASON
2026-12-29 22:02:06 -05:00 web      egress_denied  example.org  443   rule
```

```text
{"v":1,"time":1798599725,"event":"refused","rule":"base.env","status":403,"policy":"nextjs@1.0.0:567ec67a19c7"}
```

Finally, run `podup audit` again. `web` now has no findings. `db` still has some, because this guide hardens only the app:

```sh
podup audit
```

```text
SERVICE     SEVERITY FINDINGS
web         -        -
db          high     writable_root no_cap_drop_all no_new_privileges_off ...
web-egress  -        -
web-ingress -        -
```

## Limits that may surprise you

- The filter refuses request bodies over 1 MiB with `413`. For uploads, add `limit body-bytes 10485760` (10 MiB) to `ingress.policy` and run `podup up -d`.
- It refuses WebSocket upgrades until you allow them, for example `upgrade allow websocket /ws`.
- It also refuses double slashes, `.map` and `.git` paths, and headers such as `X-Forwarded-User`. If a login proxy sets those, you need an `except` line.
- It does not do HTTPS. For public access, put a proxy that ends TLS in front of `127.0.0.1:8080`, and read about `trusted-proxy` in the [ingress guide](https://github.com/Glyndor/podup/blob/main/docs/ingress.md). On rootless Podman the filter sees every visitor as one internal address.

## What this does not stop

- **Flaws in your app's logic.** A request with an SQL injection string in a query parameter passed the filter with `200`. Use parameterized queries and check permissions on the server.
- **Stolen sessions.** A valid cookie in a well-formed request looks like your user.
- **Vulnerabilities fixed only by updating.** Of the 84 Next.js advisories the pack was checked against, 43 cannot be handled by any request filter, and 13 do not say what triggers them. Update the `next` package, then run `podup up -d --build`.
- **Neighbors on the same network.** A container on `data`, such as `db`, reaches `web:3000` directly and skips the filter.
- **A compromised app.** It can still read its secret, query the database and send data to any domain you allowed. Keep that list short.

See [how the pieces fit together](/architecture) and the [Next.js rules](https://github.com/Glyndor/podup/blob/main/docs/ingress-nextjs.md), which include optional ones.

## Undo it

To go back, remove `x-podup-ingress` and `x-podup-egress` from `web`, add `ports: ["127.0.0.1:8080:3000"]`, then:

```sh
podup down
podup up -d
```

The published port still works with `internal: true`, but the app cannot reach the internet. Remove that line if it needs to.

To remove everything, including the database and the secret:

```sh
podup down -v
podman secret rm shop_db_password
```

`down -v` deletes your data. Back it up first.
