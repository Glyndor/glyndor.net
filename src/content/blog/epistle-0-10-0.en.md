---
urlSlug: epistle-0-10-0
locale: en
title: "epistle 0.10.0"
description: "Operate with commands instead of editing mail.toml."
date: 2026-10-11
kind: release
project: epistle
---

## Before you update

`epistle oauth-keygen` writes the key pair to the file given with `--out` and no longer prints the private key. Logs name accounts by a pseudonym; `epistle account find-log-id` maps it back.

## New

`epistle status`, `check` and a command per resource edit `mail.toml`. New `epistle probe` and safer DKIM, TLS and API key rotation. Credentials to DNS providers and OIDC travel only over `https`.
