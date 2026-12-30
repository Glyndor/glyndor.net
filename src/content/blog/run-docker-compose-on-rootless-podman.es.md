---
urlSlug: docker-compose-en-podman-sin-root
locale: es
title: "Docker Compose en Podman sin root con podup"
description: "Corre tu docker-compose.yml en Podman sin root con podup up: instalar, comprobar, arreglar puertos y permisos de montajes, y arrancar al encender."
date: 2026-12-29
project: podup
kind: guide
---

Para correr un proyecto de Docker Compose en Podman sin root, instala podup y ejecuta `podup up -d` en la carpeta de tu archivo. Sin root cambian los puertos por debajo de 1024, los dueños de los archivos montados y la dirección de los clientes, y abajo está el arreglo de cada uno.

```sh
podup up -d
```

podup lee tu `compose.yaml` o `docker-compose.yml` y maneja Podman. No hay un demonio con root ni uno propio, y `podup audit` te muestra qué deja expuesto tu archivo antes de correrlo.

*Comprobado el 29 de diciembre de 2026 con Ubuntu 26.04, Podman 6.2.1 y podup 8.3.0.*

## Instala podup

En Debian 13 y Ubuntu 24.04 o 26.04:

```sh
curl -fsSL https://apt.glyndor.net/install/podup | sudo sh
```

También queda instalado el Podman que podup necesita, 6.2.0 o más nuevo. El Podman 4 o 5 de tu distribución no sirve.

En Fedora, openSUSE y los demás sistemas del [repositorio rpm](/es/instalar#rpm):

```sh
curl -fsSL https://rpm.glyndor.net/install/podup | sudo sh
```

En Arch, desde el [repositorio pacman](/es/instalar#pacman), que al instalar actualiza el sistema completo:

```sh
curl -fsSL --user-agent glyndor-pacman https://pacman.glyndor.net/install/podup | sudo sh
```

Después activa una sola vez el socket de la API de Podman para tu usuario:

```sh
systemctl --user enable --now podman.socket
```

Podman sin root necesita además un rango de IDs para tu usuario en `/etc/subuid` y `/etc/subgid`.

## Corre tu archivo Compose

Ve a la carpeta de tu proyecto. Si quieres probar primero con algo, guarda esto como `compose.yaml` y pon cualquier página en `site/index.html`:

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

Escribe las imágenes con el nombre completo, registro incluido, para que Podman no tenga que adivinar de dónde bajarlas. Luego mira qué entendió podup y arranca:

```sh
podup config
podup up -d
```

`podup config` muestra el archivo ya resuelto y los avisos. Léelos: casi siempre señalan una de las diferencias de más abajo.

En Fedora u otro sistema con SELinux activo, un montaje de carpeta necesita además una etiqueta. Agrega `:z` (compartida) o `:Z` (privada) al volumen; si ya termina en `:ro`, escribe `:ro,z`.

## Comprueba que funciona

```sh
podup ps
```

```text
NAME          IMAGE                               SERVICE CREATED                STATUS          PORTS
shop-redis-1  docker.io/library/redis:7-alpine    redis   Less than a second ago Up 0s (healthy)
shop-web-1    docker.io/library/nginx:1.27-alpine web     Less than a second ago Up 0s           127.0.0.1:8080->80/tcp
```

El contenedor web tarda unos segundos en quedar sano. Entonces pídele la página y comprueba que un servicio encuentra al otro por su nombre:

```sh
curl -s -i http://127.0.0.1:8080/
podup exec web sh -c 'nc -z -w 2 redis 6379 && echo redis-reachable-from-web'
podup logs --tail 2 redis
```

Debes ver `HTTP/1.1 200 OK` y `redis-reachable-from-web`. Cada proyecto tiene su propia red, aquí `shop_default`, y sus propios nombres de volumen, aquí `shop_redis-data`.

## Arregla lo que cambia sin root

### "cannot expose privileged port 80"

Tu usuario no puede abrir puertos menores que 1024. Con `"127.0.0.1:80:80"` sale esto:

```text
podup: error: podman error: podman API error (HTTP 500): rootlessport cannot expose privileged port 80 ... (currently 1024) ... bind: permission denied
```

Ejecuta `podup down` para quitar el contenedor que quedó a medias. Después publica un puerto más alto, como `8080:80`. Si de verdad necesitas el 80, puedes bajar el límite, que entonces vale para todos los usuarios de la máquina:

```sh
sudo sysctl net.ipv4.ip_unprivileged_port_start=80
```

Dura hasta que reinicies, a menos que lo dejes en `/etc/sysctl.d/`.

### "Permission denied" al escribir en una carpeta montada

El root de un contenedor es tu propio usuario por fuera, así que sus archivos son tuyos. Un servicio que corre con otro usuario, por ejemplo el 1001, no puede escribir en una carpeta tuya. Entrégale la carpeta:

```sh
podman unshare chown 1001:1001 ./out
```

Usa la carpeta y los IDs de tu servicio. En tu equipo, la carpeta ahora pertenece a un número alto como 101000, que sale de tu rango en `/etc/subuid`. Es lo esperado. El mismo comando con `0:0` te devuelve la carpeta.

### Tu aplicación ve la misma dirección en todas las visitas

Un puerto publicado pasa por un proxy, así que nginx registra una dirección interna de Podman para todos los clientes. Si necesitas la real, para limitar peticiones o para los registros, pon esto en el servicio que publica el puerto:

```yaml
    network_mode: pasta
```

Pasta saca ese servicio de la red del proyecto, así que ya no encuentra a `redis` por su nombre. Úsalo en un servicio de entrada que no llame a otros de esa forma.

## Conoce en qué se comporta distinto

- **Una plataforma por build.** `build.platforms` con dos entradas, como `linux/amd64` y `linux/arm64`, se rechaza. Construye cada una con su propia etiqueta.
- **`podup wait --down-project`** no está soportado.
- **`build.isolation: process` o `hyperv`** hace fallar el build, porque Podman no tiene ninguno de los dos.
- **Los patrones de `.dockerignore` parten de la raíz del contexto de build.** `*.pem` no coincide con `certs/server.pem`. Escribe `**/*.pem`, o un `COPY .` puede meter esa llave en tu imagen.
- **`podup ps --status run`** encuentra `running`, porque el filtro compara el comienzo de la palabra.

Antes de llevar el proyecto a un servidor, ejecuta:

```sh
podup audit
```

Lista, por servicio, cosas como un sistema de archivos raíz con escritura, capacidades sin quitar, sin límite de procesos o sin política de reinicio. Solo informa. En un trabajo de CI, `podup audit --strict` sale con código 1 si hay algún hallazgo.

## Arranca el stack al encender

Ejecuta `podup up -d` una vez para que las imágenes queden en disco, y luego:

```sh
sudo loginctl enable-linger "$USER"
podup autostart install
podup autostart status
```

Con "linger" tus servicios arrancan sin que inicies sesión. `autostart install` escribe una unidad de systemd para tu usuario que levanta el proyecto al encender. Si prefieres una unidad Quadlet de Podman por servicio, usa `podup autostart install --mode quadlet`. Estos pasos siguen la [guía de arranque automático](https://github.com/Glyndor/podup/blob/main/docs/autostart.md).

## Detenlo o vuelve a Docker Compose

Si activaste el arranque automático, quítalo primero:

```sh
podup autostart uninstall
podup down
```

`podup down` quita contenedores y redes y conserva tus volúmenes. `podup down -v` borra también los volúmenes con sus datos.

Tu archivo sigue siendo un archivo Compose, así que puedes volver a usarlo con Docker Compose. Los datos de los volúmenes con nombre no se van con él: se quedan en Podman, así que copia antes lo que necesites.
