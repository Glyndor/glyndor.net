---
urlSlug: epistle-0-12-4
locale: en
title: "epistle 0.12.4"
description: "DKIM and ARC signatures corrected and webhooks to private addresses refused."
date: 2026-10-30
kind: release
project: epistle
---

## Before you update

A webhook whose address resolves to a private destination stops delivering after the upgrade. If you need it, set `allow_private_webhooks = true` under `[webhook]`.

## New

Receivers now accept DKIM and ARC signatures made with Ed25519, DNS changes are guarded so records do not land in the wrong zone, and ACME asks for its certificate on a fresh install. The SMTP client and IMAP bound what they read.
