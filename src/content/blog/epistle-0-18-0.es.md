---
urlSlug: epistle-0-18-0
locale: es
title: "epistle 0.18.0"
description: "Cada cuenta y cada inquilino recibe un identificador que no cambia."
date: 2026-12-04
kind: release
project: epistle
---

## Antes de actualizar

- JMAP y SCIM nombran las cuentas por UUID, así que un cliente que guardó el valor viejo lo lee de nuevo. IMAP anuncia un UUID como `MAILBOXID`.
- Los tokens de acceso emitidos antes dejan de funcionar al primer arranque: inicia sesión otra vez.
- Las claves de aplicación, direcciones enmascaradas y claves de API de una cuenta cuyo identificador se reemplaza quedan inválidas y hay que emitirlas de nuevo.
- Para volver a 0.17.0, primero corre `epistle alias rules clear`. La reversión se rechaza cuando la cadena de evidencia tiene aceptaciones que 0.17.0 no puede leer.

## Novedades

Un nombre de cuenta reutilizado ya no hereda lo que dejó su dueño anterior. Las listas de permitidos y bloqueados limitan quién puede escribirle a una cuenta y a quién puede escribir, y se rechazan nombres con rastros en disco.
