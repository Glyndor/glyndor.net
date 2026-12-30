---
urlSlug: proteger-app-next-con-podup
locale: es
title: "Protege una app Next.js en Podman con podup"
description: "Filtra las peticiones que entran y limita las conexiones que salen de tu app Next.js en Podman sin root con podup, y conoce lo que eso no detiene."
date: 2026-12-30
project: podup
kind: guide
---

Con dos claves en tu archivo Compose, podup pone un filtro delante de tu aplicación y un proxy detrás. El filtro rechaza las peticiones que rompen sus reglas antes de que tu código las vea, como una sonda a `/.env` o una cabecera gigante. El proxy solo deja que la aplicación se conecte a los dominios que anotes. Ninguno de los dos arregla un fallo de tu propio código, así que mantén Next.js al día.

*Comprobado el 29 de diciembre de 2026 con Ubuntu 26.04, Podman 6.2.1, podup 8.4.0, Next.js 16.5.3 y Node 24.22.3.*

## Antes de empezar

Necesitas [podup instalado](/es/instalar#apt) (también para sistemas [rpm](/es/instalar#rpm) y [pacman](/es/instalar#pacman)), Podman 6.2.0 o más nuevo y un proyecto que construya tu aplicación con un Containerfile o Dockerfile. La guía supone `output: "standalone"` copiado en `/app`, y una aplicación que escucha en el puerto 3000 con `HOSTNAME=0.0.0.0`. Hay más sobre la herramienta en la [página de podup](/es/proyectos/podup).

Un punto de partida común se ve así:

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

Córrele `podup audit`. Lee el archivo y no arranca nada. Entre sus hallazgos:

```text
web: port_published_on_all_interfaces: port 3000 is published on every interface
db: secret_in_environment: environment: POSTGRES_PASSWORD is set in compose; move it to secrets:
db: port_published_on_all_interfaces: port 5432 is published on every interface
```

No señaló la contraseña que va dentro de `DATABASE_URL`, así que búscalas tú.

## Guarda la contraseña como secreto de Podman

```sh
openssl rand -hex 24 | tr -d '\n' | podman secret create shop_db_password -
```

La contraseña queda en Podman, no en tu archivo ni en tu repositorio. Tu aplicación tiene que leerla de un archivo:

```js
import { readFileSync } from "node:fs";
const password = readFileSync(process.env.DATABASE_PASSWORD_FILE, "utf8").trim();
```

## Escribe el nuevo archivo Compose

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

A su lado, guarda `ingress.policy` con el nombre público de tu sitio:

```text
podup-ingress 1
public-host app.example.com
```

Qué hace cada parte:

- **`internal: true`** deja la red sin salida. La base de datos no publica puerto ni llega a internet.
- **`x-podup-ingress`** arranca un filtro que se queda con la dirección publicada. Usa el paquete de reglas `nextjs`, fijado por su huella.
- **`x-podup-egress`** arranca un proxy que es la única salida de la aplicación. Para puertos distintos del 443 se usa `ports:`.
- **`x-podup-profile: hardened`** quita todas las capacidades, deja el sistema de archivos raíz en solo lectura y pone límites de memoria, CPU y procesos. `user: node` sirve con las imágenes oficiales de Node; usa el usuario de tu imagen.
- **`tmpfs`** le da a Next.js las únicas carpetas en que necesita escribir: `/tmp` y sus dos cachés. Sin las entradas de caché la aplicación arranca y sirve páginas, pero registra `Failed to update prerender cache` y `Failed to write image to cache`. Si tu aplicación escribe en otro sitio, agrega esa carpeta también.
- **`NODE_USE_ENV_PROXY`** importa. Sin ella, el `fetch` de tu código de servidor ignora el proxy y falla con `getaddrinfo ENOTFOUND`.
- **`-Y off`** en el healthcheck también. Sin eso, el `wget` de BusyBox mandó la petición local al proxy y recibió `403`. Tu imagen necesita `wget`; las imágenes slim de Debian pueden no traerlo.

El ejemplo usa el superusuario de Postgres para no alargarse. En una aplicación real, crea un rol con solo los permisos que ella necesita.

## Arranca y comprueba

```sh
podup config
podup up -d
podup ps
```

`podup config` muestra el archivo ya resuelto y dice qué completó el perfil endurecido. Después prueba el filtro desde el mismo servidor:

```sh
curl -s -i -H 'Host: app.example.com' http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: other.example' http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: app.example.com' -H "X-Big: $(printf 'a%.0s' $(seq 20000))" http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: app.example.com' -H 'x-middleware-subrequest: middleware' http://127.0.0.1:8080/
curl -s -o /dev/null -w '%{http_code}\n' -H 'Host: app.example.com' http://127.0.0.1:8080/.env
```

El primer `curl` devuelve `200` con tu página. Las demás devuelven `421` (nombre desconocido), `431` (cabecera demasiado grande), `403` (una cabecera que solo Next.js debería poner, el tema del aviso crítico GHSA-f82v-jwr5-mffw) y `403` (un archivo de entorno).

La navegación en el cliente, la precarga, las acciones de servidor y `next/image` también pasaron por el filtro en un navegador real, sin ningún rechazo.

El filtro además quita `X-Powered-By`. Si le preguntas directo a la aplicación dentro del contenedor, la sigue mandando; la respuesta en el puerto 8080 no la trae:

```sh
podup exec web wget -Y off -S -q -O /dev/null http://127.0.0.1:3000/
```

```text
  HTTP/1.1 200 OK
  X-Powered-By: Next.js
```

Ahora prueba la salida, un dominio permitido y otro que no:

```sh
podup exec web node -e "fetch('https://example.com').then(r=>console.log(r.status)).catch(e=>console.log(e.cause?.message??e.message))"
podup exec web node -e "fetch('https://example.org').then(r=>console.log(r.status)).catch(e=>console.log(e.cause?.message??e.message))"
```

Imprimen `200` y `Request was cancelled.`. Para ver lo que se rechazó:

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

Por último, vuelve a correr `podup audit`. `web` ya no tiene hallazgos. `db` todavía tiene, porque esta guía solo endurece la aplicación:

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

## Límites que te pueden sorprender

- El filtro rechaza con `413` los cuerpos de más de 1 MiB. Para subir archivos, agrega `limit body-bytes 10485760` (10 MiB) a `ingress.policy` y ejecuta `podup up -d`.
- Rechaza las conexiones WebSocket hasta que las permitas, por ejemplo con `upgrade allow websocket /ws`.
- También rechaza las barras dobles, las rutas `.map` y `.git`, y cabeceras como `X-Forwarded-User`. Si un proxy de inicio de sesión las pone, necesitas una línea `except`.
- No hace HTTPS. Para acceso público, pon delante de `127.0.0.1:8080` un proxy que termine TLS y lee sobre `trusted-proxy` en la [guía del filtro](https://github.com/Glyndor/podup/blob/main/docs/ingress.md). En Podman sin root, el filtro ve a todos los visitantes como una sola dirección interna.

## Lo que esto no detiene

- **Fallos en la lógica de tu aplicación.** Una petición con una cadena de inyección SQL en un parámetro pasó el filtro con `200`. Usa consultas parametrizadas y comprueba los permisos en el servidor.
- **Sesiones robadas.** Una cookie válida en una petición bien formada se ve como tu usuario.
- **Vulnerabilidades que solo se arreglan actualizando.** De los 84 avisos de Next.js con que se revisó el paquete, 43 no se pueden atender con ningún filtro de peticiones y 13 no dicen qué los dispara. Actualiza el paquete `next` y ejecuta `podup up -d --build`.
- **Vecinos en la misma red.** Un contenedor de `data`, como `db`, llega directo a `web:3000` y se salta el filtro.
- **Una aplicación ya comprometida.** Todavía puede leer su secreto, consultar la base y mandar datos a cualquier dominio que hayas permitido. Deja esa lista corta.

Mira [cómo encajan las piezas](/es/arquitectura) y las [reglas de Next.js](https://github.com/Glyndor/podup/blob/main/docs/ingress-nextjs.md), que incluyen algunas opcionales.

## Deshazlo

Para volver atrás, quita `x-podup-ingress` y `x-podup-egress` de `web`, agrega `ports: ["127.0.0.1:8080:3000"]` y luego:

```sh
podup down
podup up -d
```

El puerto publicado sigue funcionando con `internal: true`, pero la aplicación no llega a internet. Quita esa línea si lo necesita.

Para borrar todo, incluidos la base de datos y el secreto:

```sh
podup down -v
podman secret rm shop_db_password
```

`down -v` borra tus datos. Haz una copia antes.
