---
urlSlug: epistle-0-16-0
locale: en
title: "epistle 0.16.0"
description: "API routes for keys, quotas and suspension, with tighter sending rules."
date: 2026-11-28
kind: release
project: epistle
---

## Before you update

- After upgrading from 0.15.0, run `sudo epistle stack update` once more.
- Before rolling back to 0.15.0, revoke keys that hold the new `key` scope, or no API key works there.
- A key limited to domains can no longer resume, remove or change the addresses of a suspended account, also through SCIM, and runs one DNS check at a time per tenant.
- SMTP submission refuses a `Sender` the account may not use, and submissions are charged to every tenant that owns the sender addresses.
- Queue listing returns an opaque `next_cursor`: pages can come back short or empty, and a cursor may be refused with `400` after a restart.
- Some account and domain commands now refuse more, such as a quota above `8388607T` or removing a domain while `accounts.toml` cannot be read.
- Removing an account and its queue also takes back submissions that undo send still holds.

## New

New routes manage API keys, account quota, suspension and addresses. Queue listing uses an opaque `next_cursor`, and writes of keys and accounts that happen together no longer leave the server inconsistent.
