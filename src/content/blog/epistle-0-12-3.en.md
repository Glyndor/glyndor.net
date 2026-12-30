---
urlSlug: epistle-0-12-3
locale: en
title: "epistle 0.12.3"
description: "A guided epistle init, an external clock probe and stricter bearer sign in."
date: 2026-10-26
kind: release
project: epistle
---

## Before you update

- Token sign-in with an external provider needs a verified `email` that is the account's own address, and an account with TOTP cannot sign in that way by default.
- Single label domains such as `localhost` are refused, so run `epistle config-check` before restarting.
- WebDAV, the management API and autoconfig are published on `127.0.0.1` only.
- `max_message_size` below 64 KiB is raised to 64 KiB, and a ManageSieve script name starting with `~sha256-` is no longer valid.
- It needs podup 5.14.0.

## New

A guided `epistle init`, an external clock probe, a ledger for resumed IMAP migrations, readable API key expiry and memory limits for POP3, WebDAV and CalDAV.
