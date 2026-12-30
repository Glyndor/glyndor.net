---
urlSlug: epistle-0-16-0
locale: es
title: "epistle 0.16.0"
description: "Rutas de API para claves, cuotas y suspensión, con reglas de envío más estrictas."
date: 2026-11-28
kind: release
project: epistle
---

## Antes de actualizar

- Después de actualizar desde 0.15.0, corre otra vez `sudo epistle stack update`.
- Antes de volver a 0.15.0, revoca las claves con el alcance nuevo `key`, o ahí no funciona ninguna clave de API.
- Una clave limitada a dominios ya no puede reanudar, quitar ni cambiar las direcciones de una cuenta suspendida, tampoco por SCIM, y corre una verificación DNS a la vez por inquilino.
- El envío SMTP rechaza un `Sender` que la cuenta no puede usar, y cada envío cuenta para todos los inquilinos dueños de las direcciones remitentes.
- El listado de la cola entrega un `next_cursor` opaco: una página puede llegar corta o vacía, y tras un reinicio el cursor puede rechazarse con `400`.
- Algunos comandos de cuentas y dominios rechazan más casos, como una cuota mayor de `8388607T` o quitar un dominio cuando `accounts.toml` no se puede leer.
- Quitar una cuenta y su cola también retira los envíos que deshacer envío aún retiene.

## Novedades

Hay rutas nuevas para claves de API, cuota, suspensión y direcciones de cuenta. El listado de la cola usa un `next_cursor` opaco, y las escrituras simultáneas de claves y cuentas ya no dejan el servidor inconsistente.
