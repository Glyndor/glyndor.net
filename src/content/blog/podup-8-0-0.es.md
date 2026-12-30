---
urlSlug: podup-8-0-0
locale: es
title: "podup 8.0.0"
description: "Versión mayor: cambian varios comportamientos de los que dependen los proyectos actuales."
date: 2026-12-27
kind: release
project: podup
---

## Antes de actualizar

- Los patrones de exclusión sin barra solo aplican en la raíz del contexto de build: escribe `**/PATRÓN` para excluir en todas partes.
- Un contenedor recibe un puerto libre de un rango del anfitrión: publica uno solo si el cliente necesita uno fijo.
- Se rechaza una variable sin definir o vacía en el origen de un volumen.
- Las imágenes que solo se construyen se llaman `<project>-<service>:latest`; actualiza los scripts que las usan.
- El modo pod rechaza más: rangos de puertos, contenedores que no conoce y un `up` dirigido que deje un miembro atrás.
- Un archivo de exclusión que enlaza fuera del contexto, o un `.env` ilegible, detiene el comando.
- Una dirección literal que el proxy de salida rechaza detiene todo comando que lea el archivo, incluidos `down`, `ps` y `logs`.
- `exec` sale con 141 si se cierra la tubería, y `up --wait` y `up --watch` salen con 130 ante una señal: revisa tus scripts.
- El primer `up` reemplaza algunos contenedores una vez, así que habrá reinicios.
- Un máximo de reinicios Quadlet con ventana permite un arranque más, y una espera de salud sin `retries` espera tres intervalos.
- `podup update` guarda el respaldo como `<nombre>.podup-update-old`: corre una actualización a la vez. Si la corres como root, el binario queda a nombre de su dueño.

## Novedades

`podup egress events` muestra las conexiones rechazadas, y `podup update` vuelve a funcionar desde cualquier versión de 6.0.0 a 7.2.0. Un archivo copiado solo lo lee su dueño hasta que se aplican sus permisos, y los errores del motor escapan caracteres invisibles y bidireccionales.
