---
urlSlug: epistle-0-17-0
locale: es
title: "epistle 0.17.0"
description: "Ves por qué alias llegó cada mensaje y entiendes los informes de la cola."
date: 2026-12-02
kind: release
project: epistle
---

## Antes de actualizar

`POST /api/v1/send` ahora responde `422` ante un campo que el servidor no conoce. Si tu cliente envía uno de más, quítalo.

## Novedades

Una copia entregada por un alias dice cuál usó. Los informes de fallo y demora de la cola se explican en lenguaje claro, las supresiones automáticas vencen a los 90 días y `stack update` solo reinicia los servicios que montan el binario del host.
