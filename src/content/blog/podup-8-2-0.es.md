---
urlSlug: podup-8-2-0
locale: es
title: "podup 8.2.0"
description: "Nuevo x-podup-ingress: un contenedor que filtra las peticiones antes de tu servicio."
date: 2026-12-28
kind: release
project: podup
---

## Antes de actualizar

Las redes `egress-in-<service>` y `egress-out-<service>` son de podup. Ahora se rechaza un contenedor que nombre una de ellas o comparta el espacio de red de un proxy de salida: quita ese nombre de red de tu archivo.

## Novedades

`x-podup-ingress` pone un filtro delante de un servicio y solo deja pasar lo que permite su política; los paquetes eligen las reglas. El arranque automático ya no toca el temporizador de actualización antiguo de otro proyecto, y dos errores de Windows ahora explican qué pasó.
