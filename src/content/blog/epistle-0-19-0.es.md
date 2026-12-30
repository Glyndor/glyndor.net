---
urlSlug: epistle-0-19-0
locale: es
title: "epistle 0.19.0"
description: "Reduce lo que alcanzan las claves de gestión, los tokens OAuth y las sesiones, y corrige el correo; revisa ajustes antes de actualizar."
date: 2026-12-25
kind: release
ownPage: true
project: epistle
---

epistle es un servidor de correo para tus propios dominios, en un solo binario enlazado estáticamente. Habla SMTP, IMAP, POP3 y JMAP, y no tiene interfaz web: se maneja desde su CLI y su API. La forma soportada lo corre como contenedor sobre Podman sin root, y podup corre ese contenedor.

## Qué trae 0.19.0

Esta versión reduce lo que alcanzan las claves de gestión, los tokens OAuth y las sesiones, y corrige el correo.

En seguridad:

- Una clave tiene solo los permisos que le dieron, y una clave creada por otra nunca tiene más alcance que la que la creó.
- Una cuenta en `[api] admins` solo la crea, borra, cambia de dirección o modifica una clave sin restricciones. Una clave limitada a dominios no cambia la contraseña, el nombre visible ni el TOTP de una cuenta suspendida, ni la reanuda, cambia de dirección o borra.
- Un token revocado no abre IMAP ni AUTH de SMTP.
- La entrega quita los campos `Return-Path`, `Delivered-To`, `Received-SPF` y `X-Spam-*` que escribió un cliente.

En el correo:

- El correo que no pasa DMARC con `p=quarantine` se archiva en Junk en vez de rechazarse.
- La entrega saliente falla de forma permanente con contenido de 8 bits, antes de enviar datos, si el servidor remoto no ofrece `8BITMIME`.
- Las vistas previas de IMAP y JMAP usan texto decodificado, y las pruebas `header` de Sieve comparan el valor decodificado.

## Antes de actualizar

Estos cambios aplican solo a algunos despliegues:

- Un proveedor de identidad en una dirección privada, de loopback o no global impide que el servidor arranque, a menos que `allow_private_jwks = true` esté en `[oauth]`. Aplica cuando las claves vienen de un `discovery_url`, porque se descargan al arrancar. Si el proveedor está en una dirección así, pon la opción antes de actualizar.
- La automatización que gestiona una cuenta de administrador o suspendida con una clave limitada a dominios recibe `403`. Usa una clave sin restricciones para esas cuentas.
- Los clientes OAuth necesitan los permisos de correo para abrir IMAP, y `send` para AUTH de SMTP.
- `account forward add` rechaza un dominio sin secreto SRS. Pon `srs_secret`, o agrega una entrada `[[srs_domain]]` con ese dominio.
- La entrega directa solo se conecta a direcciones globales del intercambiador de correo del destinatario. Un intercambiador interno al que llegas por tu propio DNS debe nombrarse como relay.
- La sección `[otel]` ya no exporta trazas, y `serve` avisa que se ignora.
- Una clave que abre gestión y correo a la vez la marca `epistle status`, y 0.20.0 rechaza un stack que todavía tenga una. Sepárala con `epistle api-key set LABEL --scope manage:read --scope manage:write`, y con los dos permisos `mail:` para la mitad de correo.
- El correo que no pasa DMARC con `p=quarantine` no se reenvía, no se responde ni pasa por Sieve.

No se agrega ni se quita ninguna clave de configuración. Las reglas de retención y las particiones de blobs reciben un identificador de cuenta en el siguiente arranque, y ningún blob se mueve.

Volver a 0.18.1 tras correr esta versión tiene dos efectos. 0.18.1 quita el identificador de una regla de retención la próxima vez que guarda la política, y al borrar un nombre de cuenta borra toda la partición, con el marcador incluido.

## Cómo actualizar

Un servidor nuevo se instala con:

```sh
curl -fsSL https://apt.glyndor.net/install/epistle | sudo sh
```

En un servidor Debian o Ubuntu ya instalado, `apt upgrade` lo mantiene al día. El paquete rpm no ejecuta scriptlet, así que después de instalarlo o actualizarlo, corre `sudo /usr/lib/epistle/setup`.