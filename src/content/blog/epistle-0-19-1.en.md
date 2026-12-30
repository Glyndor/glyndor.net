---
urlSlug: epistle-0-19-1
locale: en
title: "epistle 0.19.1"
description: "Fixes across delivery, IMAP, JMAP, Sieve and backups, plus an Arch package."
date: 2026-12-27
kind: release
project: epistle
---

## Before you update

- S3 storage now uses path-style URLs, so check your endpoint accepts them.
- A webhook may arrive twice: record `event_id`.
- An export that cannot read its folders, or a migration that leaves one held, exits 1, and `epistle rotate` may report `gone`: check your scripts.
- Messages that start with a space or tab are refused.
- The evidence chain stops sealing at the first day it cannot seal.
- A start with `[privileges]` stops if a mail folder belongs to another user; the message gives the `chown` to run.
- An account that is a domain's catch-all cannot be removed until you change the catch-all.
- `MOVE` and `REPLACE` no longer keep archive copies.
- Calendar and address-book queries with too many filters get `403`, and a client that does not read for 30 seconds is disconnected.
- Google Cloud DNS refuses a zone name that only a private zone holds.
- JMAP clients fetch again once.
- Going back to 0.19.0 with `sudo epistle stack rollback` restores the binary and dump; 0.19.0 does not read the new thread files.

## New

Conversations in JMAP, more of Sieve and an Arch package. Security fixes: evidence exports hold only the chosen account, configuration errors do not print substituted secrets, and writes in the data folder do not follow links.
