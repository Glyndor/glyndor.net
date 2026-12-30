---
urlSlug: epistle-0-19-1
locale: es
title: "epistle 0.19.1"
description: "Correcciones en entrega, IMAP, JMAP, Sieve y respaldos, y paquete para Arch."
date: 2026-12-27
kind: release
project: epistle
---

## Antes de actualizar

- El almacenamiento S3 usa URL con estilo de ruta: comprueba que tu extremo las acepte.
- Un webhook puede llegar dos veces: guarda el `event_id`.
- Una exportación que no puede leer sus carpetas, o una migración que deja una retenida, sale con 1, y `epistle rotate` puede reportar `gone`: revisa tus scripts.
- Se rechazan los mensajes que empiezan con espacio o tabulación.
- La cadena de evidencia deja de sellar en el primer día que no puede sellar.
- Un arranque con `[privileges]` se detiene si una carpeta de correo es de otro usuario; el mensaje trae el `chown` a ejecutar.
- Una cuenta que es el comodín de un dominio no se puede quitar hasta cambiar el comodín.
- `MOVE` y `REPLACE` ya no guardan copias de archivo.
- Las consultas de calendario y contactos con demasiados filtros reciben `403`, y se desconecta al cliente que no lee durante 30 segundos.
- Google Cloud DNS rechaza un nombre de zona que solo tiene una zona privada.
- Los clientes JMAP descargan de nuevo una vez.
- Volver a 0.19.0 con `sudo epistle stack rollback` restaura el binario y el volcado; 0.19.0 no lee los archivos de hilos nuevos.

## Novedades

Conversaciones en JMAP, más de Sieve y un paquete para Arch. En seguridad: la exportación de evidencia solo trae la cuenta elegida, los errores de configuración no imprimen secretos sustituidos y las escrituras en la carpeta de datos no siguen enlaces.
