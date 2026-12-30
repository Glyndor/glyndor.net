---
urlSlug: epistle-0-12-4
locale: es
title: "epistle 0.12.4"
description: "Firmas DKIM y ARC corregidas y webhooks a direcciones privadas rechazados."
date: 2026-10-30
kind: release
project: epistle
---

## Antes de actualizar

Un webhook cuya dirección resuelve a un destino privado deja de entregar tras actualizar. Si lo necesitas, pon `allow_private_webhooks = true` en `[webhook]`.

## Novedades

Los receptores ya aceptan las firmas DKIM y ARC con Ed25519, los cambios de DNS tienen guardas para no escribir en la zona equivocada y ACME pide su certificado en una instalación nueva. El cliente SMTP e IMAP limitan lo que leen.
