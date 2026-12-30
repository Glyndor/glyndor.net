---
urlSlug: epistle-0-12-1
locale: en
title: "epistle 0.12.1"
description: "Mail classes with a tamper evident log, attachment analysis and IP warm-up."
date: 2026-10-17
kind: release
project: epistle
---

## Before you update

- CLI exit code 3 now means a server rule refused the change, and an unknown alias, domain, relay or alert target exits 2 instead of 1. Check your scripts.
- Submission rate limits are enforced for the first time, and `epistle limits set submission-rate 0` is refused: use `unset`.
- Inbound SMTP has memory, connection and minimum data rate limits. With rootless bridge networking every client shares one address, so raise `max_connections_per_ip`.
- `epistle status` fails on more conditions, so check your alerts.

## New

Mail classes with evidence of sending, attachments judged by their bytes, IP warm-up, concurrent delivery and `epistle dns lockdown`. Inbound `rsa-sha256` DKIM signatures now verify, and DNS errors no longer print API keys.
